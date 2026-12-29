import discord
from discord.ext import commands

OWNER_ID = 1504060916575113307


class Say(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="say")
    async def say(self, ctx, channel: discord.TextChannel, *, message: str):
        if ctx.author.id != OWNER_ID:
            return await ctx.send("❌ Owner only command.")

        try:
            await channel.send(message)
            await ctx.send("✅ Message sent!")
        except discord.Forbidden:
            await ctx.send("❌ Missing channel permissions.")

    @commands.command(name="dm")
    async def dm(self, ctx, member: discord.Member, *, message: str):
        if ctx.author.id != OWNER_ID:
            return await ctx.send("❌ Owner only command.")

        try:
            await member.send(message)
            await ctx.send(f"✅ DM sent to {member.mention}")
        except discord.Forbidden:
            await ctx.send("❌ This member cannot receive DMs.")

    @commands.command(name="sayhelp")
    async def sayhelp(self, ctx):
        embed = discord.Embed(
            title="NAYOA 2.0 — Say Commands",
            color=discord.Color.blue()
        )
        embed.add_field(
            name="$say",
            value="$say #channel Your message",
            inline=False
        )
        embed.add_field(
            name="$dm",
            value="$dm @user Your message",
            inline=False
        )
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Say(bot))
