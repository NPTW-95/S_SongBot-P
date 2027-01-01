import discord
from discord import app_commands
from discord.ext import commands
from typing import Dict, Optional, Literal
from config import Colors, MAX_QUEUE_SIZE
from utils.audio_source import Track
from utils.music_player import MusicPlayer
from utils.ui_views import QueuePaginationView, SearchSelectView


async def safe_reply(interaction: discord.Interaction, embed: discord.Embed = None, content: str = None, view: discord.ui.View = None, ephemeral: bool = False):
    """ส่งข้อความกลับอย่างปลอดภัย ไม่ว่าจะ defer แล้วหรือยัง หรือ interaction หมดอายุ"""
    try:
        if interaction.response.is_done():
            if view:
                return await interaction.followup.send(content=content, embed=embed, view=view, ephemeral=ephemeral)
            return await interaction.followup.send(content=content, embed=embed, ephemeral=ephemeral)
        else:
            if view:
                return await interaction.response.send_message(content=content, embed=embed, view=view, ephemeral=ephemeral)
            return await interaction.response.send_message(content=content, embed=embed, ephemeral=ephemeral)
    except discord.NotFound:
        # หาก Interaction หมดอายุ (Unknown interaction 10062) ให้ส่งตรงเข้า Channel แทน
        if interaction.channel:
            try:
                if view:
                    return await interaction.channel.send(content=content, embed=embed, view=view)
                return await interaction.channel.send(content=content, embed=embed)
            except Exception:
                pass
    except Exception as e:
        print(f"[Safe Reply Error]: {e}")


