import discord
from discord import app_commands
from discord.ext import commands
import time
import platform
from config import Colors, BOT_PREFIX


async def safe_send(interaction: discord.Interaction, embed: discord.Embed = None, content: str = None, ephemeral: bool = False):
    """ส่งข้อความกลับอย่างปลอดภัย"""
    try:
        if interaction.response.is_done():
            await interaction.followup.send(content=content, embed=embed, ephemeral=ephemeral)
        else:
            await interaction.response.send_message(content=content, embed=embed, ephemeral=ephemeral)
    except discord.NotFound:
        if interaction.channel:
            try:
                await interaction.channel.send(content=content, embed=embed)
            except Exception:
                pass
    except Exception:
        pass


class General(commands.Cog):
    """คำสั่งทั่วไป ข้อมูลช่วยเหลือ และสถานะบอท"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.start_time = time.time()

    @app_commands.command(name="help", description="แสดงรายการคำสั่งทั้งหมดและวิธีใช้งานบอทเพลง")
    async def slash_help(self, interaction: discord.Interaction):
        """คำสั่ง /help"""
        embed = discord.Embed(
            title="📖 เมนูช่วยเหลือ - Discord Music Bot",
            description="บอทเพลงคุณภาพสูง รองรับทั้ง Slash Commands (`/`) และ Prefix Commands (`!`)\nมีปุ่ม Interactive บน Embed ให้กดควบคุมได้ทันที!",
            color=Colors.PRIMARY
        )

        embed.add_field(
            name="🎵 คำสั่งเล่นเพลง",
            value=(
                "• `/play <ชื่อเพลง/URL>` : ค้นหาและเล่นเพลง หรือเพิ่มเข้าคิว\n"
                "• `/search <คำค้น>` : ค้นหาเพลงแล้วเลือกจากลิสต์ 5 เพลง\n"
                "• `/pause` : พักเพลงชั่วคราว\n"
                "• `/resume` : เล่นเพลงต่อ\n"
                "• `/skip` : ข้ามเพลงปัจจุบัน\n"
                "• `/stop` : หยุดเล่นและล้างคิวเพลงทั้งหมด"
            ),
            inline=False
        )

        embed.add_field(
            name="📜 จัดการคิวและเพลง",
            value=(
                "• `/queue` : ดูรายการเพลงในคิว (มีปุ่มเปลี่ยนหน้า)\n"
                "• `/nowplaying` : ดูเพลงปัจจุบันพร้อม Progress Bar\n"
                "• `/loop <off/track/queue>` : โหมดเล่นซ้ำ (ปิด/เพลงเดิม/ทั้งคิว)\n"
                "• `/shuffle` : สุ่มสลับลำดับเพลงในคิว\n"
                "• `/volume <1-200>` : ปรับความดังเสียง\n"
                "• `/remove <ลำดับ>` : ลบเพลงออกจากคิว\n"
                "• `/clear` : ล้างคิวเพลงทั้งหมด\n"
                "• `/disconnect` : ให้บอทออกจากห้องเสียง"
            ),
            inline=False
        )

        embed.add_field(
            name="💡 ปุ่มควบคุมบนการ์ด Now Playing",
            value="⏮️ เริ่มใหม่ | ⏸️/▶️ พัก/เล่น | ⏭️ ข้าม | ⏹️ หยุด | 🔁 Loop | 🔀 สุ่ม | 🔉/🔊 ปรับเสียง",
            inline=False
        )

        embed.set_footer(text=f"Prefix: {BOT_PREFIX} | พัฒนาด้วย discord.py & yt-dlp")
        await safe_send(interaction, embed=embed)

    @app_commands.command(name="ping", description="ตรวจสอบค่าความหน่วง (Ping) ของบอท")
    async def slash_ping(self, interaction: discord.Interaction):
        """คำสั่ง /ping"""
        start = time.perf_counter()
        try:
            await interaction.response.defer(ephemeral=True)
        except Exception:
            pass
        end = time.perf_counter()

        api_latency = round(self.bot.latency * 1000)
        bot_latency = round((end - start) * 1000)

        embed = discord.Embed(
            title="🏓 Pong!",
            color=Colors.SUCCESS
        )
        embed.add_field(name="🌐 Discord Gateway", value=f"`{api_latency} ms`", inline=True)
        embed.add_field(name="⚡ Bot Latency", value=f"`{bot_latency} ms`", inline=True)

        await safe_send(interaction, embed=embed, ephemeral=True)

    @app_commands.command(name="info", description="แสดงข้อมูลสถิติและสถานะของบอท")
    async def slash_info(self, interaction: discord.Interaction):
        """คำสั่ง /info"""
        uptime_seconds = int(time.time() - self.start_time)
        hours = uptime_seconds // 3600
        minutes = (uptime_seconds % 3600) // 60
        seconds = uptime_seconds % 60
        uptime_str = f"{hours} ชม. {minutes} นาที {seconds} วิ"

        total_guilds = len(self.bot.guilds)
        total_users = sum(g.member_count for g in self.bot.guilds if g.member_count)

        embed = discord.Embed(
            title=f"🤖 ข้อมูลระบบบอท {self.bot.user.name}",
            color=Colors.PRIMARY
        )
        if self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)

        embed.add_field(name="🏠 เซิร์ฟเวอร์ทั้งหมด", value=f"`{total_guilds}` เซิร์ฟเวอร์", inline=True)
        embed.add_field(name="👥 จำนวนผู้ใช้งาน", value=f"`{total_users}` คน", inline=True)
        embed.add_field(name="⏳ Uptime", value=f"`{uptime_str}`", inline=True)
        embed.add_field(name="🐍 Python", value=f"`{platform.python_version()}`", inline=True)
        embed.add_field(name="📦 discord.py", value=f"`{discord.__version__}`", inline=True)
        embed.add_field(name="💻 ระบบปฏิบัติการ", value=f"`{platform.system()} {platform.release()}`", inline=True)

        await safe_send(interaction, embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(General(bot))
