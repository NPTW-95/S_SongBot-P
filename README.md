# 🎵 Discord Music Bot (Python)

บอทเพลง Discord คุณภาพสูง พัฒนาด้วย **Python**, **discord.py**, **yt-dlp** และ **FFmpeg** 
รองรับคำสั่งแบบ **Slash Commands (`/`)**, **Prefix Commands (`!`)** และมี **Interactive UI Buttons** ให้กดควบคุมบน Discord ได้ทันที!

---

## ✨ ฟีเจอร์เด่น (Features)

- 🎧 **เล่นเพลงคุณภาพสูง**: สตรีมเสียงลื่นไหลจาก YouTube, Spotify, SoundCloud หรือลิงก์ตรง
- 🔍 **ค้นหาเพลงอัจฉริยะ**: ค้นหาผ่านชื่อเพลง หรือใช้คำสั่ง `/search` เพื่อเลือกจากรายการ 5 เพลง
- 🎮 **Interactive UI Controls**: มีปุ่มกด Play/Pause, Skip, Stop, Loop, Shuffle, Queue, Volume บนการ์ดเพลง
- 📑 **ระบบคิวเพลง (Queue)**: รองรับการต่อคิวเพลง, แทรกลิสต์, ปรับหน้าคิว (Pagination)
- 🔁 **โหมด Loop หลากหลาย**: ปิด / ซ้ำเพลงเดิม (`track`) / ซ้ำทั้งคิว (`queue`)
- 🔀 **สลับคิว (Shuffle)**: สุ่มลำดับเพลงในคิว
- 📊 **Progress Bar แสดงสถานะ**: แสดงแถบเวลาของเพลงแบบ Real-time
- 💤 **Auto-Disconnect**: ออกจากห้องเสียงอัตโนมัติเมื่อไม่มีคนฟังหรือไม่มีการเล่นเพลงเกิน 3 นาที เพื่อประหยัดทรัพยากร
- 🚀 **ติดตั้งและใช้งานง่าย**: มีสคริปต์ดาวน์โหลด FFmpeg และรันบอทในคลิกเดียว

---

## 📋 คำสั่งทั้งหมด (Commands List)

| Slash Command | Prefix Command | คำอธิบาย |
| :--- | :--- | :--- |
| `/play <ชื่อ/URL>` | `!play <ชื่อ/URL>` | ค้นหาและเล่นเพลง หรือเพิ่มเข้าคิว (รองรับ YouTube/Spotify/Playlist) |
| `/search <คำค้นหา>` | - | ค้นหาเพลงแล้วแสดง Dropdown ให้เลือก 5 เพลง |
| `/pause` | `!pause` | พักการเล่นเพลงชั่วคราว |
| `/resume` | `!resume` | เล่นเพลงต่อ |
| `/skip` | `!skip` | ข้ามเพลงปัจจุบันไปยังเพลงถัดไป |
| `/stop` | `!stop` | หยุดเล่นและล้างคิวเพลงทั้งหมด |
| `/nowplaying` | `!np` | ดูข้อมูลเพลงปัจจุบันพร้อม Progress Bar |
| `/queue` | `!queue` | แสดงรายการเพลงในคิว พร้อมปุ่มเปลี่ยนหน้า |
| `/loop <mode>` | `!loop` | ตั้งค่าโหมดเล่นซ้ำ (`off`, `track`, `queue`) |
| `/shuffle` | `!shuffle` | สลับลำดับเพลงในคิวแบบสุ่ม |
| `/volume <1-200>` | `!vol` | ปรับระดับเสียง (1% - 200%) |
| `/remove <ลำดับ>` | `!remove` | ลบเพลงออกจากคิวตามลำดับที่ |
| `/clear` | `!clear` | ล้างคิวเพลงทั้งหมด |
| `/disconnect` | `!leave` | ให้บอทออกจากห้องเสียง |
| `/help` | `!help` | แสดงเมนูช่วยเหลือและวิธีใช้งานคำสั่ง |
| `/ping` | `!ping` | เช็คค่าความหน่วง (Latency) ของบอท |
| `/info` | `!info` | ดูข้อมูลสถิติของบอท |

---

## 🛠️ วิธีการติดตั้งและเริ่มใช้งาน (Step-by-Step Setup)

### ขั้นตอนที่ 1: สร้าง Bot ใน Discord Developer Portal

