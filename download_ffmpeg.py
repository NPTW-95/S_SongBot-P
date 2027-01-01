"""
สคริปต์ดาวน์โหลด ffmpeg.exe อัตโนมัติสำหรับ Windows
ทำให้สามารถรันบอทเพลงได้ทันทีโดยไม่ต้องไปตั้งค่า Environment Variable ด้วยตัวเอง
"""

import os
import sys
import urllib.request
import zipfile
import shutil
from pathlib import Path

# ป้องกันปัญหา UnicodeEncodeError บน Windows Console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass


# URL ดาวน์โหลด FFmpeg Essentials build สำหรับ Windows (Gyan.dev)
FFMPEG_ZIP_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
FALLBACK_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"

def download_progress_hook(count, block_size, total_size):
    percent = int(count * block_size * 100 / total_size) if total_size > 0 else 0
    downloaded_mb = (count * block_size) / (1024 * 1024)
    total_mb = total_size / (1024 * 1024) if total_size > 0 else 0
    sys.stdout.write(f"\r📥 กำลังดาวน์โหลด: {percent}% [{downloaded_mb:.1f} MB / {total_mb:.1f} MB]")
    sys.stdout.flush()

def setup_ffmpeg():
    current_dir = Path(__file__).resolve().parent
    target_ffmpeg = current_dir / "ffmpeg.exe"
    
    if target_ffmpeg.is_file():
        print(f"✅ พบ ffmpeg.exe อยู่แล้วที่: {target_ffmpeg}")
        return True

    # ตรวจสอบว่าในเครื่องมี ffmpeg หรือยัง
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        print(f"✅ พบ ffmpeg ในระบบแล้วที่: {system_ffmpeg}")
        return True

    print("🚀 เริ่มการดาวน์โหลด FFmpeg สำหรับ Windows...")
    zip_path = current_dir / "ffmpeg_temp.zip"
    extract_dir = current_dir / "ffmpeg_temp_extracted"

    urls_to_try = [FFMPEG_ZIP_URL, FALLBACK_URL]
    download_success = False

    for url in urls_to_try:
        try:
            print(f"\n🌐 กำลังดาวน์โหลดจาก: {url}")
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req) as response, open(zip_path, 'wb') as out_file:
                total_size = int(response.info().get('Content-Length', -1))
                block_size = 1024 * 64
                count = 0
                while True:
                    buffer = response.read(block_size)
                    if not buffer:
                        break
                    out_file.write(buffer)
                    count += 1
                    download_progress_hook(count, block_size, total_size)
            print("\n✅ ดาวน์โหลดไฟล์ Zip สำเร็จ!")
            download_success = True
            break
        except Exception as e:
            print(f"\n⚠️ ดาวน์โหลดไม่สำเร็จจากลิงก์นี้ ({e}) กำลังลองลิงก์สำรอง...")
            if zip_path.exists():
                zip_path.unlink()

    if not download_success:
        print("\n❌ ไม่สามารถดาวน์โหลด FFmpeg อัตโนมัติได้")
        print("💡 แนะนำ: กรุณาดาวน์โหลด ffmpeg.exe ด้วยตนเองจาก https://www.gyan.dev/ffmpeg/builds/ และนำ ffmpeg.exe มาวางในโฟลเดอร์นี้")
        return False

    try:
        print("📦 กำลังแตกไฟล์ zip เพื่อดึง ffmpeg.exe...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # ค้นหาไฟล์ ffmpeg.exe ด้านใน zip
            ffmpeg_member = None
            for member in zip_ref.namelist():
                if member.endswith("bin/ffmpeg.exe") or member.endswith("ffmpeg.exe"):
                    ffmpeg_member = member
                    break
            
            if ffmpeg_member:
                with zip_ref.open(ffmpeg_member) as source, open(target_ffmpeg, 'wb') as target:
                    shutil.copyfileobj(source, target)
                print(f"🎉 ติดตั้ง ffmpeg.exe เรียบร้อยแล้วที่: {target_ffmpeg}")
            else:
                print("⚠️ ไม่พบ ffmpeg.exe ภายในไฟล์ zip")
                return False

    except Exception as e:
        print(f"❌ เกิดข้อผิดพลาดในการแตกไฟล์: {e}")
        return False
    finally:
        # ลบไฟล์ชั่วคราว
        if zip_path.exists():
            try:
                zip_path.unlink()
            except Exception:
                pass
        if extract_dir.exists():
            try:
                shutil.rmtree(extract_dir)
            except Exception:
                pass

    return True

if __name__ == "__main__":
    setup_ffmpeg()
