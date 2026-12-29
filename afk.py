
import discord
from discord.ext import commands


OWNER_ID = 1504060916575113307


class AFK(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.afk_users = {}

    @commands.command(name="afk")
    async def afk(self, ctx, *, reason="No reason provided"):
        self.afk_users[ctx.author.id] = reason

        await ctx.send(
            f"💤 **{ctx.author.display_name} is now AFK!**\n"
            f"Reason: {reason}"
        )

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return

        user_id = message.author.id

        # Detect owner returning in a ticket
        if user_id == OWNER_ID and user_id in self.afk_users:
            channel_name = message.channel.name.lower()

            if "ticket" in channel_name:
                del self.afk_users[user_id]

                await message.channel.send(
                    f"👋 Welcome back, {message.author.mention}! "
                    "You're no longer AFK. 🥀"
                )

        # Notify when someone mentions an AFK user
        for mentioned_user in message.mentions:
            if mentioned_user.id in self.afk_users:
                reason = self.afk_users[mentioned_user.id]

                await message.channel.send(
                    f"💤 {mentioned_user.display_name} is currently AFK.\n"
                    f"Reason: {reason}"
                )

    @commands.command(name="afkhelp")
    async def afkhelp(self, ctx):
        await ctx.send(
            "**💤 AFK SYSTEM**\n"
            "`$afk [reason]` - Set yourself AFK.\n"
            "When you send a message in a ticket, "
            "the bot announces your return."
        )


async def setup(bot):
    await bot.add_cog(AFK(bot))
