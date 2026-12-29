
import os
import discord
from discord.ext import commands

OWNER_ID = 1504060916575113307
TOKEN = os.getenv("DISCORD_TOKEN")
PREFIX = "$"

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(
    command_prefix=PREFIX,
    intents=intents,
    help_command=None
)


@bot.event
async def on_ready():
    print(f"NAYOA 2.0 online as {bot.user}")


@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="NAYOA 2.0 COMMANDS",
        description="Here are the available commands:",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="📢 Say System",
        value=(
            "`$say #channel message`\n"
            "`$dm @user message`\n"
            "`$sayhelp`"
        ),
        inline=False
    )

    embed.add_field(
        name="⚙️ General",
        value="`$help`",
        inline=False
    )

    await ctx.send(embed=embed)


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing!")

    async with bot:
        await bot.load_extension("say")
        await bot.start(TOKEN)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
