import os
import io
import asyncio
import logging
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands
from openai import AsyncOpenAI
import edge_tts

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("balin-ai")

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
VOICE = os.getenv("TTS_VOICE", "hu-HU-TamasNeural")

if not DISCORD_TOKEN:
    raise RuntimeError("Missing DISCORD_TOKEN environment variable")
if not OPENAI_API_KEY:
    raise RuntimeError("Missing OPENAI_API_KEY environment variable")

client = AsyncOpenAI(api_key=OPENAI_API_KEY)
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

SYSTEM_PROMPT = (
    "Te BΛLIN AI vagy, magyar nyelvű, tárgyilagos, segítőkész Discord-asszisztens. "
    "Válaszolj alapértelmezetten magyarul, lényegre törően. "
    "Ne állítsd, hogy valódi ember vagy. Képek és szövegek elemzésénél különítsd el "
    "a megfigyelhető tényeket a bizonytalan következtetésektől."
)

async def ask_ai(prompt: str, image_url: str | None = None) -> str:
    content = [{"type": "text", "text": prompt[:12000]}]
    if image_url:
        content.append({"type": "image_url", "image_url": {"url": image_url}})
    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        max_tokens=900,
    )
    return response.choices[0].message.content or "Nem érkezett szöveges válasz."

async def reply_chunks(interaction: discord.Interaction, text: str):
    chunks = [text[i:i+1900] for i in range(0, len(text), 1900)] or ["Üres válasz."]
    await interaction.followup.send(chunks[0])
    for chunk in chunks[1:]:
        await interaction.followup.send(chunk)

@bot.event
async def on_ready():
    try:
        synced = await bot.tree.sync()
        log.info("Logged in as %s; synced %d slash commands", bot.user, len(synced))
    except Exception:
        log.exception("Slash command sync failed")
    log.info("BΛLIN AI online")

@bot.tree.command(name="help", description="BΛLIN AI parancsainak listája")
async def help_command(interaction: discord.Interaction):
    await interaction.response.send_message(
        "**BΛLIN AI parancsok**\n"
        "`/kerdes` – kérdezz az AI-tól\n"
        "`/elemezes` – szöveg vagy dalszöveg elemzése\n"
        "`/kep` – kép elemzése\n"
        "`/hang` – magyar hangfájl készítése szövegből\n"
        "`/ping` – bot állapotának ellenőrzése\n"
        "Képeket és hangfájlokat üzenetben is küldhetsz, a bot megemlítésével.",
        ephemeral=True,
    )

@bot.tree.command(name="ping", description="BΛLIN AI kapcsolat ellenőrzése")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("BΛLIN AI online.", ephemeral=True)

@bot.tree.command(name="kerdes", description="Kérdés feltevése a BΛLIN AI-nak")
@app_commands.describe(kerdes="A kérdésed")
async def kerdes(interaction: discord.Interaction, kerdes: str):
    await interaction.response.defer(thinking=True)
    try:
        answer = await ask_ai(kerdes)
        await reply_chunks(interaction, answer)
    except Exception:
        log.exception("Question failed")
        await interaction.followup.send("Hiba történt az AI-kérés közben. Ellenőrizd a szolgáltatás beállításait.")

@bot.tree.command(name="elemezes", description="Szöveg, vers vagy dalszöveg elemzése")
@app_commands.describe(szoveg="A vizsgálandó szöveg")
async def elemezes(interaction: discord.Interaction, szoveg: str):
    await interaction.response.defer(thinking=True)
    prompt = (
        "Elemezd az alábbi szöveget: témák, hangulat, képek, rímek és ritmus, "
        "erősségek, javítható részek. Ne találj ki olyan sort, ami nincs benne.\n\n"
        + szoveg
    )
    try:
        await reply_chunks(interaction, await ask_ai(prompt))
    except Exception:
        log.exception("Text analysis failed")
        await interaction.followup.send("Az elemzés nem sikerült.")

@bot.tree.command(name="kep", description="Kép elemzése")
@app_commands.describe(kep="A feltöltendő kép", kerdes="Mit vizsgáljon a képen?")
async def kep(interaction: discord.Interaction, kep: discord.Attachment, kerdes: str = "Írd le és elemezd a képen látható, megfigyelhető tartalmat."):
    if not kep.content_type or not kep.content_type.startswith("image/"):
        await interaction.response.send_message("Ehhez képfájlt tölts fel.", ephemeral=True)
        return
    await interaction.response.defer(thinking=True)
    try:
        data = await kep.read()
        import base64
        encoded = base64.b64encode(data).decode("ascii")
        mime = kep.content_type or "image/jpeg"
        result = await ask_ai(kerdes, f"data:{mime};base64,{encoded}")
        await reply_chunks(interaction, result)
    except Exception:
        log.exception("Image analysis failed")
        await interaction.followup.send("A képelemzés nem sikerült.")

@bot.tree.command(name="hang", description="Magyar beszédhang készítése szövegből")
@app_commands.describe(szoveg="A felolvasandó szöveg")
async def hang(interaction: discord.Interaction, szoveg: str):
    await interaction.response.defer(thinking=True)
    try:
        output = io.BytesIO()
        communicate = edge_tts.Communicate(szoveg[:2500], VOICE, rate="-8%", pitch="-15Hz")
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                output.write(chunk["data"])
        output.seek(0)
        await interaction.followup.send(
            "Elkészült a hangfájl. A hang egy általános magyar TTS-hang, nem Darth Vader hangmásolata.",
            file=discord.File(output, filename="balin-ai-hang.mp3"),
        )
    except Exception:
        log.exception("TTS failed")
        await interaction.followup.send("A hanggenerálás nem sikerült.")

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if bot.user and bot.user in message.mentions:
        prompt = message.content.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "").strip()
        attachment = next((a for a in message.attachments if a.content_type and a.content_type.startswith("image/")), None)
        try:
            if attachment:
                import base64
                data = await attachment.read()
                image_data = f"data:{attachment.content_type};base64,{base64.b64encode(data).decode('ascii')}"
                answer = await ask_ai(prompt or "Elemezd a képet.", image_data)
            else:
                answer = await ask_ai(prompt or "Szia! Miben segíthetek?")
            for i in range(0, len(answer), 1900):
                await message.reply(answer[i:i+1900], mention_author=False)
        except Exception:
            log.exception("Mention reply failed")
            await message.reply("Most nem tudtam válaszolni. Próbáld újra később.", mention_author=False)
    await bot.process_commands(message)

bot.run(DISCORD_TOKEN)
