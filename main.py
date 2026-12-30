
import os
import asyncio
import discord
from discord.ext import commands

# =========================
# NAYOA 2.0 CONFIG
# =========================

OWNER_ID = 1504060916575113307
PREFIX = "$"
TOKEN = os.getenv("DISCORD_TOKEN")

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
    print(f"✅ NAYOA 2.0 online as {bot.user}")
    print(f"🌐 Connected to {len(bot.guilds)} servers")


# =========================
# HELP COMMAND
# =========================

@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="NAYOA 2.0 COMMANDS",
        description="Select a command category below.",
        color=discord.Color.blue()
    )

    embed.add_field(
        name="👑 Owner",
        value="`$owner` `$announce` `$setstatus` `$serverlist` `$maintenance`",
        inline=False
    )

    embed.add_field(
        name="🛡️ Moderation",
        value="`$kick` `$ban` `$unban` `$clear` `$mute` `$unmute` `$warn` `$warnings` `$unwarn` `$slowmode` `$lock` `$unlock`",
        inline=False
    )

    embed.add_field(
        name="🤖 AutoMod",
        value="`$blockword` `$unblockword` `$automodstatus`",
        inline=False
    )

    embed.add_field(
        name="🎉 Fun",
        value="`$8ball` `$coinflip` `$roll` `$joke` `$rps` `$ship` `$hug`",
        inline=False
    )

    embed.add_field(
        name="💤 AFK",
        value="`$afk`",
        inline=False
    )

    embed.add_field(
        name="👤 Utility",
        value="`$avatar` `$userinfo` `$serverinfo` `$ping`",
        inline=False
    )

    embed.add_field(
        name="📊 Community",
        value="`$poll` `$suggest` `$remindme`",
        inline=False
    )

    embed.add_field(
        name="🎫 Tickets",
        value="`$ticket` `$claim` `$close` `$adduser` `$removeuser` `$rename` `$ticketinfo`",
        inline=False
    )

    embed.add_field(
        name="📢 Say",
        value="`$say` `$dm` `$sayhelp`",
        inline=False
    )

    embed.set_footer(text="NAYOA 2.0 | Developed for your server")
    await ctx.send(embed=embed)


# =========================
# START BOT
# =========================

async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing from FadeHost!")

    async with bot:
        await bot.load_extension("say")
        await bot.load_extension("allcommands")
        await bot.load_extension("afk")
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
