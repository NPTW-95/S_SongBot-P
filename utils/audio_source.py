import asyncio
import sys
import subprocess
import re
import urllib.request
import json
import urllib.parse
import discord
import yt_dlp
from typing import Dict, Any, List, Optional, Tuple
from config import get_ffmpeg_path

# การตั้งค่า yt-dlp เพื่อสกัดข้อมูลและ Metadata อย่างรวดเร็ว และ Bypass YouTube Client Bot Checks
YTDL_OPTIONS = {
    'format': 'bestaudio/best',
    'extractaudio': True,
    'audioformat': 'best',
    'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
    'restrictfilenames': True,
    'noplaylist': True,
    'nocheckcertificate': True,
    'ignoreerrors': False,
    'logtostderr': False,
    'quiet': True,
    'no_warnings': True,
    'default_search': 'ytsearch1',
    'source_address': '0.0.0.0',
    'skip_download': True,
    'extractor_args': {
        'youtube': {
            'player_client': ['android', 'ios', 'web']
        }
    }
}

ytdl = yt_dlp.YoutubeDL(YTDL_OPTIONS)

def format_duration(duration_seconds: Optional[int]) -> str:
    """แปลงวินาทีให้อยู่ในรูปแบบ MM:SS หรือ HH:MM:SS"""
    if not duration_seconds or duration_seconds <= 0:
        return "🔴 LIVE"
    
    hours = duration_seconds // 3600
    minutes = (duration_seconds % 3600) // 60
    seconds = duration_seconds % 60
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def get_spotify_track_info(url: str) -> Optional[str]:
    """ดึงชื่อเพลงและศิลปินจาก Spotify Link โดยใช้ Open oEmbed API"""
    try:
        if "open.spotify.com/track/" in url:
            encoded_url = urllib.parse.quote(url)
            oembed_url = f"https://open.spotify.com/oembed?url={encoded_url}"
            req = urllib.request.Request(oembed_url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                title = data.get('title', '')
                if title:
                    return title
    except Exception:
        pass
    return None


class YTDLSource(discord.PCMVolumeTransformer):
    """Audio Source ที่จัดการกระบวนการ yt-dlp pipe เข้า FFmpeg โดยตรง ป้องกัน 403 และให้คุณภาพเสียงสูงสุด"""
    def __init__(self, process_ytdl: subprocess.Popen, source: discord.AudioSource, volume: float = 0.5):
        super().__init__(source, volume)
        self.process_ytdl = process_ytdl

    def cleanup(self):
        super().cleanup()
        if self.process_ytdl:
            try:
                self.process_ytdl.terminate()
            except Exception:
                pass


class Track:
    """คลาสเก็บข้อมูลเพลง 1 เพลง"""
    def __init__(self, data: Dict[str, Any], requester: discord.Member):
        self.data = data
        self.requester = requester
        self.title: str = data.get('title', 'Unknown Title')
        self.webpage_url: str = data.get('webpage_url', '') or data.get('original_url', '') or f"https://www.youtube.com/watch?v={data.get('id', '')}"
        self.duration: int = data.get('duration', 0) or 0
        self.duration_str: str = format_duration(self.duration)
        self.thumbnail: str = data.get('thumbnail', '')
        self.uploader: str = data.get('uploader', 'Unknown Artist')
        self.is_live: bool = data.get('is_live', False) or (self.duration == 0)

    @classmethod
    async def create_source(cls, track: 'Track', loop: Optional[asyncio.AbstractEventLoop] = None) -> YTDLSource:
        """สร้าง Discord Audio Source คุณภาพเสียงระดับสูงสุด (48kHz Stereo Lossless Pipe)"""
        ffmpeg_executable = get_ffmpeg_path()
        target_url = track.webpage_url if track.webpage_url else f"ytsearch1:{track.title}"

        # รันกระบวนการสตรีมเสียง yt-dlp เข้า stdout pipe โดยตรง พร้อม client bypass
        cmd_ytdl = [
            sys.executable, '-m', 'yt_dlp',
            '-o', '-',
            '-f', 'bestaudio/best',
            '--extractor-args', 'youtube:player_client=android,ios,web',
            '--quiet',
            '--no-warnings',
            '--no-playlist',
            target_url
        ]

        proc_ytdl = subprocess.Popen(
            cmd_ytdl,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL
        )

        audio = discord.FFmpegPCMAudio(
            proc_ytdl.stdout,
            pipe=True,
            executable=ffmpeg_executable,
            options='-vn'
        )

        return YTDLSource(proc_ytdl, audio)

    @classmethod
    async def from_query(cls, query: str, requester: discord.Member, loop: Optional[asyncio.AbstractEventLoop] = None) -> Tuple[List['Track'], Optional[str]]:
        """
        ดึงข้อมูลเพลงจาก URL หรือคำค้นหา
        คืนค่า: (รายการ Tracks, ชื่อ Playlist ถ้ามี)
        """
        loop = loop or asyncio.get_event_loop()
        
        # ตรวจสอบลิงก์ Spotify
        if "spotify.com" in query:
            spotify_title = await loop.run_in_executor(None, lambda: get_spotify_track_info(query))
            if spotify_title:
                query = spotify_title

        # ตรวจสอบว่าเป็น URL หรือคำค้นหา
        is_url = bool(re.match(r'^https?://', query))
        is_playlist = is_url and ("playlist" in query or "list=" in query)
        
        search_query = query if is_url else f"ytsearch1:{query}"

        def extract():
            opts = dict(YTDL_OPTIONS)
            if is_playlist:
                opts['noplaylist'] = False
            custom_ytdl = yt_dlp.YoutubeDL(opts)
            return custom_ytdl.extract_info(search_query, download=False)

        data = await loop.run_in_executor(None, extract)
        if not data:
            return [], None

        tracks = []
        playlist_title = None

        if 'entries' in data and data['entries']:
            entries = data['entries']
            if not is_url and len(entries) > 0:
                first_entry = entries[0]
                if first_entry:
                    tracks.append(cls(first_entry, requester))
            else:
                playlist_title = data.get('title')
                for entry in entries:
                    if entry:
                        tracks.append(cls(entry, requester))
        else:
            tracks.append(cls(data, requester))

        return tracks, playlist_title

    @classmethod
    async def search_tracks(cls, query: str, requester: discord.Member, limit: int = 5, loop: Optional[asyncio.AbstractEventLoop] = None) -> List['Track']:
        """ค้นหาเพลงหลายรายการเพื่อแสดงตัวเลือกให้ผู้ใช้เลือก"""
        loop = loop or asyncio.get_event_loop()
        search_query = f"ytsearch{limit}:{query}"

        def extract():
            return ytdl.extract_info(search_query, download=False)

        data = await loop.run_in_executor(None, extract)
        tracks = []
        if data and 'entries' in data:
            for entry in data['entries']:
                if entry:
                    tracks.append(cls(entry, requester))
        return tracks
