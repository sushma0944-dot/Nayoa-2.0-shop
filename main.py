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


@bot.command(name="help")
async def help_command(ctx):
    embed = discord.Embed(
        title="NAYOA 2.0 SHOP — Commands",
        color=discord.Color.blue()
    )

    commands_list = []

    for command in bot.commands:
        if command.hidden or command.name == "help":
            continue
        commands_list.append(f"`{command.name}`")

    embed.description = "\n".join(sorted(commands_list))
    await ctx.send(embed=embed)


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKEN is missing.")

    async with bot:
        await bot.load_extension("shop")
        print("SHOP loaded!")

        await bot.load_extension("say")
        print("SAY loaded!")
        print("MAIN.PY UPDATED")
        await bot.start(TOKEN)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
