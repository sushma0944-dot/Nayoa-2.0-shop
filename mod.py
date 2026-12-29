
import discord
from discord.ext import commands


class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(kick_members=True)
    @commands.bot_has_permissions(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason="No reason provided"):
        if member == ctx.author or member == ctx.guild.owner:
            return await ctx.send("❌ You cannot kick this member.")

        await member.kick(reason=reason)
        await ctx.send(f"✅ Kicked **{member}**. Reason: {reason}")

    @commands.command()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def ban(self, ctx, member: discord.Member, *, reason="No reason provided"):
        if member == ctx.author or member == ctx.guild.owner:
            return await ctx.send("❌ You cannot ban this member.")

        await member.ban(reason=reason)
        await ctx.send(f"✅ Banned **{member}**. Reason: {reason}")

    @commands.command()
    @commands.has_permissions(ban_members=True)
    @commands.bot_has_permissions(ban_members=True)
    async def unban(self, ctx, user_id: int):
        user = await self.bot.fetch_user(user_id)
        await ctx.guild.unban(user)
        await ctx.send(f"✅ Unbanned **{user}**.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    @commands.bot_has_permissions(manage_messages=True)
    async def clear(self, ctx, amount: int):
        if amount < 1 or amount > 100:
            return await ctx.send("❌ Enter an amount between 1 and 100.")

        deleted = await ctx.channel.purge(limit=amount + 1)
        await ctx.send(f"✅ Deleted {len(deleted) - 1} messages.", delete_after=5)

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ You don't have permission.")
        elif isinstance(error, commands.BotMissingPermissions):
            await ctx.send("❌ I don't have the required permissions.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send("❌ Missing command arguments.")
        elif isinstance(error, commands.BadArgument):
            await ctx.send("❌ Invalid user or amount.")


async def setup(bot):
    await bot.add_cog(Moderation(bot))

