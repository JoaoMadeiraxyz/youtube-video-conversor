"""video-conversor: download a YouTube video as MP4 or its audio as MP3."""
import argparse
import base64
import json
import mimetypes
import os
import subprocess
import sys
from pathlib import Path

APP = "joaomadeiraxyz-video-conversor"
CONFIG = Path.home() / f".{APP}.json"


def documents_dir() -> Path:
    """The OS user's Documents folder (macOS, Linux, Windows)."""
    home = Path.home()
    if sys.platform == "win32":
        import winreg  # Documents may be relocated (e.g. OneDrive), so ask the registry
        key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0]))
    if sys.platform.startswith("linux"):
        try:
            out = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True, text=True).stdout.strip()
            if out and Path(out) != home:
                return Path(out)
        except OSError:
            pass
    return home / "Documents"


def setup(path: str | None = None) -> Path:
    """Create <path>/<APP>/{video,audio} and remember the choice."""
    default = documents_dir()
    if path is None:
        try:
            path = input(f"Where should the folders be created? [{default}]: ").strip()
        except EOFError:
            path = ""
    root = (Path(path).expanduser() if path else default) / APP
    for sub in ("video", "audio"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({"root": str(root)}))
    print(f"Folders ready in {root}")
    return root


def get_root() -> Path:
    if CONFIG.exists():
        root = Path(json.loads(CONFIG.read_text())["root"])
        for sub in ("video", "audio"):  # recreate if the user deleted them
            (root / sub).mkdir(parents=True, exist_ok=True)
        return root
    return setup()  # first run


def pick_height(url: str, quality: str, browser: str | None = None) -> int:
    """Lowest, middle, best up to 1080p, best up to 1440p, or highest video resolution available for this URL."""
    from yt_dlp import YoutubeDL

    opts = {"quiet": True, "noplaylist": True, "js_runtimes": {"node": {}, "deno": {}}}
    if browser:
        opts["cookiesfrombrowser"] = (browser,)
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    heights = sorted({f["height"] for f in info["formats"] if f.get("height") and f.get("vcodec") != "none"})
    if not heights:
        sys.exit("No video resolutions found for this URL.")
    return {"low": heights[0], "medium": heights[len(heights) // 2], "high": max([x for x in heights if x <= 1080] or heights[:1]),
            "highest": max([x for x in heights if x <= 1440] or heights[:1]),
            "4k": heights[-1]}[quality]


def download(url: str, no_audio: bool, no_video: bool, quality: str | None = None, b64: bool = False, browser: str | None = None) -> None:
    from yt_dlp import YoutubeDL

    root = get_root()
    opts = {
        "outtmpl": str(root / "video" / "%(title)s.%(ext)s"),
        "format": "bv*[vcodec^=avc1]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",  # H.264+AAC
        "merge_output_format": "mp4",
        "noplaylist": True,
        "js_runtimes": {"node": {}, "deno": {}},  # YouTube needs a JS runtime for full formats
    }
    if browser:
        opts["cookiesfrombrowser"] = (browser,)
    h = f"[height={pick_height(url, quality, browser)}]" if quality and not no_video else ""  # ignored with --no-video
    if h:
        opts["format"] = f"bv*{h}[vcodec^=avc1]+ba[ext=m4a]/b{h}[ext=mp4]/bv*{h}+ba/b{h}"
    if no_audio:
        opts["format"] = f"bv{h}[vcodec^=avc1]/bv{h}"
        opts["postprocessors"] = [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}]
    elif no_video:
        opts["outtmpl"] = str(root / "audio" / "%(title)s.%(ext)s")
        opts["format"] = "ba/b"
        opts["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3"}]
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url)
    if b64:
        f = Path(info["requested_downloads"][0]["filepath"])
        out = f.with_suffix(".txt")
        mime = mimetypes.guess_type(f.name)[0]  # mp4 -> video/mp4, mp3 -> audio/mpeg
        out.write_text(f"data:{mime};base64," + base64.b64encode(f.read_bytes()).decode())
        print(f"Data URI written to {out}")


def main() -> None:
    p = argparse.ArgumentParser(
        prog="video-conversor",
        description="Download a YouTube video as MP4 (default) or audio as MP3.",
        epilog="Run 'video-conversor setup' to (re)choose where the folders are created.",
    )
    p.add_argument("target", metavar="URL|setup", help="YouTube URL, or 'setup'")
    p.add_argument("--path", help="with 'setup': base folder, skips the prompt")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--no-audio", action="store_true", help="video only, no audio track (MP4)")
    g.add_argument("--no-video", action="store_true", help="audio only (MP3)")
    p.add_argument("--quality", choices=["low", "medium", "high", "highest", "4k"], help="video resolution: lowest, middle, best up to 1080p, best up to 1440p (highest), or highest available (4k); ignored with --no-video")
    p.add_argument("--base64", action="store_true", help="also write <file>.txt next to the download, with the file as a base64 Data URI")
    p.add_argument("--cookies-from-browser", nargs="?", const="chrome", metavar="BROWSER", help="use the login cookies of this browser (default: chrome), e.g. for Instagram posts that require login")
    a = p.parse_args()
    if a.target == "setup":
        setup(a.path)
    else:
        download(a.target, a.no_audio, a.no_video, a.quality, a.base64, a.cookies_from_browser)


if __name__ == "__main__":
    main()
