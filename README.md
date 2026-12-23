# youtube-video-conversor

A small personal command-line tool that downloads a public YouTube video as an MP4 file, or just its audio as an MP3. Built on top of [yt-dlp](https://github.com/yt-dlp/yt-dlp) and ffmpeg.

## Features

- Download a video as MP4 (H.264 + AAC when available, so it plays almost everywhere)
- Download video only, without the audio track
- Download audio only, converted to MP3
- Single videos only: playlist links download just the linked video
- Runs from anywhere as the `video-conversor` command; you choose once where files are saved

## Requirements

- Python 3.10+
- [ffmpeg](https://ffmpeg.org/) available in your `PATH` (on macOS: `brew install ffmpeg`)
- [Node.js](https://nodejs.org/) or [Deno](https://deno.com/) in your `PATH` (YouTube needs a JavaScript runtime; without it, high resolutions can fail with `HTTP Error 403`)

## Install

```sh
pipx install .          # recommended: puts `video-conversor` on your PATH
# or, inside a virtualenv:
pip install .
```

Then choose where the files go:

```sh
video-conversor setup
```

It asks for a base folder (press Enter to accept the default, your user's **Documents** folder on macOS, Linux and Windows) and creates:

```
<path>/joaomadeiraxyz-video-conversor/video
<path>/joaomadeiraxyz-video-conversor/audio
```

The choice is saved in `~/.joaomadeiraxyz-video-conversor.json`. Run `setup` again any time to change it, or `video-conversor setup --path <folder>` to skip the prompt. If you skip `setup`, the first download asks the same question.

## Usage

```sh
video-conversor "<url>" [--no-audio | --no-video] [--quality low|medium|high|highest|4k] [--base64] [--cookies-from-browser [BROWSER]]
```

| Command | Result |
|---|---|
| `video-conversor "<url>"` | `video/<title>.mp4` with video and audio |
| `video-conversor "<url>" --no-audio` | `video/<title>.mp4` with video only, no audio |
| `video-conversor "<url>" --no-video` | `audio/<title>.mp3` with audio only |

`--no-audio` and `--no-video` cannot be used together.

`--base64` also writes `<file>.txt` next to the download (e.g. `video/<title>.txt`), containing the file as a base64 Data URI on a single line (`data:video/mp4;base64,...`, or `data:audio/mpeg;base64,...` for MP3). It works with any of the modes above.

### Cookies (login)

Some sites (Instagram, mostly) require a logged-in session. `--cookies-from-browser` makes yt-dlp read the login cookies of your browser: `--cookies-from-browser` alone uses Chrome, or pass another one (`safari`, `firefox`, `edge`, `brave`...). On macOS, the first time, Keychain asks for permission to read Chrome's cookies (and the terminal may need Full Disk Access for Safari). Put the URL before the flag, or use `--cookies-from-browser=chrome`, so the URL is not read as the browser name.

### Quality

`--quality` picks the video resolution from what is available for that specific video:

| Value | Resolution |
|---|---|
| `low` | the lowest available |
| `medium` | the middle one in the list of available resolutions |
| `high` | the highest available up to 1080p |
| `highest` | the highest available up to 1440p |
| `4k` | the highest available (2160p when the video has it) |

Without `--quality`, the best H.264 version is downloaded (usually up to 1080p). `--quality` is ignored with `--no-video`. `highest` and `4k` may pick 1440p/2160p, which YouTube only serves as VP9/AV1, so the MP4 may not play in some players (e.g. QuickTime).

### Examples

```sh
# Full video
video-conversor "https://www.youtube.com/watch?v=jNQXAC9IVRw"

# Audio only
video-conversor "https://www.youtube.com/watch?v=jNQXAC9IVRw" --no-video

# Smallest video file
video-conversor "https://www.youtube.com/watch?v=jNQXAC9IVRw" --quality low
```

## Project structure

```
video_conversor.py   # the whole tool
pyproject.toml       # packaging and the `video-conversor` command
```

## Notes

- If YouTube changes something and downloads start failing, upgrade yt-dlp: `pipx upgrade video-conversor` (or `pip install -U yt-dlp`).
- Only download content you have the right to download.
