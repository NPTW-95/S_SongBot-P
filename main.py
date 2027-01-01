import asyncio
import os
import sys
import logging
import discord
from discord import app_commands
from discord.ext import commands
from config import DISCORD_TOKEN, BOT_PREFIX, get_ffmpeg_path


# ป้องกันปัญหา UnicodeEncodeError บน Windows Console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass


# ตั้งค่า Logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("DiscordMusicBot")

# ตั้งค่า Intents สำหรับ Discord Bot
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.voice_states = True

bot = commands.Bot(
    command_prefix=commands.when_mentioned_or(BOT_PREFIX),
    intents=intents,
    help_command=None  # ใช้ Custom /help แทน
)


@bot.event
async def on_ready():
    """Event เมื่อบอทออนไลน์และพร้อมทำงาน"""
    print("\n" + "=" * 55)
    print(f"🎵 Discord Music Bot is ONLINE!")
    print(f"🤖 Bot Name    : {bot.user} (ID: {bot.user.id})")
    print(f"🏠 Guilds      : {len(bot.guilds)} servers")
    print(f"⚡ Latency     : {round(bot.latency * 1000)} ms")
    print(f"🎬 FFmpeg Path : {get_ffmpeg_path()}")
    print("=" * 55 + "\n")

    # ตั้งค่า Presence แสดงสถานะบอท
    activity = discord.Activity(
        type=discord.ActivityType.listening,
        name=f"/play หรือ {BOT_PREFIX}play | /help"
    )
    await bot.change_presence(status=discord.Status.online, activity=activity)

    # ซิงค์ Slash Commands กับ Discord Gateway
    try:
        synced = await bot.tree.sync()
        logger.info(f"✅ ซิงค์ Slash Commands สำเร็จทั้งหมด {len(synced)} คำสั่ง")
    except Exception as e:
        logger.error(f"❌ เกิดข้อผิดพลาดในการซิงค์ Slash Commands: {e}")


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    """จัดการ Error ของ Slash Commands ทั่วทั้งระบบ"""
    if isinstance(error, app_commands.CommandInvokeError):
        original = getattr(error, 'original', error)
        if isinstance(original, discord.NotFound) and getattr(original, 'code', None) == 10062:
            logger.warning("⚠️ Interaction หมดอายุ (Discord Error 10062 Unknown interaction)")
            return

    logger.error(f"❌ เกิดข้อผิดพลาดใน Slash Command '{interaction.command.name if interaction.command else 'Unknown'}': {error}")
    
    try:
        if not interaction.response.is_done():
            await interaction.response.send_message("⚠️ เกิดข้อผิดพลาดในการดำเนินการคำสั่งนี้ กรุณาลองใหม่อีกครั้ง", ephemeral=True)
        else:
            await interaction.followup.send("⚠️ เกิดข้อผิดพลาดในการดำเนินการคำสั่งนี้ กรุณาลองใหม่อีกครั้ง", ephemeral=True)
    except Exception:
        pass



@bot.event
async def on_voice_state_update(member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
    """ตรวจจับเมื่อผู้ใช้ทั้งหมดออกจากห้องเสียง ให้บอทออกจากห้องเสียงตามอัตโนมัติ"""
    # ถ้าบอทไม่ได้อยู่ในห้องเสียง ไม่ต้องทำอะไร
    voice_client: discord.VoiceClient = member.guild.voice_client
    if not voice_client or not voice_client.channel:
        return

    # ตรวจสอบห้องเสียงที่บอทอยู่
    bot_channel = voice_client.channel
    # นับจำนวนสมาชิกที่ไม่ใช่บอทในห้อง
    non_bot_members = [m for m in bot_channel.members if not m.bot]

    if len(non_bot_members) == 0:
        # ไม่มีคนอยู่ในห้องเสียงแล้ว รอสัก 10 วินาทีเผื่อมีคนสลับห้อง
        await asyncio.sleep(10)
        # ตรวจสอบอีกครั้ง
        if voice_client.is_connected() and len([m for m in bot_channel.members if not m.bot]) == 0:
            music_cog = bot.get_cog("Music")
            if music_cog and member.guild.id in music_cog.players:
                player = music_cog.players[member.guild.id]
                await player.stop()
                player.destroy()
                del music_cog.players[member.guild.id]

            await voice_client.disconnect()
            logger.info(f"🚪 ออกจากห้องเสียง {bot_channel.name} ใน {member.guild.name} เนื่องจากไม่มีสมาชิกอยู่ในห้อง")


async def load_cogs():
    """โหลด Extensions / Cogs ทั้งหมด"""
    cog_files = ["cogs.music", "cogs.general"]
    for ext in cog_files:
        try:
            await bot.load_extension(ext)
            logger.info(f"📦 โหลดโมดูล {ext} สำเร็จ")
        except Exception as e:
            logger.error(f"❌ โหลดโมดูล {ext} ไม่สำเร็จ: {e}")


async def main():
    """ฟังก์ชันหลักสำหรับเริ่มต้นบอท"""
    token = DISCORD_TOKEN.strip() if DISCORD_TOKEN else ""
    if not token or token == "YOUR_DISCORD_BOT_TOKEN_HERE":
        print("\n" + "!" * 60)
        print("❌ ไม่พบ DISCORD_TOKEN หรือยังไม่ได้ตั้งค่าในไฟล์ .env")
        print("👉 กรุณาเปิดไฟล์ .env และใส่ Discord Bot Token ของคุณ:")
        print("   DISCORD_TOKEN=your_actual_token_here")
        print("👉 ดูวิธีรับ Token ได้ที่: https://discord.com/developers/applications")
        print("!" * 60 + "\n")
        return

    async with bot:
        await load_cogs()
        await bot.start(token)



if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 หยุดการทำงานของบอทแล้ว")
