
import discord
from discord.ext import commands


class AFK(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.afk_users = {}

    @commands.command(name="afk")
    async def afk(self, ctx, *, reason="AFK"):
        self.afk_users[ctx.author.id] = {
            "reason": reason,
            "time": discord.utils.utcnow()
        }

        embed = discord.Embed(
            title="💤 AFK Activated",
            description=f"{ctx.author.mention} is now AFK.",
            color=discord.Color.orange()
        )
        embed.add_field(name="Reason", value=reason)
        embed.set_footer(text="NAYOA ULTRA AFK SYSTEM")

        await ctx.send(embed=embed)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return

        user_id = message.author.id

        # Welcome back when an AFK user sends a message
        if user_id in self.afk_users:
            data = self.afk_users.pop(user_id)

            duration = discord.utils.utcnow() - data["time"]
            days = duration.days
            hours, remainder = divmod(duration.seconds, 3600)
            minutes, seconds = divmod(remainder, 60)

            embed = discord.Embed(
                title="👋 Welcome Back!",
                description=f"{message.author.mention} is no longer AFK.",
                color=discord.Color.green()
            )
            embed.add_field(
                name="💤 AFK Duration",
                value=f"{days}d {hours}h {minutes}m {seconds}s",
                inline=False
            )
            embed.add_field(
                name="📝 Previous Reason",
                value=data["reason"],
                inline=False
            )
            embed.set_footer(text="NAYOA ULTRA • AFK SYSTEM")

            await message.channel.send(embed=embed)
            return

        # Notify members when they mention someone AFK
        for user in message.mentions:
            if user.id in self.afk_users:
                data = self.afk_users[user.id]

                embed = discord.Embed(
                    title="💤 User is AFK",
                    description=f"{user.mention} is currently AFK.",
                    color=discord.Color.orange()
                )
                embed.add_field(
                    name="Reason",
                    value=data["reason"],
                    inline=False
                )

                await message.channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(AFK(bot))
