
"""DOT Mobile - Android indirme motoru."""

import os
import glob
import shutil
import uuid
import re
import json

from urllib.parse import urlparse, parse_qs

import yt_dlp

_loader = None
_stories = {}
_progress = {"percent": 0, "text": "Hazır"}


def progress():
    return json.dumps(_progress, ensure_ascii=False)


def _hook(d):
    if d.get("status") == "downloading":
        total = (
            d.get("total_bytes")
            or d.get("total_bytes_estimate")
            or 0
        )
        done = d.get("downloaded_bytes") or 0
        pct = round(done * 100 / total) if total else 0
        speed = d.get("speed") or 0

        _progress.update(
            percent=min(pct, 99),
            text="İndiriliyor · %s%% · %.1f MB/sn"
            % (pct, speed / 1048576),
        )

    elif d.get("status") == "finished":
        _progress.update(
            percent=99,
            text="Dosya hazırlanıyor…",
        )


def _ig():
    global _loader

    if _loader is None:
        import instaloader

        _loader = instaloader.Instaloader(
            download_pictures=True,
            download_videos=True,
            save_metadata=False,
            compress_json=False,
            download_video_thumbnails=False,
        )

    return _loader


def login(username, password):
    loader = _ig()
    loader.login(username.strip(), password)
    return "Instagram oturumu açıldı."


def two_factor(code):
    _ig().two_factor_login(code.strip())
    return "İki adımlı doğrulama tamamlandı."


def stories(username):
    import instaloader

    loader = _ig()

    if not loader.context.is_logged_in:
        raise RuntimeError(
            "Hikâyeler için önce Instagram hesabına giriş yap."
        )

    profile = instaloader.Profile.from_username(
        loader.context,
        username.lstrip("@").strip(),
    )

    found = []
    _stories.clear()

    for story in loader.get_stories(
        userids=[profile.userid]
    ):
        for item in story.get_items():
            sid = str(item.mediaid)
            _stories[sid] = item

            found.append({
                "id": sid,
                "type": (
                    "Video" if item.is_video
                    else "Fotoğraf"
                ),
                "date": item.date_local.isoformat(
                    timespec="minutes"
                ),
            })

    return json.dumps(found, ensure_ascii=False)


def download_story(story_id, directory):
    item = _stories.get(str(story_id))

    if item is None:
        raise RuntimeError(
            "Hikâye bulunamadı; önce hikâyeleri listele."
        )

    url = (
        item.video_url
        if item.is_video
        else item.url
    )

    ext = ".mp4" if item.is_video else ".jpg"

    return [
        _fetch(
            url,
            directory,
            "instagram_story_" + str(story_id) + ext,
        )
    ]


def _fetch(url, directory, name):
    folder = os.path.join(
        directory,
        uuid.uuid4().hex,
    )
    os.makedirs(folder, exist_ok=True)

    target = os.path.join(folder, name)

    session = _ig().context._session

    with session.get(
        url,
        timeout=45,
        stream=True,
    ) as response:
        response.raise_for_status()

        total = int(
            response.headers.get(
                "content-length", 0
            )
        )
        received = 0

        with open(target, "wb") as out:
            for block in response.iter_content(
                chunk_size=131072
            ):
                if not block:
                    continue

                out.write(block)
                received += len(block)

                if total:
                    pct = received * 100 // total
                    _progress.update(
                        percent=min(99, pct),
                        text="İndiriliyor · %d%%" % pct,
                    )

    return target


