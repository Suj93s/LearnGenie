import yt_dlp
import os

def download_captions(video_url):
    os.makedirs("downloads", exist_ok=True)

    ydl_opts = {
        'skip_download': True,
        'writesubtitles': True,
        'writeautomaticsub': True,
        'subtitleslangs': ['en'],
        'outtmpl': 'downloads/%(id)s.%(ext)s',
        'sleep_interval': 2,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0'
        }
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(video_url, download=True)
        video_id = info['id']

    return f"downloads/{video_id}.en.vtt"