"""DOT Mobile: yt-dlp + Instaloader, all processing on Android."""
import os, glob, shutil, uuid, re, json
import yt_dlp

_loader = None
_stories = {}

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
        raise RuntimeError("Hikayeler için önce Instagram hesabına giriş yap.")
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
        with open(target, "wb") as out:
            for block in response.iter_content(chunk_size=131072):
                if block:
                    out.write(block)
    return target

def download(url, mode, gallery, directory):
    job = os.path.join(directory, uuid.uuid4().hex)
    os.makedirs(job, exist_ok=True)
    try:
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
                    from urllib.parse import urlparse, parse_qs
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
                "fragment_retries": 3, "socket_timeout": 30}
        if gallery == "first":
            opts["playlist_items"] = "1"
        with yt_dlp.YoutubeDL(opts) as dl:
            dl.download([url])
        files = [x for x in glob.glob(os.path.join(job, "**"), recursive=True) if os.path.isfile(x)]
        if not files:
            raise RuntimeError("İçerik bulunamadı; oturum veya erişim kısıtlaması olabilir.")
        return sorted(files)
    except Exception:
        shutil.rmtree(job, ignore_errors=True)
        raise
