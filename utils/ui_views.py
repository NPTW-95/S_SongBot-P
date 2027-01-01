import discord
from typing import List, TYPE_CHECKING
from config import Colors

if TYPE_CHECKING:
    from utils.music_player import MusicPlayer
    from utils.audio_source import Track


class MusicControlView(discord.ui.View):
    """View ปุ่มควบคุมเพลงบนข้อความ Now Playing"""
    def __init__(self, player: 'MusicPlayer'):
        super().__init__(timeout=None)
        self.player = player
        self._update_button_states()

    def _update_button_states(self):
        """อัปเดตสถานะปุ่มตามสถานะเครื่องเล่น"""
        # ปรับสี/Label ปุ่ม Loop
        loop_labels = {"off": "Loop: ปิด", "track": "Loop: เพลงเดียว", "queue": "Loop: ทั้งคิว"}
        loop_styles = {
            "off": discord.ButtonStyle.secondary,
            "track": discord.ButtonStyle.primary,
            "queue": discord.ButtonStyle.success
        }
        self.loop_btn.label = loop_labels.get(self.player.loop_mode, "Loop: ปิด")
        self.loop_btn.style = loop_styles.get(self.player.loop_mode, discord.ButtonStyle.secondary)

        # ปรับปุ่ม Play/Pause
        if self.player.voice_client and self.player.voice_client.is_paused():
            self.play_pause_btn.label = "เล่นต่อ"
            self.play_pause_btn.emoji = "▶️"
            self.play_pause_btn.style = discord.ButtonStyle.success
        else:
            self.play_pause_btn.label = "พักเพลง"
            self.play_pause_btn.emoji = "⏸️"
            self.play_pause_btn.style = discord.ButtonStyle.secondary

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # ตรวจสอบว่าผู้ใช้อยู่ในห้องเสียงเดียวกับบอทหรือไม่
        if not interaction.user.voice or (interaction.guild.voice_client and interaction.user.voice.channel != interaction.guild.voice_client.channel):
            try:
                await interaction.response.send_message("❌ คุณต้องอยู่ในห้องเสียงเดียวกับบอทเพื่อกดปุ่มควบคุม!", ephemeral=True)
            except Exception:
                pass
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item) -> None:
        """ดักจับ Error ของปุ่มกดโดยไม่ให้ระบบพัง"""
        if isinstance(error, discord.NotFound) and getattr(error, 'code', None) == 10062:
            return  # ข้าม Interaction ที่หมดอายุจาก Discord Gateway
        print(f"[UI Button Error]: {error}")

    @discord.ui.button(emoji="⏮️", label="เริ่มใหม่", style=discord.ButtonStyle.secondary, row=0)
    async def restart_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if self.player.current:
                self.player.queue.insert(0, self.player.current)
                if self.player.voice_client:
                    self.player.voice_client.stop()
                await interaction.response.send_message("⏮️ เริ่มเล่นเพลงนี้ใหม่อีกครั้ง", ephemeral=True)
            else:
                await interaction.response.send_message("❌ ไม่มีเพลงที่กำลังเล่นอยู่", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(emoji="⏸️", label="พักเพลง", style=discord.ButtonStyle.secondary, row=0)
    async def play_pause_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if not self.player.voice_client:
                return await interaction.response.send_message("❌ บอทไม่ได้อยู่ในห้องเสียง", ephemeral=True)

            if self.player.voice_client.is_paused():
                self.player.voice_client.resume()
                self._update_button_states()
                await interaction.response.edit_message(view=self)
            elif self.player.voice_client.is_playing():
                self.player.voice_client.pause()
                self._update_button_states()
                await interaction.response.edit_message(view=self)
            else:
                await interaction.response.send_message("❌ ไม่มีเพลงกำลังเล่น", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(emoji="⏭️", label="ข้าม", style=discord.ButtonStyle.primary, row=0)
    async def skip_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if self.player.voice_client and (self.player.voice_client.is_playing() or self.player.voice_client.is_paused()):
                self.player.voice_client.stop()
                await interaction.response.send_message("⏭️ ข้ามเพลงเรียบร้อยแล้ว", ephemeral=True)
            else:
                await interaction.response.send_message("❌ ไม่มีเพลงให้ข้าม", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(emoji="⏹️", label="หยุด", style=discord.ButtonStyle.danger, row=0)
    async def stop_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            await self.player.stop()
            await interaction.response.send_message("⏹️ หยุดเล่นและเคลียร์คิวเรียบร้อยแล้ว", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(emoji="🔁", label="Loop: ปิด", style=discord.ButtonStyle.secondary, row=1)
    async def loop_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            modes = ["off", "track", "queue"]
            next_idx = (modes.index(self.player.loop_mode) + 1) % len(modes)
            self.player.loop_mode = modes[next_idx]
            self._update_button_states()
            await interaction.response.edit_message(view=self)
        except Exception:
            pass

    @discord.ui.button(emoji="🔀", label="สุ่มคิว", style=discord.ButtonStyle.secondary, row=1)
    async def shuffle_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if len(self.player.queue) < 2:
                return await interaction.response.send_message("⚠️ มีเพลงในคิวน้อยเกินไป ไม่สามารถสุ่มได้", ephemeral=True)
            
            self.player.shuffle()
            await interaction.response.send_message(f"🔀 สลับลำดับเพลงในคิว {len(self.player.queue)} เพลงแล้ว", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(emoji="🔉", label="ลดเสียง", style=discord.ButtonStyle.secondary, row=1)
    async def vol_down_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            new_vol = max(0.0, self.player.volume - 0.1)
            self.player.set_volume(new_vol)
            await interaction.response.send_message(f"🔉 ปรับระดับเสียงเป็น **{int(new_vol * 100)}%**", ephemeral=True)
        except Exception:
            pass

    @discord.ui.button(emoji="🔊", label="เพิ่มเสียง", style=discord.ButtonStyle.secondary, row=1)
    async def vol_up_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            new_vol = min(2.0, self.player.volume + 0.1)
            self.player.set_volume(new_vol)
            await interaction.response.send_message(f"🔊 ปรับระดับเสียงเป็น **{int(new_vol * 100)}%**", ephemeral=True)
        except Exception:
            pass


class QueuePaginationView(discord.ui.View):
    """View สำหรับดูรายการคิวเพลงพร้อมปุ่มเปลี่ยนหน้า"""
    def __init__(self, player: 'MusicPlayer', author: discord.Member, items_per_page: int = 10):
        super().__init__(timeout=60)
        self.player = player
        self.author = author
        self.items_per_page = items_per_page
        self.current_page = 0
        self.total_pages = max(1, (len(player.queue) + items_per_page - 1) // items_per_page)
        self._update_buttons()

    def _update_buttons(self):
        self.prev_btn.disabled = self.current_page == 0
        self.next_btn.disabled = self.current_page >= self.total_pages - 1

    def build_embed(self) -> discord.Embed:
        embed = discord.Embed(
            title=f"📜 คิวเพลงของ Server: {self.player.guild.name}",
            color=Colors.PRIMARY
        )

        if self.player.current:
            embed.add_field(
                name="🎵 กำลังเล่นขณะนี้",
                value=f"[{self.player.current.title}]({self.player.current.webpage_url})\n"
                      f"⏱️ `{self.player.current.duration_str}` | ขอโดย: {self.player.current.requester.mention}",
                inline=False
            )

        if not self.player.queue:
            embed.description = "*(ไม่มีเพลงรออยู่ในคิว)*"
        else:
            start_idx = self.current_page * self.items_per_page
            end_idx = start_idx + self.items_per_page
            queue_slice = self.player.queue[start_idx:end_idx]

            desc_lines = []
            for i, track in enumerate(queue_slice, start=start_idx + 1):
                desc_lines.append(f"`{i}.` [{track.title}]({track.webpage_url}) (`{track.duration_str}`) - {track.requester.mention}")
            
            embed.description = "\n".join(desc_lines)

        loop_th = {"off": "ปิด", "track": "ซ้ำเพลงเดียว 🔂", "queue": "ซ้ำทั้งคิว 🔁"}
        embed.set_footer(
            text=f"หน้า {self.current_page + 1}/{self.total_pages} | ทั้งหมด {len(self.player.queue)} เพลงในคิว | Loop: {loop_th.get(self.player.loop_mode, 'ปิด')}"
        )
        return embed

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author.id:
            try:
                await interaction.response.send_message("❌ เฉพาะผู้ที่เรียกคำสั่งนี้เท่านั้นที่สามารถเลื่อนหน้าได้", ephemeral=True)
            except Exception:
                pass
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item) -> None:
        if isinstance(error, discord.NotFound) and getattr(error, 'code', None) == 10062:
            return
        print(f"[Queue View Error]: {error}")

    @discord.ui.button(emoji="⬅️", label="ก่อนหน้า", style=discord.ButtonStyle.secondary)
    async def prev_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if self.current_page > 0:
                self.current_page -= 1
                self.total_pages = max(1, (len(self.player.queue) + self.items_per_page - 1) // self.items_per_page)
                self._update_buttons()
                await interaction.response.edit_message(embed=self.build_embed(), view=self)
        except Exception:
            pass

    @discord.ui.button(emoji="➡️", label="ถัดไป", style=discord.ButtonStyle.secondary)
    async def next_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            if self.current_page < self.total_pages - 1:
                self.current_page += 1
                self.total_pages = max(1, (len(self.player.queue) + self.items_per_page - 1) // self.items_per_page)
                self._update_buttons()
                await interaction.response.edit_message(embed=self.build_embed(), view=self)
        except Exception:
            pass

    @discord.ui.button(emoji="🔄", label="รีเฟรช", style=discord.ButtonStyle.primary)
    async def refresh_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            self.total_pages = max(1, (len(self.player.queue) + self.items_per_page - 1) // self.items_per_page)
            self.current_page = min(self.current_page, max(0, self.total_pages - 1))
            self._update_buttons()
            await interaction.response.edit_message(embed=self.build_embed(), view=self)
        except Exception:
            pass


class SearchSelect(discord.ui.Select):
    """Dropdown เมนูสำหรับเลือกผลลัพธ์การค้นหาเพลง"""
    def __init__(self, tracks: List['Track'], player: 'MusicPlayer', original_interaction: discord.Interaction):
        self.tracks = tracks
        self.player = player
        self.original_interaction = original_interaction

        options = []
        for i, track in enumerate(tracks):
            label = track.title[:95]
            desc = f"⏱️ {track.duration_str} | 👤 {track.uploader[:40]}"
            options.append(discord.SelectOption(
                label=f"{i + 1}. {label}",
                value=str(i),
                description=desc,
                emoji="🎵"
            ))

        super().__init__(placeholder="🔍 เลือกเพลงที่ต้องการเล่นจากรายการด้านล่าง...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        try:
            idx = int(self.values[0])
            selected_track = self.tracks[idx]
            
            await self.player.add_track(selected_track)
            
            embed = discord.Embed(
                title="✅ เลือกเพลงเรียบร้อยแล้ว!",
                description=f"🎶 **[{selected_track.title}]({selected_track.webpage_url})**\n⏱️ ความยาว: `{selected_track.duration_str}`",
                color=Colors.SUCCESS
            )
            if selected_track.thumbnail:
                embed.set_thumbnail(url=selected_track.thumbnail)

            self.disabled = True
            await interaction.response.edit_message(embed=embed, view=None)
        except Exception:
            pass


class SearchSelectView(discord.ui.View):
    """View บรรจุ Dropdown ค้นหาเพลง"""
    def __init__(self, tracks: List['Track'], player: 'MusicPlayer', original_interaction: discord.Interaction):
        super().__init__(timeout=60)
        self.author = original_interaction.user
        self.add_item(SearchSelect(tracks, player, original_interaction))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.author.id:
            try:
                await interaction.response.send_message("❌ เฉพาะผู้ที่ค้นหาเท่านั้นที่เลือกเพลงได้", ephemeral=True)
            except Exception:
                pass
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception, item: discord.ui.Item) -> None:
        if isinstance(error, discord.NotFound) and getattr(error, 'code', None) == 10062:
            return
        print(f"[Search View Error]: {error}")
