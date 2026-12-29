import discord
from discord.ext import commands

OWNER_ID = 1504060916575113307


class Say(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="say")
    async def say(self, ctx, channel: discord.TextChannel, *, message: str):
        if ctx.author.id != OWNER_ID:
            return await ctx.send("❌ Owner only.")

        try:
            await channel.send(
                message,
                allowed_mentions=discord.AllowedMentions.none()
            )
            await ctx.send("✅ Message sent!")
        except discord.Forbidden:
            await ctx.send("❌ No permission to send messages there.")
        except discord.HTTPException as e:
            await ctx.send(f"❌ Discord error: {e}")

    @commands.command(name="dm")
    async def dm(self, ctx, member: discord.Member, *, message: str):
        if ctx.author.id != OWNER_ID:
            return await ctx.send("❌ Owner only.")

        try:
            await member.send(
                message,
                allowed_mentions=discord.AllowedMentions.none()
            )
            await ctx.send(f"✅ DM sent to {member.display_name}.")
        except discord.Forbidden:
            await ctx.send("❌ This member cannot receive DMs.")
        except discord.HTTPException as e:
            await ctx.send(f"❌ Discord error: {e}")

    @commands.command(name="sayhelp")
    async def sayhelp(self, ctx):
        embed = discord.Embed(
            title="NAYOA 2.0 SAY SYSTEM",
            color=discord.Color.blue()
        )
        embed.add_field(
            name="$say",
            value="$say #channel message",
            inline=False
        )
        embed.add_field(
            name="$dm",
            value="$dm @user message",
            inline=False
        )
        embed.add_field(
            name="$sayhelp",
            value="Show say commands.",
            inline=False
        )
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Say(bot))
