import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

# โหลดตัวแปรจากไฟล์ .env
load_dotenv()

# Discord Bot Token
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "").strip()

# Prefix คำสั่งสำหรับบอท
BOT_PREFIX = os.getenv("BOT_PREFIX", "!").strip()

# การตั้งค่าระบบเพลง
DEFAULT_VOLUME = 0.50          # ระดับเสียงเริ่มต้น 50% (0.0 - 2.0)
IDLE_TIMEOUT = 180              # เวลาไม่มีเพลงเล่นก่อนออกจากห้อง (วินาที) 3 นาที
MAX_QUEUE_SIZE = 100            # จำนวนเพลงสูงสุดในคิว

# สี Embed ที่ใช้ในบอท
class Colors:
    PRIMARY = 0x5865F2         # สีม่วง Discord Blurple
    SUCCESS = 0x57F287         # สีเขียว
    WARNING = 0xFEE75C         # สีเหลือง
    ERROR = 0xED4245           # สีแดง
    INFO = 0x3498DB            # สีฟ้า
    DARK = 0x2B2D31            # สีเทาเข้ม Discord Dark

# ตรวจหาตำแหน่งไฟล์ FFmpeg
def get_ffmpeg_path() -> str:
    """
    ตรวจสอบหา ffmpeg binary:
    1. ในโฟลเดอร์ปัจจุบัน (./ffmpeg.exe)
    2. ในโฟลเดอร์ ./bin (./bin/ffmpeg.exe)
    3. ใน System PATH
    """
    base_dir = Path(__file__).resolve().parent
    
    # เช็คใน root directory ของโปรเจกต์
    local_ffmpeg = base_dir / "ffmpeg.exe"
    if local_ffmpeg.is_file():
        return str(local_ffmpeg)
        
    # เช็คในโฟลเดอร์ bin
    bin_ffmpeg = base_dir / "bin" / "ffmpeg.exe"
    if bin_ffmpeg.is_file():
        return str(bin_ffmpeg)
        
    # เช็คใน System PATH
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
        
    # Default fallback
    return "ffmpeg"
