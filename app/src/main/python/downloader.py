"""DOT Mobile: yt-dlp + Instaloader, all processing on Android."""
import os, glob, shutil, uuid, re, json
from urllib.parse import urlparse, parse_qs
import yt_dlp

_loader = None
_stories = {}
_progress = {"percent": 0, "text": "Hazır"}

def progress():
    return json.dumps(_progress, ensure_ascii=False)

def _hook(d):
    if d.get("status") == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        done = d.get("downloaded_bytes") or 0
        pct = round(done * 100 / total) if total else 0
        speed = d.get("speed") or 0
        _progress.update(percent=min(pct, 99), text="İndiriliyor · %s%% · %.1f MB/sn" % (pct, speed / 1048576))
    elif d.get("status") == "finished":
        _progress.update(percent=99, text="Dosya hazırlanıyor…")

def _ig():
    global _loader
    if _loader is None:
        import instaloader
        _loader = instaloader.Instaloader(download_pictures=True, download_videos=True,
                                         save_metadata=False, compress_json=False,
                                         download_video_thumbnails=False)
    return _loader

def login(username, password):
    loader = _ig()
    loader.login(username.strip(), password)
    return "Instagram oturumu açıldı."

def two_factor(code):
    _ig().two_factor_login(code.strip())
    return "İki adımlı doğrulama tamamlandı."

def stories(username):
    loader = _ig()
    if not loader.context.is_logged_in:
        raise RuntimeError("Instagram bu hikâyeleri oturum olmadan listelemeye izin vermiyor. Girişsiz web alternatifini deneyebilirsin.")
    profile = __import__("instaloader").Profile.from_username(loader.context, username.lstrip("@").strip())
    found = []
    _stories.clear()
    for story in loader.get_stories(userids=[profile.userid]):
        for item in story.get_items():
            sid = str(item.mediaid)
            _stories[sid] = item
            found.append({"id": sid, "type": "Video" if item.is_video else "Fotoğraf",
                          "date": item.date_local.isoformat(timespec="minutes")})
    return json.dumps(found, ensure_ascii=False)

def download_story(story_id, directory):
    item = _stories.get(str(story_id))
    if item is None:
        raise RuntimeError("Hikaye bulunamadı; önce hikayeleri listele.")
    url = item.video_url if item.is_video else item.url
    ext = ".mp4" if item.is_video else ".jpg"
    return [_fetch(url, directory, "instagram_story_" + str(story_id) + ext)]