1. ไปที่เว็บไซต์ [Discord Developer Portal](https://discord.com/developers/applications) แล้วเข้าสู่ระบบ
2. กดปุ่ม **"New Application"** ทางขวาบน ตั้งชื่อแอปพลิเคชันของคุณ
3. ไปที่เมนู **"Bot"** ทางแถบซ้าย:
   - กดปุ่ม **"Reset Token"** แล้วทำการคัดลอก **Bot Token** เก็บไว้
   - เลื่อนลงมาที่หัวข้อ **"Privileged Gateway Intents"** และเปิดสวิตช์ทั้ง 3 ตัว:
     - ✅ **PRESENCE INTENT**
     - ✅ **SERVER MEMBERS INTENT**
     - ✅ **MESSAGE CONTENT INTENT**
   - กด **Save Changes**
4. ไปที่เมนู **"OAuth2"** > **"URL Generator"**:
   - ในช่อง **SCOPES** ให้ติ๊ก: `bot` และ `applications.commands`
   - ในช่อง **BOT PERMISSIONS** ให้ติ๊ก:
     - `Send Messages`
     - `Embed Links`
     - `Attach Files`
     - `Read Message History`
     - `Connect`
     - `Speak`
     - `Use Voice Activity`
   - คัดลอก **Generated URL** ด้านล่างสุด นำไปเปิดในเบราว์เซอร์เพื่อเชิญบอทเข้า Discord Server ของคุณ

---

### ขั้นตอนที่ 2: ตั้งค่า Token ในโปรเจกต์

เปิดไฟล์ `.env` ในโฟลเดอร์นี้ แล้วนำ Token ที่ได้มาวาง:

```env
DISCORD_TOKEN=your_actual_token_here
BOT_PREFIX=!
```

---

### ขั้นตอนที่ 3: เริ่มรันบอท (สำหรับ Windows)

คุณสามารถเลือกรันได้ 2 วิธี:

#### วิธีที่ 1: ดับเบิลคลิกไฟล์ Batch (แนะนำ)
ดับเบิลคลิกที่ไฟล์ **`start_bot.bat`**
- สคริปต์จะตรวจสอบ dependencies
- ดาวน์โหลด `ffmpeg.exe` ให้อัตโนมัติ (หากยังไม่มีในเครื่อง)
- เริ่มต้นรันบอททันที

#### วิธีที่ 2: รันผ่าน Terminal / PowerShell
```powershell
# ติดตั้ง dependencies
pip install -r requirements.txt

# ดาวน์โหลด ffmpeg.exe (รันเพียงครั้งแรก)
python download_ffmpeg.py

# รันบอท
python main.py
```

---

## 📁 โครงสร้างโปรเจกต์ (Project Structure)

```
f:\Python\song\
├── .env                    # ไฟล์เก็บ Token ของ Discord Bot
├── .env.example            # ไฟล์ตัวอย่างการตั้งค่า Environment
├── config.py               # การตั้งค่าบอท (สี Embed, Timeout, Volume)
├── requirements.txt        # รายการ Python Packages
├── download_ffmpeg.py      # สคริปต์ดาวน์โหลด FFmpeg อัตโนมัติ
├── start_bot.bat           # สคริปต์คลิกเดียวรันบอทบน Windows
├── main.py                 # จุดเริ่มต้นโปรแกรม โหลด Cogs และ Event ต่างๆ
├── cogs/
│   ├── music.py            # คำสั่งระบบเพลง (Slash & Prefix Commands)
│   └── general.py          # คำสั่งทั่วไป (/help, /ping, /info)
└── utils/
    ├── audio_source.py     # ระบบประมวลผลเสียงผ่าน yt-dlp & FFmpeg
    ├── music_player.py     # ตัวจัดการคิวเพลง (Queue Manager) และ State
    └── ui_views.py         # ส่วนประกอบปุ่มและเมนูเลือกเพลงบน Discord UI
```

---

## ❓ การแก้ไขปัญหาที่พบบ่อย (Troubleshooting)

1. **บอทเข้าห้องเสียงแต่ไม่มีเสียงเพลง:**
   - ตรวจสอบว่าในโฟลเดอร์มีไฟล์ `ffmpeg.exe` หรือไม่ หากไม่มีให้รัน `python download_ffmpeg.py`
   - ตรวจสอบว่าติดตั้ง `PyNaCl` เรียบร้อยแล้วหรือไม่ (`pip install PyNaCl`)

2. **บอทไม่ตอบสนองต่อคำสั่ง Slash (`/`):**
   - หลังเปิดบอทขึ้นมา อาจต้องรอประมาณ 1-2 นาทีเพื่อให้ Discord Gateway ซิงค์คำสั่ง Slash
   - ตรวจสอบว่าตอนเชิญบอทได้ติ๊กเลือก `applications.commands` หรือไม่

3. **ขึ้นข้อความ "Privileged Intents Required":**
   - ไปที่ [Discord Developer Portal](https://discord.com/developers/applications) > เลือกบอท > ไปที่เมนู **Bot** > เปิดสวิตช์ **MESSAGE CONTENT INTENT** และ **SERVER MEMBERS INTENT**