def download(url, mode, gallery, directory):
    _progress.update(
        percent=0,
        text="İçerik analiz ediliyor…",
    )

    url = url.strip()

    if not url:
        raise ValueError(
            "Lütfen bir bağlantı yapıştır."
        )

    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError(
            "Geçerli bir HTTPS bağlantısı gir."
        )

    host = (parsed.hostname or "").lower()

    job = os.path.join(
        directory,
        uuid.uuid4().hex,
    )
    os.makedirs(job, exist_ok=True)

    try:
        is_rednote = (
            host in (
                "xiaohongshu.com",
                "xhslink.com",
                "rednote.com",
            )
            or host.endswith((
                ".xiaohongshu.com",
                ".xhslink.com",
                ".rednote.com",
            ))
        )

        is_instagram = (
            host in (
                "instagram.com",
                "www.instagram.com",
            )
            or host.endswith(".instagram.com")
        )

        # Instagram hikâye bağlantıları
        story_match = None

        if is_instagram:
            story_match = re.search(
                r"/stories/([^/?#]+)/([0-9]+)",
                parsed.path,
            )

        if story_match and mode != "audio":
            try:
                return _download_story_link(
                    url, job
                )
            except Exception as exc:
                raise RuntimeError(
                    "Instagram hikâyesi indirilemedi. "
                    "Oturum veya erişim izni gerekebilir. "
                    "Hikâyeler bölümünden giriş yapmayı dene. "
                    "Ayrıntı: " + str(exc)[:180]
                ) from exc

        # Instagram fotoğraf, video ve galeriler
        match = None

        if is_instagram:
            match = re.search(
                r"/(?:p|reel|reels)/"
                r"([A-Za-z0-9_-]+)",
                parsed.path,
            )

        if match and mode != "audio":
            import instaloader

            shortcode = match.group(1)

            post = instaloader.Post.from_shortcode(
                _ig().context,
                shortcode,
            )

            if post.typename == "GraphSidecar":
                nodes = list(
                    post.get_sidecar_nodes()
                )

                if gallery == "first":
                    nodes = nodes[:1]

                elif gallery == "selected":
                    # urlparse artık burada tekrar
                    # import edilmiyor: hata düzeltildi.
                    params = parse_qs(parsed.query)

                    try:
                        ix = int(
                            params.get(
                                "img_index", ["1"]
                            )[0]
                        )
                    except ValueError:
                        raise ValueError(
                            "Geçersiz görsel numarası."
                        )

                    if ix < 1 or ix > len(nodes):
                        raise ValueError(
                            "Seçilen görsel numarası "
                            "gönderide bulunmuyor."
                        )

                    nodes = [nodes[ix - 1]]

                if not nodes:
                    raise RuntimeError(
                        "Gönderide indirilebilir "
                        "görsel bulunamadı."
                    )

                result = []

                for i, node in enumerate(nodes):
                    media_url = (
                        node.video_url
                        if node.is_video
                        else node.display_url
                    )

                    ext = (
                        "mp4"
                        if node.is_video
                        else "jpg"
                    )

                    filename = (
                        f"{shortcode}_{i + 1:02d}.{ext}"
                    )

                    result.append(
                        _fetch(
                            media_url,
                            directory,
                            filename,
                        )
                    )

                _progress.update(
                    percent=100,
                    text="Galeri indirildi",
                )

                return result

            media_url = (
                post.video_url
                if post.is_video
                else post.url
            )

            ext = (
                ".mp4"
                if post.is_video
                else ".jpg"
            )

            result = _fetch(
                media_url,
                directory,
                shortcode + ext,
            )

            _progress.update(
                percent=100,
                text="Instagram içeriği indirildi",
            )

            return [result]

        # TikTok, YouTube, Shorts, X ve RedNote
        fmt = (
            "bestaudio/best"
            if mode == "audio"
            else "best[ext=mp4]/best"
        )

        opts = {
            "format": fmt,
            "outtmpl": os.path.join(
                job,
                "%(playlist_index|0)s_"
                "%(title).80s_%(id)s.%(ext)s",
            ),
            "noplaylist": False,
            "ignoreerrors": False,
            "quiet": True,
            "no_warnings": True,
            "restrictfilenames": True,
            "retries": 3,
            "fragment_retries": 3,
            "socket_timeout": 30,
            "progress_hooks": [_hook],
        }

        if gallery == "first":
            opts["playlist_items"] = "1"

        if is_rednote:
            opts["http_headers"] = {
                "Referer": (
                    "https://www.xiaohongshu.com/"
                ),
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Linux; Android 13) "
                    "AppleWebKit/537.36 "
                    "Chrome/120.0 "
                    "Mobile Safari/537.36"
                ),
            }

        try:
            with yt_dlp.YoutubeDL(opts) as dl:
                dl.download([url])

        except Exception as exc:
            if is_rednote:
                raise RuntimeError(
                    "RedNote indirilemedi. "
                    "Gönderi erişime kapalı olabilir "
                    "veya bağlantı mevcut indirme "
                    "motorunda desteklenmiyor. "
                    "Ayrıntı: " + str(exc)[:180]
                ) from exc

            raise RuntimeError(
                "İndirme başarısız: "
                + str(exc)[:250]
            ) from exc

        files = [
            path
            for path in glob.glob(
                os.path.join(job, "**"),
                recursive=True,
            )
            if os.path.isfile(path)
        ]

        if not files:
            raise RuntimeError(
                "İndirilebilir içerik bulunamadı. "
                "Bağlantıyı ve erişim izinlerini "
                "kontrol et."
            )

        _progress.update(
            percent=100,
            text="İndirme tamamlandı",
        )

        return sorted(files)

    except Exception:
        shutil.rmtree(
            job,
            ignore_errors=True,
        )
        raise


def _download_story_link(url, job):
    opts = {
        "format": "best[ext=mp4]/best",
        "outtmpl": os.path.join(
            job,
            "story_%(id)s.%(ext)s",
        ),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "retries": 3,
        "socket_timeout": 30,
        "progress_hooks": [_hook],
    }

    with yt_dlp.YoutubeDL(opts) as dl:
        dl.download([url])

    files = [
        path
        for path in glob.glob(
            os.path.join(job, "*")
        )
        if os.path.isfile(path)
    ]

    if not files:
        raise RuntimeError(
            "İndirilebilir hikâye bulunamadı."
        )

    _progress.update(
        percent=100,
        text="Hikâye indirildi",
    )

    return sorted(files)
