import os
import tempfile
import yt_dlp


class VideoDownloader:
    """Downloads audio from YouTube videos using yt-dlp."""

    def __init__(self, output_dir=None):
        self.output_dir = output_dir or tempfile.gettempdir()

    def download_audio(self, url, progress_callback=None):
        """Download audio from a YouTube URL.

        Returns a dict with title, duration, channel, url, and audio_path.
        """
        def progress_hook(d):
            if not progress_callback:
                return
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                downloaded = d.get("downloaded_bytes", 0)
                if total > 0:
                    progress_callback(downloaded / total)
            elif d["status"] == "finished":
                progress_callback(1.0)

        output_template = os.path.join(self.output_dir, "%(id)s.%(ext)s")

        ydl_opts = {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "outtmpl": output_template,
            "progress_hooks": [progress_hook],
            "quiet": True,
            "no_warnings": True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            meta = ydl.extract_info(url, download=True)

        audio_path = os.path.join(self.output_dir, f"{meta['id']}.mp3")

        return {
            "title": meta.get("title", "Unknown"),
            "duration": meta.get("duration", 0),
            "channel": meta.get("channel", "Unknown"),
            "url": url,
            "audio_path": audio_path,
        }

    @staticmethod
    def cleanup(audio_path):
        """Remove the temporary audio file."""
        try:
            if audio_path and os.path.exists(audio_path):
                os.remove(audio_path)
        except OSError:
            pass