class Music(commands.Cog):
    """ระบบเล่นเพลง Discord Music Bot (Slash & Prefix Commands)"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.players: Dict[int, MusicPlayer] = {}

    def get_player(self, guild: discord.Guild) -> MusicPlayer:
        """ดึงหรือสร้าง MusicPlayer สำหรับ Server นั้นๆ"""
        if guild.id not in self.players:
            self.players[guild.id] = MusicPlayer(self.bot, guild)
        return self.players[guild.id]

    async def _ensure_voice(self, ctx_or_interaction) -> Optional[discord.VoiceClient]:
        """ตรวจสอบและเชื่อมต่อห้องเสียง"""
        if isinstance(ctx_or_interaction, discord.Interaction):
            user = ctx_or_interaction.user
            guild = ctx_or_interaction.guild
        else:
            user = ctx_or_interaction.author
            guild = ctx_or_interaction.guild

        if not user.voice or not user.voice.channel:
            return None

        voice_channel = user.voice.channel
        voice_client = guild.voice_client

        try:
            if voice_client is None:
                voice_client = await voice_channel.connect(timeout=20.0, reconnect=True)
            elif voice_client.channel != voice_channel:
                await voice_client.move_to(voice_channel)
        except Exception as e:
            print(f"[_ensure_voice error]: {e}")
            if voice_client and not voice_client.is_connected():
                try:
                    await voice_client.disconnect(force=True)
                except Exception:
                    pass
                voice_client = await voice_channel.connect(timeout=20.0, reconnect=True)

        return voice_client

    # -------------------------------------------------------------
    # 🎵 PLAY / SEARCH COMMANDS
    # -------------------------------------------------------------

    @app_commands.command(name="play", description="เล่นเพลงจาก YouTube / Spotify / SoundCloud หรือค้นหาตามชื่อเพลง")
    @app_commands.describe(query="ชื่อเพลง, ลิงก์ YouTube, ลิงก์ Spotify หรือ Playlist URL")
    async def slash_play(self, interaction: discord.Interaction, query: str):
        """Slash Command: /play <query>"""
        # Defer ทันทีภายใน 3 วินาทีเพื่อป้องกัน Discord 404 Unknown Interaction
        try:
            await interaction.response.defer()
        except Exception:
            pass

        if not interaction.user.voice or not interaction.user.voice.channel:
            embed = discord.Embed(
                description="❌ **กรุณาเข้าห้องเสียง (Voice Channel) ก่อนใช้คำสั่งนี้!**",
                color=Colors.ERROR
            )
            return await safe_reply(interaction, embed=embed, ephemeral=True)

        # เชื่อมต่อห้องเสียง
        voice_client = await self._ensure_voice(interaction)
        if not voice_client:
            embed = discord.Embed(
                description="❌ **ไม่สามารถเชื่อมต่อห้องเสียงได้ กรุณาลองใหม่อีกครั้ง**",
                color=Colors.ERROR
            )
            return await safe_reply(interaction, embed=embed, ephemeral=True)

        player = self.get_player(interaction.guild)
        player.voice_client = voice_client
        player.text_channel = interaction.channel

        try:
            tracks, playlist_title = await Track.from_query(query, requester=interaction.user, loop=self.bot.loop)
        except Exception as e:
            embed = discord.Embed(
                title="❌ ไม่สามารถดึงข้อมูลเพลงได้",
                description=f"เกิดข้อผิดพลาด: `{e}`",
                color=Colors.ERROR
            )
            return await safe_reply(interaction, embed=embed)

        if not tracks:
            embed = discord.Embed(
                description=f"🔍 ไม่พบเพลงที่ตรงกับคำค้นหา: **{query}**",
                color=Colors.WARNING
            )
            return await safe_reply(interaction, embed=embed)

        if playlist_title:
            # กรณีเพิ่มทั้ง Playlist
            await player.add_tracks(tracks)
            embed = discord.Embed(
                title="📑 เพิ่ม Playlist เข้าคิวเรียบร้อยแล้ว!",
                description=f"**{playlist_title}**\n➕ เพิ่มทั้งหมด `{len(tracks)}` เพลงเข้าสู่คิว",
                color=Colors.SUCCESS
            )
            if tracks[0].thumbnail:
                embed.set_thumbnail(url=tracks[0].thumbnail)
            await safe_reply(interaction, embed=embed)
        else:
            track = tracks[0]
            if len(player.queue) >= MAX_QUEUE_SIZE:
                embed = discord.Embed(
                    description=f"⚠️ คิวเพลงเต็มแล้ว (สูงสุด {MAX_QUEUE_SIZE} เพลง)",
                    color=Colors.WARNING
                )
                return await safe_reply(interaction, embed=embed)

            await player.add_track(track)
            
            # ถ้ามีเพลงกำลังเล่นอยู่ ให้แจ้งว่าเพิ่มเข้าคิว
            if player.voice_client and (player.voice_client.is_playing() or player.voice_client.is_paused()) and player.current != track:
                embed = discord.Embed(
                    title="➕ เพิ่มเพลงเข้าคิวเรียบร้อยแล้ว!",
                    description=f"🎶 **[{track.title}]({track.webpage_url})**\n"
                                f"⏱️ ความยาว: `{track.duration_str}` | ลำดับที่ในคิว: `#{len(player.queue)}`",
                    color=Colors.SUCCESS
                )
                if track.thumbnail:
                    embed.set_thumbnail(url=track.thumbnail)
                embed.set_footer(text=f"ขอโดย {interaction.user.display_name}")
                await safe_reply(interaction, embed=embed)
            else:
                embed = discord.Embed(
                    description=f"🔎 ค้นพบเพลง: **[{track.title}]({track.webpage_url})** กำลังเริ่มเล่น...",
                    color=Colors.PRIMARY
                )
                await safe_reply(interaction, embed=embed)

    @commands.command(name="play", aliases=["p"])
    async def prefix_play(self, ctx: commands.Context, *, query: str):
        """Prefix Command: !play <query>"""
        if not ctx.author.voice or not ctx.author.voice.channel:
            return await ctx.send("❌ กรุณาเข้าห้องเสียงก่อนใช้คำสั่งนี้!")

        async with ctx.typing():
            voice_client = await self._ensure_voice(ctx)
            if not voice_client:
                return await ctx.send("❌ ไม่สามารถเชื่อมต่อห้องเสียงได้")

            player = self.get_player(ctx.guild)
            player.voice_client = voice_client
            player.text_channel = ctx.channel

            try:
                tracks, playlist_title = await Track.from_query(query, requester=ctx.author, loop=self.bot.loop)
            except Exception as e:
                return await ctx.send(f"❌ เกิดข้อผิดพลาดในการค้นหาเพลง: `{e}`")

            if not tracks:
                return await ctx.send(f"🔍 ไม่พบเพลงที่ตรงกับคำค้นหา: `{query}`")

            if playlist_title:
                await player.add_tracks(tracks)
                embed = discord.Embed(
                    title="📑 เพิ่ม Playlist เข้าคิว!",
                    description=f"**{playlist_title}** ({len(tracks)} เพลง)",
                    color=Colors.SUCCESS
                )
                await ctx.send(embed=embed)
            else:
                track = tracks[0]
                await player.add_track(track)
                if player.voice_client and (player.voice_client.is_playing() or player.voice_client.is_paused()) and player.current != track:
                    embed = discord.Embed(
                        description=f"➕ เพิ่มเข้าคิว: **[{track.title}]({track.webpage_url})** (`{track.duration_str}`)",
                        color=Colors.SUCCESS
                    )
                    await ctx.send(embed=embed)

    @app_commands.command(name="search", description="ค้นหาเพลงและเลือกจากรายการผลลัพธ์ 5 เพลง")
    @app_commands.describe(query="ชื่อเพลงหรือคำค้นหา")
    async def slash_search(self, interaction: discord.Interaction, query: str):
        """Slash Command: /search <query>"""
        try:
            await interaction.response.defer()
        except Exception:
            pass

        if not interaction.user.voice or not interaction.user.voice.channel:
            return await safe_reply(interaction, content="❌ กรุณาเข้าห้องเสียงก่อนใช้คำสั่งนี้!", ephemeral=True)

        voice_client = await self._ensure_voice(interaction)
        if not voice_client:
            return await safe_reply(interaction, content="❌ ไม่สามารถเชื่อมต่อห้องเสียงได้", ephemeral=True)

        player = self.get_player(interaction.guild)
        player.voice_client = voice_client
        player.text_channel = interaction.channel

        tracks = await Track.search_tracks(query, requester=interaction.user, limit=5, loop=self.bot.loop)
        if not tracks:
            return await safe_reply(interaction, content=f"🔍 ไม่พบผลลัพธ์สำหรับ: **{query}**")

        embed = discord.Embed(
            title=f"🔎 ผลการค้นหาสำหรับ: {query}",
            description="กรุณาเลือกเพลงที่ต้องการเล่นจากเมนูด้านล่างนี้:",
            color=Colors.PRIMARY
        )

        for i, track in enumerate(tracks, 1):
            embed.add_field(
                name=f"`{i}.` {track.title[:50]}",
                value=f"⏱️ `{track.duration_str}` | 👤 `{track.uploader[:30]}`",
                inline=False
            )

        view = SearchSelectView(tracks, player, interaction)
        await safe_reply(interaction, embed=embed, view=view)

    # -------------------------------------------------------------
    # ⏯ PLAYBACK CONTROLS
    # -------------------------------------------------------------

    @app_commands.command(name="pause", description="พักการเล่นเพลงชั่วคราว")
    async def slash_pause(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        if not player.voice_client or not player.voice_client.is_playing():
            return await safe_reply(interaction, content="⚠️ ไม่มีเพลงที่กำลังเล่นอยู่", ephemeral=True)

        player.voice_client.pause()
        await safe_reply(interaction, content="⏸️ พักเพลงชั่วคราวแล้ว")

    @app_commands.command(name="resume", description="เล่นเพลงต่อหลังจากถูกพักไว้")
    async def slash_resume(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        if not player.voice_client or not player.voice_client.is_paused():
            return await safe_reply(interaction, content="⚠️ เพลงไม่ได้ถูกพักไว้", ephemeral=True)

        player.voice_client.resume()
        await safe_reply(interaction, content="▶️ เล่นเพลงต่อแล้ว")

    @app_commands.command(name="skip", description="ข้ามเพลงที่กำลังเล่นอยู่")
    async def slash_skip(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        if not player.voice_client or not (player.voice_client.is_playing() or player.voice_client.is_paused()):
            return await safe_reply(interaction, content="⚠️ ไม่มีเพลงให้ข้าม", ephemeral=True)

        current_title = player.current.title if player.current else "เพลงปัจจุบัน"
        player.voice_client.stop()
        await safe_reply(interaction, content=f"⏭️ ข้ามเพลง **{current_title}** เรียบร้อยแล้ว")

    @app_commands.command(name="stop", description="หยุดเล่นและล้างคิวเพลงทั้งหมด")
    async def slash_stop(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        await player.stop()
        await safe_reply(interaction, content="⏹️ หยุดเล่นและล้างคิวเพลงเรียบร้อยแล้ว")

    # -------------------------------------------------------------
    # 📜 QUEUE & NOW PLAYING
    # -------------------------------------------------------------

    @app_commands.command(name="queue", description="ดูรายการเพลงที่อยู่ในคิว")
    async def slash_queue(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        view = QueuePaginationView(player, interaction.user)
        embed = view.build_embed()
        await safe_reply(interaction, embed=embed, view=view)

    @app_commands.command(name="nowplaying", description="ดูข้อมูลเพลงที่กำลังเล่นและแถบเวลา (Progress Bar)")
    async def slash_nowplaying(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        embed = player.build_now_playing_embed()
        await safe_reply(interaction, embed=embed)

    # -------------------------------------------------------------
    # ⚙️ ADVANCED CONTROLS (LOOP, SHUFFLE, VOLUME, REMOVE, CLEAR)
    # -------------------------------------------------------------

    @app_commands.command(name="loop", description="ตั้งค่าโหมดเล่นซ้ำ (ปิด / ซ้ำเพลงเดียว / ซ้ำทั้งคิว)")
    @app_commands.describe(mode="เลือกโหมด Loop")
    async def slash_loop(self, interaction: discord.Interaction, mode: Literal["off", "track", "queue"]):
        player = self.get_player(interaction.guild)
        player.loop_mode = mode
        modes_th = {
            "off": "ปิดการเล่นซ้ำ ❌",
            "track": "เล่นซ้ำเพลงปัจจุบัน 🔂",
            "queue": "เล่นซ้ำทั้งคิว 🔁"
        }
        await safe_reply(interaction, content=f"🔁 ตั้งค่าโหมด Loop เป็น: **{modes_th[mode]}**")

    @app_commands.command(name="shuffle", description="สลับลำดับเพลงในคิวแบบสุ่ม")
    async def slash_shuffle(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        if len(player.queue) < 2:
            return await safe_reply(interaction, content="⚠️ มีเพลงในคิวน้อยเกินไปสำหรับการสุ่ม", ephemeral=True)

        player.shuffle()
        await safe_reply(interaction, content=f"🔀 สลับลำดับเพลงในคิว `{len(player.queue)}` เพลงเรียบร้อยแล้ว!")

    @app_commands.command(name="volume", description="ปรับระดับความดังของเสียงเพลง (1 - 200%)")
    @app_commands.describe(level="ระดับเสียงเป็นเปอร์เซ็นต์ (1 ถึง 200)")
    async def slash_volume(self, interaction: discord.Interaction, level: app_commands.Range[int, 1, 200]):
        player = self.get_player(interaction.guild)
        vol_float = level / 100.0
        player.set_volume(vol_float)
        await safe_reply(interaction, content=f"🔊 ปรับระดับเสียงเป็น: **{level}%**")

    @app_commands.command(name="remove", description="ลบเพลงออกจากคิวตามลำดับที่")
    @app_commands.describe(index="ลำดับที่ของเพลงในคิว (ดูจากคำสั่ง /queue)")
    async def slash_remove(self, interaction: discord.Interaction, index: int):
        player = self.get_player(interaction.guild)
        if index < 1 or index > len(player.queue):
            return await safe_reply(interaction, content=f"❌ ไม่พบลำดับที่ `{index}` ในคิว (มีทั้งหมด {len(player.queue)} เพลง)", ephemeral=True)

        removed_track = player.queue.pop(index - 1)
        await safe_reply(interaction, content=f"🗑️ ลบเพลง **{removed_track.title}** ออกจากคิวแล้ว")

    @app_commands.command(name="clear", description="ล้างเพลงทั้งหมดออกจากคิว")
    async def slash_clear(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        count = len(player.queue)
        player.queue.clear()
        await safe_reply(interaction, content=f"🧹 ล้างคิวเพลงทั้งหมด `{count}` เพลงเรียบร้อยแล้ว")

    @app_commands.command(name="disconnect", description="ให้บอทออกจากห้องเสียง")
    async def slash_disconnect(self, interaction: discord.Interaction):
        player = self.get_player(interaction.guild)
        await player.stop()
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.disconnect()
            player.destroy()
            if interaction.guild.id in self.players:
                del self.players[interaction.guild.id]
            await safe_reply(interaction, content="👋 บอทออกจากห้องเสียงเรียบร้อยแล้ว")
        else:
            await safe_reply(interaction, content="⚠️ บอทไม่ได้อยู่ในห้องเสียง", ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Music(bot))