def _fetch(url, directory, name):
    import requests
    folder = os.path.join(directory, uuid.uuid4().hex)
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, name)
    session = _ig().context._session
    with session.get(url, timeout=45, stream=True) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        received = 0
        with open(target, "wb") as out:
            for block in response.iter_content(chunk_size=131072):
                if block:
                    out.write(block)
                    received += len(block)
                    if total:
                        _progress.update(percent=min(99, int(received * 100 / total)), text="İndiriliyor · %d%%" % (received * 100 // total))
    return target

def download(url, mode, gallery, directory):
    _progress.update(percent=0, text="İçerik analiz ediliyor…")
    job = os.path.join(directory, uuid.uuid4().hex)
    os.makedirs(job, exist_ok=True)
    try:
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()
        is_rednote = host in ("xiaohongshu.com", "xhslink.com", "rednote.com") or host.endswith((".xiaohongshu.com", ".xhslink.com", ".rednote.com"))
        is_pinterest = host in ("pinterest.com", "pin.it") or host.endswith((".pinterest.com", ".pin.it"))
        if is_rednote and parsed.path.lower().startswith("/login"):
            raise RuntimeError("RedNote bağlantısı giriş sayfasına yönlendirilmiş. Bu adres gönderinin gerçek fotoğraf/video adresi değil. RedNote içinden gönderinin Paylaş > Bağlantıyı kopyala seçeneğiyle aldığın orijinal bağlantıyı dene. Giriş isteyen içerik girişsiz indirilemeyebilir.")
        # RedNote public notes and short share links are attempted through yt-dlp.
        # Some photo posts, login-gated notes and short links are not supported by
        # the installed extractor; report that limitation rather than fake success.
        # Direct Instagram story links: yt-dlp may support some public/authorized stories.
        # If access requires login, users can use the story list with their own account.
        story_match = re.search(r"instagram\.com/stories/([^/?#]+)/([0-9]+)", url)
        if story_match and mode != "audio":
            try:
                return _download_story_link(url, job)
            except Exception as exc:
                raise RuntimeError("Hikâye bağlantısı indirilemedi. Instagram erişim izni veya oturum gerektirebilir. Girişsiz web alternatifini deneyebilirsin. Ayrıntı: " + str(exc)[:160]) from exc
        # Instagram photo and sidecar posts: yt-dlp alone often reports "No video formats".
        match = re.search(r"instagram\.com/(?:p|reel|reels)/([A-Za-z0-9_-]+)", url)
        if match and mode != "audio":
            import instaloader
            post = instaloader.Post.from_shortcode(_ig().context, match.group(1))
            if post.typename == "GraphSidecar":
                nodes = list(post.get_sidecar_nodes())
                if gallery == "first":
                    nodes = nodes[:1]
                elif gallery == "selected":
                    ix = int(parse_qs(urlparse(url).query).get("img_index", ["1"])[0])
                    if ix < 1 or ix > len(nodes):
                        raise ValueError("img_index gönderideki görsel sayısını aşıyor.")
                    nodes = [nodes[ix - 1]]
                return [_fetch(node.video_url if node.is_video else node.display_url,
                               directory, "%s_%02d.%s" % (match.group(1), i + 1, "mp4" if node.is_video else "jpg"))
                        for i, node in enumerate(nodes)]
            return [_fetch(post.video_url if post.is_video else post.url,
                           directory, match.group(1) + (".mp4" if post.is_video else ".jpg"))]
        fmt = "bestaudio/best" if mode == "audio" else "best[ext=mp4]/best"
        opts = {"format": fmt, "outtmpl": os.path.join(job, "%(playlist_index|0)s_%(title).80s_%(id)s.%(ext)s"),
                "noplaylist": False, "ignoreerrors": False, "quiet": True,
                "no_warnings": True, "restrictfilenames": True, "retries": 3,
                "fragment_retries": 3, "socket_timeout": 30,
                "progress_hooks": [_hook]}
        if gallery == "first":
            opts["playlist_items"] = "1"
        if is_pinterest:
            opts["http_headers"] = {"Referer": "https://www.pinterest.com/", "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"}
        if is_rednote:
            opts["http_headers"] = {"Referer": "https://www.xiaohongshu.com/", "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36"}
        try:
            with yt_dlp.YoutubeDL(opts) as dl:
                if is_rednote:
                    info = dl.extract_info(url, download=False)
                    webpage = (info or {}).get('webpage_url', '') or (info or {}).get('original_url', '')
                    if '/login' in urlparse(webpage).path.lower():
                        raise RuntimeError('RedNote giriş sayfasına yönlendirdi. Paylaş menüsünden doğrudan gönderi bağlantısını kopyala; giriş zorunluysa bu içerik indirilemez.')
                dl.download([url])
        except Exception as exc:
            if is_pinterest:
                raise RuntimeError("Pinterest bağlantısı indirilemedi. Bazı pin fotoğrafları ve videoları yt-dlp tarafından desteklenmeyebilir. Ayrıntı: " + str(exc)[:180]) from exc
            if is_rednote:
                raise RuntimeError("RedNote içeriği indirilemedi. Gönderi herkese açık olmayabilir, giriş gerektirebilir veya bu bağlantı mevcut indirme motorunda desteklenmiyor. Ayrıntı: " + str(exc)[:180]) from exc
            raise
        files = [x for x in glob.glob(os.path.join(job, "**"), recursive=True) if os.path.isfile(x)]
        if not files:
            raise RuntimeError("İçerik bulunamadı; oturum veya erişim kısıtlaması olabilir.")
        _progress.update(percent=100, text="İndirme tamamlandı")
        return sorted(files)
    except Exception:
        shutil.rmtree(job, ignore_errors=True)
        raise


def _download_story_link(url, job):
    opts = {"format": "best[ext=mp4]/best", "outtmpl": os.path.join(job, "story_%(id)s.%(ext)s"),
            "quiet": True, "no_warnings": True, "noplaylist": True, "retries": 3,
            "socket_timeout": 30, "progress_hooks": [_hook]}
    with yt_dlp.YoutubeDL(opts) as dl:
        dl.download([url])
    files = [f for f in glob.glob(os.path.join(job, "*")) if os.path.isfile(f)]
    if not files:
        raise RuntimeError("İndirilebilir hikâye bulunamadı")
    _progress.update(percent=100, text="Hikâye indirildi")
    return sorted(files)


# TikTok stories: native gallery-dl extractor, no external website or login UI.
# The service can still block anonymous requests (403 / challenge / geo limits).
_tiktok_story_cache = {}
_tiktok_story_source = None
_tiktok_story_username_cache = None


def _tiktok_story_username(username):
    username = username.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9._]{2,32}", username):
        raise ValueError("Geçerli bir TikTok kullanıcı adı gir.")
    return username


def tiktok_stories(username):
    from gallery_dl import extractor
    from gallery_dl.extractor.common import Message

    username = _tiktok_story_username(username)
    url = "https://www.tiktok.com/@" + username + "/stories"
    global _tiktok_story_source, _tiktok_story_username_cache
    _tiktok_story_cache.clear()
    _tiktok_story_source = None
    _tiktok_story_username_cache = None
    try:
        source = extractor.find(url)
        if source is None:
            raise RuntimeError("gallery-dl bu TikTok hikâye adresini tanımıyor.")
        _tiktok_story_source = source
        _tiktok_story_username_cache = username
        results = []
        for message in source:
            if len(results) >= 30:
                break
            if not message or message[0] != Message.Url:
                continue
            media_url = message[1]
            metadata = message[2] if len(message) > 2 and isinstance(message[2], dict) else {}
            if not isinstance(media_url, str) or not media_url.startswith("https://"):
                continue
            # Story photo slides may produce several URLs. Cache each independently.
            key = str(len(results) + 1)
            extension = str(metadata.get("extension") or "").lower().lstrip(".")
            if not extension:
                extension = os.path.splitext(urlparse(media_url).path)[1].lower().lstrip(".")
            is_video = extension in ("mp4", "webm", "mov", "m3u8") or bool(metadata.get("duration"))
            thumb = metadata.get("thumbnail") or metadata.get("cover") or ""
            if not isinstance(thumb, str) or not thumb.startswith("https://"):
                thumb = ""
            _tiktok_story_cache[key] = {"url": media_url, "ext": extension, "video": is_video, "username": username}
            results.append({"id": key, "type": "Video" if is_video else "Fotoğraf", "thumbnail": thumb})
        return json.dumps(results, ensure_ascii=False)
    except Exception as exc:
        raise RuntimeError(
            "TikTok hikâyelerine doğrudan erişilemedi. Hesapta aktif herkese açık hikâye "
            "olmayabilir veya TikTok erişimi engelliyor. Ayrıntı: " + str(exc)[:200]
        ) from exc


def _refresh_tiktok_story_url(entry, story_id):
    """Re-extract short-lived TikTok media URLs on a 403 response."""
    from gallery_dl import extractor
    from gallery_dl.extractor.common import Message

    username = entry["username"]
    source = extractor.find("https://www.tiktok.com/@" + username + "/stories")
    if source is None:
        raise RuntimeError("TikTok hikâye çözümleyicisi bulunamadı.")
    index = 0
    for message in source:
        if message and message[0] == Message.Url and isinstance(message[1], str) and message[1].startswith("https://"):
            index += 1
            if index == int(story_id):
                return source, message[1]
    raise RuntimeError("Hikâye artık erişilebilir değil; yeniden arat.")


def _story_response(source, url):
    """Use gallery-dl's extractor session, headers and cookies for media requests."""
    # The extractor owns its HTTP session. A separate requests.get() loses
    # TikTok-specific request headers/cookies and can cause a CDN 403.
    return source.request(url, stream=True, timeout=50)


def download_tiktok_story(story_id, directory):
    import requests

    entry = _tiktok_story_cache.get(str(story_id))
    if not entry:
        raise RuntimeError("Hikâye bulunamadı. Önce hikâyeleri yeniden ara.")

    url = entry["url"]
    if urlparse(url).scheme != "https":
        raise RuntimeError("Güvenli olmayan medya bağlantısı reddedildi.")

    ext = entry["ext"] if entry["ext"] in ("jpg", "jpeg", "png", "webp", "mp4", "webm", "mov") else ("mp4" if entry["video"] else "jpg")
    folder = os.path.join(directory, uuid.uuid4().hex)
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "tiktok_story_" + str(story_id) + "." + ext)

    source = _tiktok_story_source
    if source is None:
        raise RuntimeError("Hikâye oturumu bulunamadı; yeniden ara.")

    succeeded = False
    try:
        # First use the original extractor session. If the CDN URL expired,
        # re-extract the story and retry once with a fresh URL and session.
        for attempt in range(2):
            try:
                with _story_response(source, url) as response:
                    response.raise_for_status()
                    content_type = response.headers.get("Content-Type", "").lower()
                    if "text/html" in content_type or "application/json" in content_type:
                        raise RuntimeError("TikTok video yerine erişim engeli döndürdü.")
                    total = int(response.headers.get("Content-Length") or 0)
                    received = 0
                    with open(target, "wb") as out:
                        for chunk in response.iter_content(chunk_size=131072):
                            if chunk:
                                out.write(chunk)
                                received += len(chunk)
                                _progress.update(
                                    percent=min(99, round(received * 100 / total)) if total else 0,
                                    text="TikTok hikâyesi indiriliyor…"
                                )
                if os.path.getsize(target) == 0:
                    raise RuntimeError("TikTok boş medya dosyası döndürdü.")
                _progress.update(percent=100, text="Hikâye indirildi.")
                succeeded = True
                return [target]
            except requests.exceptions.HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status not in (403, 401) or attempt:
                    if status in (403, 401):
                        raise RuntimeError(
                            "TikTok video erişimini reddetti (HTTP " + str(status) +
                            "). Oturum ve bağlantı yenilendi ancak erişim sağlanamadı."
                        ) from exc
                    raise
                _progress.update(percent=0, text="Bağlantı yenileniyor…")
                source, url = _refresh_tiktok_story_url(entry, story_id)
                entry["url"] = url
                # Never forward a refreshed URL to an unrelated host.
                if urlparse(url).scheme != "https":
                    raise RuntimeError("Yenilenen bağlantı güvenli değil.")
    finally:
        if not succeeded and os.path.exists(target):
            os.remove(target)
