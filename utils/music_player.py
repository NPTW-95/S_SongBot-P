import asyncio
import random
import time
import discord
from typing import List, Optional
from config import DEFAULT_VOLUME, IDLE_TIMEOUT, Colors
from utils.audio_source import Track
from utils.ui_views import MusicControlView


def create_progress_bar(current_secs: int, total_secs: int, length: int = 15) -> str:
    """สร้าง Progress Bar แบบสวยงาม 🔘▬▬▬▬▬▬▬▬▬"""
    if total_secs <= 0:
        return "🔴 [สตรีมสด / LIVE]"
    
    progress = min(1.0, max(0.0, current_secs / total_secs))
    filled_length = int(length * progress)
    
    bar = "▬" * filled_length + "🔘" + "▬" * (length - filled_length - 1)
    return bar[:length]


class MusicPlayer:
    """คลาสจัดการการเล่นเพลงสำหรับแต่ละ Discord Server (Guild)"""
    def __init__(self, bot: discord.Client, guild: discord.Guild):
        self.bot = bot
        self.guild = guild
        self.queue: List[Track] = []
        self.current: Optional[Track] = None
        self.voice_client: Optional[discord.VoiceClient] = None
        self.text_channel: Optional[discord.TextChannel] = None
        self.now_playing_message: Optional[discord.Message] = None
        
        self.volume: float = DEFAULT_VOLUME
        self.loop_mode: str = "off"  # "off", "track", "queue"
        self.start_time: float = 0.0
        
        self.next_event = asyncio.Event()
        self.audio_player_task = self.bot.loop.create_task(self.player_loop())
        self.idle_task: Optional[asyncio.Task] = None

    async def player_loop(self):
        """Loop หลักที่คอยดึงเพลงจากคิวมาเล่นต่อเนื่อง"""
        await self.bot.wait_until_ready()

        while not self.bot.is_closed():
            self.next_event.clear()

            # ตรวจสอบการเชื่อมต่อ Voice
            self.voice_client = self.guild.voice_client
            if not self.voice_client or not self.voice_client.is_connected():
                # รอกลับมาเชื่อมต่อ
                await asyncio.sleep(2)
                continue

            # ถ้าไม่มีเพลงในคิว ให้เริ่มจับเวลา Auto Disconnect
            if not self.queue and self.loop_mode == "off":
                self.current = None
                self._start_idle_timer()
                await self.next_event.wait()
                self._cancel_idle_timer()
                continue

            self._cancel_idle_timer()

            # จัดการนำเพลงมาเล่น
            if self.loop_mode == "track" and self.current:
                # โหมดวนเพลงเดิม
                track = self.current
            elif self.loop_mode == "queue" and self.current:
                # นำเพลงที่เพิ่งเล่นจบไปต่อท้ายคิว แล้วดึงเพลงถัดไป
                self.queue.append(self.current)
                track = self.queue.pop(0)
            else:
                if not self.queue:
                    continue
                track = self.queue.pop(0)

            self.current = track

            try:
                # สร้าง Audio Source และปรับระดับเสียง
                source = await Track.create_source(track, loop=self.bot.loop)
                source.volume = self.volume
                # หยุดเสียงเก่าหากยังคงเล่นอยู่เพื่อป้องกัน Already playing audio
                if self.voice_client.is_playing() or self.voice_client.is_paused():
                    self.voice_client.stop()
                    await asyncio.sleep(0.15)

                self.start_time = time.time()

                def after_playback(err):
                    if err:
                        print(f"[FFmpeg Playback Error in {self.guild.name}]: {err}")
                    self.bot.loop.call_soon_threadsafe(self.next_event.set)

                self.voice_client.play(source, after=after_playback)

                # ส่งการ์ด Now Playing ไปยัง Text Channel
                await self.send_now_playing_card(track)



            except Exception as e:
                print(f"[Player Error in {self.guild.name}]: {e}")
                if self.text_channel:
                    try:
                        await self.text_channel.send(f"⚠️ เกิดข้อผิดพลาดในการเล่นเพลง **{track.title}**: `{e}`")
                    except Exception:
                        pass
                self.next_event.set()


            # รอจนกว่าเพลงจะเล่นจบ หรือถูกข้าม (skip)
            await self.next_event.wait()

            # ทำความสะอาดข้อความ Now Playing เก่า
            if self.now_playing_message and self.loop_mode == "off":
                try:
                    await self.now_playing_message.edit(view=None)
                except Exception:
                    pass

    async def send_now_playing_card(self, track: Track):
        """ส่งหรืออัปเดต Embed ข้อความ Now Playing พร้อมปุ่มควบคุม"""
        if not self.text_channel:
            return

        embed = discord.Embed(
            title="🎶 กำลังเล่นเพลง (Now Playing)",
            description=f"### [{track.title}]({track.webpage_url})",
            color=Colors.PRIMARY
        )

        if track.thumbnail:
            embed.set_image(url=track.thumbnail)

        embed.add_field(name="⏱️ ความยาว", value=f"`{track.duration_str}`", inline=True)
        embed.add_field(name="🔊 ระดับเสียง", value=f"`{int(self.volume * 100)}%`", inline=True)
        
        loop_th = {"off": "ปิด", "track": "เพลงเดิม 🔂", "queue": "ทั้งคิว 🔁"}
        embed.add_field(name="🔁 Loop", value=f"`{loop_th.get(self.loop_mode, 'ปิด')}`", inline=True)
        embed.add_field(name="👤 ผู้ขอเพลง", value=track.requester.mention, inline=True)
        embed.add_field(name="📋 คิวถัดไป", value=f"`{len(self.queue)} เพลง`", inline=True)
        embed.add_field(name="🎤 ศิลปิน/ช่อง", value=f"`{track.uploader}`", inline=True)

        embed.set_footer(text=f"Server: {self.guild.name} | ใช้ปุ่มด้านล่างเพื่อควบคุมการเล่น")

        view = MusicControlView(self)
        
        try:
            self.now_playing_message = await self.text_channel.send(embed=embed, view=view)
        except Exception as e:
            print(f"[Send Now Playing Error]: {e}")

    def build_now_playing_embed(self) -> discord.Embed:
        """สร้าง Embed แสดงสถานะเพลงปัจจุบันพร้อม Progress Bar"""
        if not self.current:
            embed = discord.Embed(title="⏹️ ไม่มีเพลงที่กำลังเล่นอยู่", color=Colors.WARNING)
            return embed

        elapsed_secs = int(time.time() - self.start_time) if not (self.voice_client and self.voice_client.is_paused()) else 0
        if self.current.duration > 0:
            elapsed_secs = min(elapsed_secs, self.current.duration)

        elapsed_str = f"{elapsed_secs // 60}:{elapsed_secs % 60:02d}"
        progress_bar = create_progress_bar(elapsed_secs, self.current.duration)

        embed = discord.Embed(
            title="🎵 ข้อมูลเพลงปัจจุบัน (Now Playing)",
            description=f"### [{self.current.title}]({self.current.webpage_url})\n\n"
                        f"`{elapsed_str}` {progress_bar} `{self.current.duration_str}`",
            color=Colors.PRIMARY
        )

        if self.current.thumbnail:
            embed.set_thumbnail(url=self.current.thumbnail)

        embed.add_field(name="👤 ขอโดย", value=self.current.requester.mention, inline=True)
        embed.add_field(name="🔊 เสียง", value=f"`{int(self.volume * 100)}%`", inline=True)
        
        loop_th = {"off": "ปิด", "track": "เพลงเดิม 🔂", "queue": "ทั้งคิว 🔁"}
        embed.add_field(name="🔁 Loop", value=f"`{loop_th.get(self.loop_mode, 'ปิด')}`", inline=True)

        return embed

    async def add_track(self, track: Track):
        """เพิ่มเพลงเข้าคิว"""
        self.queue.append(track)
        # ปลุก player_loop เฉพาะกรณีที่บอทไม่ได้กำลังเล่นเพลงอยู่ (Idle อยู่)
        if not (self.voice_client and (self.voice_client.is_playing() or self.voice_client.is_paused())):
            self.next_event.set()

    async def add_tracks(self, tracks: List[Track]):
        """เพิ่มเพลงหลายเพลงเข้าคิว (เช่น Playlist)"""
        self.queue.extend(tracks)
        # ปลุก player_loop เฉพาะกรณีที่บอทไม่ได้กำลังเล่นเพลงอยู่ (Idle อยู่)
        if not (self.voice_client and (self.voice_client.is_playing() or self.voice_client.is_paused())):
            self.next_event.set()


    def shuffle(self):
        """สลับเพลงในคิวแบบสุ่ม"""
        random.shuffle(self.queue)

    def set_volume(self, volume: float):
        """ปรับระดับเสียง (0.0 - 2.0)"""
        self.volume = max(0.0, min(2.0, volume))
        if self.voice_client and self.voice_client.source:
            self.voice_client.source.volume = self.volume

    async def stop(self):
        """หยุดเล่น ล้างคิว และหยุด source"""
        self.queue.clear()
        self.loop_mode = "off"
        self.current = None
        if self.voice_client:
            self.voice_client.stop()
        self.next_event.set()

    def _start_idle_timer(self):
        """เริ่มจับเวลาเพื่อออกจากห้องอัตโนมัติเมื่อไม่มีการเล่นเพลง"""
        self._cancel_idle_timer()
        self.idle_task = self.bot.loop.create_task(self._idle_disconnect())

    def _cancel_idle_timer(self):
        if self.idle_task and not self.idle_task.done():
            self.idle_task.cancel()
            self.idle_task = None

    async def _idle_disconnect(self):
        try:
            await asyncio.sleep(IDLE_TIMEOUT)
            if self.voice_client and self.voice_client.is_connected() and not self.queue and not self.current:
                if self.text_channel:
                    embed = discord.Embed(
                        description="💤 **บอทออกจากห้องเสียงเนื่องจากไม่มีการเล่นเพลงนานเกิน 3 นาที**",
                        color=Colors.DARK
                    )
                    await self.text_channel.send(embed=embed)
                await self.voice_client.disconnect()
                self.destroy()
        except asyncio.CancelledError:
            pass

    def destroy(self):
        """ยกเลิก loop และ task ทั้งหมดเมื่อบอทออกจากกิลด์"""
        if self.audio_player_task and not self.audio_player_task.done():
            self.audio_player_task.cancel()
        self._cancel_idle_timer()
