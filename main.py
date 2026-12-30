
import os
import asyncio
import discord
import uvicorn

from discord.ext import commands
from api import app

# =========================
# NAYOA ULTRA CONFIG
# =========================

OWNER_ID = 1504060916575113307
PREFIX = "$"
TOKEN = os.getenv("DISCORD_TOKEN")
PORT = int(os.getenv("PORT", "8000"))

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(
    command_prefix=PREFIX,
    intents=intents,
    help_command=None
)

# =========================
# BOT EVENTS
# =========================

@bot.event
async def on_ready():
    print(f"NAYOA ULTRA online as {bot.user}")
    print(f"Connected to {len(bot.guilds)} servers")


# =========================
# HELP COMMAND
# =========================

@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="NAYOA ULTRA COMMANDS",
        description="Select a command category below.",
        color=discord.Color.blue()
    )

    categories = {
        "👑 Owner": "$owner $announce $setstatus $serverlist $maintenance",
        "🛡️ Moderation": "$kick $ban $unban $clear $mute $unmute $warn $warnings $unwarn $slowmode $lock $unlock",
        "🤖 AutoMod": "$blockword $unblockword $automodstatus",
        "🎉 Fun": "$8ball $coinflip $roll $joke $rps $ship $hug",
        "💤 AFK": "$afk",
        "👤 Utility": "$avatar $userinfo $serverinfo $ping",
        "📊 Community": "$poll $suggest $remindme",
        "🎫 Tickets": "$ticket $claim $close $adduser $removeuser $rename $ticketinfo",
        "📢 Say": "$say $dm $sayhelp"
    }

    for name, commands_list in categories.items():
        embed.add_field(
            name=name,
            value=f"`{commands_list}`",
            inline=False
        )

    embed.set_footer(text="NAYOA ULTRA | Dashboard Edition")
    await ctx.send(embed=embed)


# =========================
# START API + BOT
# =========================

async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing!")

    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=PORT,
        log_level="info"
    )

    server = uvicorn.Server(config)
    api_task = asyncio.create_task(server.serve())

    try:
        async with bot:
            await bot.load_extension("say")
            await bot.load_extension("allcommands")
            await bot.load_extension("afk")

            await bot.start(TOKEN)
    finally:
        server.should_exit = True
        await api_task


if __name__ == "__main__":
    asyncio.run(main())
