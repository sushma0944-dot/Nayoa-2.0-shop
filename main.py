import os
import discord
from discord.ext import commands

TOKEN = os.getenv("DISCORD_TOKEN")
OWNER_ID = 1504060916575113307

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
        commands_list.append(f"`${command.name}`")

    embed.description = "\n".join(commands_list)
    embed.set_footer(text="NAYOA 2.0 SHOP")
    await ctx.send(embed=embed)


@bot.command(name="say")
async def say_command(ctx, channel: discord.TextChannel, *, message: str):
    if ctx.author.id != OWNER_ID:
        return await ctx.send("❌ Owner only command.")

    await channel.send(message)
    await ctx.send("✅ Message sent.")


async def main():
    if not TOKEN:
        raise RuntimeError("Set the DISCORD_TOKEN environment variable.")

    async with bot:
        await bot.load_extension("shop")
        await bot.load_extension("say")
        await bot.start(TOKEN)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
