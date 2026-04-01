import discord
from discord import app_commands
from discord.ext import commands
import yt_dlp
import asyncio
import os
import tempfile
import shutil

TOKEN = "MTQ4Nzg2MTc5NTUxODQxNDg0OA.G1VlHR.dg1kUCu8G2a31VQ8hfSX9RS0yAhHNvTOSadAWk"
TEMP_DIR = os.path.join(os.getcwd(), "temp_audio")
os.makedirs(TEMP_DIR, exist_ok=True)

intents = discord.Intents.default()
intents.guilds = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)

# --- YÜKSEK KALİTE SES FONKSİYONU ---
def download_audio(url):
    """Şarkıyı geçici olarak indirir ve yolunu döner"""
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(TEMP_DIR, '%(id)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'playlistend': 1,
        'socket_timeout': 30,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '384',
        }],
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get('title', 'Bilinmeyen Parça')
        video_id = info.get('id')
        file_path = os.path.join(TEMP_DIR, f"{video_id}.mp3")
        return file_path, title

# --- BOT HAZIR ---
@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        print(f"✅ {len(synced)} komut yüklendi. Bot hazır: {bot.user}")
        await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.listening, name="🎵 Ultra Kalite"))
    except Exception as e:
        print(f"❌ Sync hatası: {e}")

# --- /cal KOMUTU ---
@bot.tree.command(name="cal", description="YouTube linkini ULTRA kalitede çalar")
@app_commands.describe(link="Çalınacak YouTube video linki")
async def cal(interaction: discord.Interaction, link: str):
    if "youtube.com" not in link and "youtu.be" not in link:
        await interaction.response.send_message("❌ Lütfen geçerli bir **YouTube video linki** girin!", ephemeral=True)
        return

    if not interaction.user.voice:
        await interaction.response.send_message("❌ Önce bir ses kanalına gir!", ephemeral=True)
        return

    channel = interaction.user.voice.channel
    voice = discord.utils.get(bot.voice_clients, guild=interaction.guild)

    await interaction.response.send_message("🔄 Şarkı indiriliyor ve optimize ediliyor... Bu işlem 30-60 saniye sürebilir.")

    try:
        # Bağlantı
        if voice and voice.is_connected():
            await voice.move_to(channel)
        else:
            voice = await channel.connect()

        # Şarkıyı indir
        file_path, title = await asyncio.to_thread(download_audio, link)
        
        # Önceki çalanı durdur
        if voice.is_playing():
            voice.stop()
        
        # Yüksek kalite ses kaynağı (Buffer + Opus)
        source = discord.FFmpegPCMAudio(
            file_path,
            before_options='-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 10 -nostats -loglevel quiet',
            options='-vn -c:a libopus -b:a 384k -ar 48000 -ac 2 -application audio -frame_duration 20'
        )
        # PCM Transformer ile ses seviyesini optimize et
        transformed_source = discord.PCMVolumeTransformer(source, volume=1.0)
        
        # Çalmaya başla
        voice.play(transformed_source, after=lambda e: cleanup_audio(file_path))
        
        # Şık embed mesajı
        embed = discord.Embed(
            title="🎵 Şimdi Çalıyor • ULTRA KALİTE", 
            description=f"**{title}**\n\n🔗 [YouTube]({link})\n\n🎚️ Kalite: `384kbps Opus`\n🔊 Ses: `%100`", 
            color=0x1DB954
        )
        embed.set_footer(text="🎧 Kimusic Pro v5.0 • Kesintisiz Müzik")
        await interaction.followup.send(embed=embed)

    except Exception as e:
        error_msg = str(e)
        await interaction.followup.send(f"⚠️ Hata oluştu:\n```\n{error_msg[:1800]}```", ephemeral=True)
        if voice:
            await voice.disconnect()

# --- /ayril KOMUTU ---
@bot.tree.command(name="ayril", description="Ses kanalından ayrılır")
async def ayril(interaction: discord.Interaction):
    voice = discord.utils.get(bot.voice_clients, guild=interaction.guild)
    if voice:
        await voice.disconnect()
        # Temp dosyalarını temizle
        cleanup_temp()
        await interaction.response.send_message("👋 Görüşürüz! Geçici dosyalar temizlendi.", ephemeral=True)
    else:
        await interaction.response.send_message("❌ Zaten bağlı değilim.", ephemeral=True)

# --- TEMİZLİK FONKSİYONLARI ---
def cleanup_audio(file_path):
    """Çalma bitince dosyayı sil"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"🗑️ Silindi: {file_path}")
    except:
        pass

def cleanup_temp():
    """Tüm temp dosyalarını temizle"""
    try:
        for file in os.listdir(TEMP_DIR):
            os.remove(os.path.join(TEMP_DIR, file))
        print("🧹 Temp klasörü temizlendi")
    except:
        pass

# --- BOTU ÇALIŞTIR ---
bot.run(TOKEN)