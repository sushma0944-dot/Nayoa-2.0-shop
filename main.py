import os
import discord
from discord.ext import commands

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(
    command_prefix="$",
    intents=intents,
    help_command=None
)

@bot.event
async def on_ready():
    print(f"NAYOA 2.0 SHOP online as {bot.user}")

async def main():
    if not TOKEN:
        raise RuntimeError("Set the DISCORD_TOKEN environment variable.")
    async with bot:
        await bot.load_extension("shop")
        await bot.start(TOKEN)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
