
import re
import time
import discord
from collections import defaultdict, deque
from discord.ext import commands


class AutoMod(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.recent_messages = defaultdict(lambda: deque(maxlen=6))
        self.blocked_words = set()

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return

        # Anti-spam: 5 messages in 5 seconds
        now = time.monotonic()
        key = (message.guild.id, message.author.id)
        history = self.recent_messages[key]
        history.append(now)

        if len(history) >= 5 and now - history[0] <= 5:
            try:
                await message.delete()
                await message.channel.send(
                    f"⚠️ {message.author.mention}, slow down! Anti-spam triggered.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass
            return

        # Excessive mentions
        if len(message.mentions) >= 5:
            try:
                await message.delete()
                await message.channel.send(
                    f"⚠️ {message.author.mention}, excessive mentions are not allowed.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass
            return

        # Discord invite links
        if re.search(r"(discord\.gg/|discord\.com/invite/)", message.content, re.I):
            try:
                await message.delete()
                await message.channel.send(
                    f"⚠️ {message.author.mention}, invite links are not allowed.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass
            return

        # Blocked words
        if any(word in message.content.lower() for word in self.blocked_words):
            try:
                await message.delete()
                await message.channel.send(
                    f"⚠️ {message.author.mention}, that word is not allowed.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def blockword(self, ctx, *, word: str):
        self.blocked_words.add(word.lower())
        await ctx.send(f"✅ Added `{word}` to blocked words.")

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def unblockword(self, ctx, *, word: str):
        self.blocked_words.discard(word.lower())
        await ctx.send(f"✅ Removed `{word}` from blocked words.")

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def automodstatus(self, ctx):
        embed = discord.Embed(
            title="🛡️ NAYOA AUTO MOD",
            description="Auto moderation is active.",
            color=discord.Color.blue()
        )
        embed.add_field(name="Anti-spam", value="Enabled")
        embed.add_field(name="Mention filter", value="Enabled")
        embed.add_field(name="Invite filter", value="Enabled")
        embed.add_field(name="Blocked words", value=str(len(self.blocked_words)))
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(AutoMod(bot))
