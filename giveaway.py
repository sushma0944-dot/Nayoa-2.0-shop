
import discord
import sqlite3
import random
import time
import re
from discord.ext import commands, tasks

DB = sqlite3.connect("giveaways.sqlite3")
DB.execute("""
CREATE TABLE IF NOT EXISTS giveaways (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER,
    channel_id INTEGER,
    message_id INTEGER,
    prize TEXT,
    winners INTEGER,
    end_time INTEGER,
    entries TEXT DEFAULT '',
    ended INTEGER DEFAULT 0
)
""")
DB.commit()


def get_giveaway(gid):
    return DB.execute(
        "SELECT * FROM giveaways WHERE id = ?", (gid,)
    ).fetchone()


def parse_duration(value):
    match = re.fullmatch(r"(\d+)(s|m|h|d)", value.lower())
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2)
    seconds = amount * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]

    if not 30 <= seconds <= 30 * 86400:
        return None

    return seconds


class GiveawayView(discord.ui.View):
    def __init__(self, gid):
        super().__init__(timeout=None)
        self.gid = gid

        button = discord.ui.Button(
            label="🎉 Enter Giveaway",
            style=discord.ButtonStyle.green,
            custom_id=f"giveaway:join:{gid}"
        )
        button.callback = self.join
        self.add_item(button)

    async def join(self, interaction):
        row = get_giveaway(self.gid)

        if not row or row[8]:
            return await interaction.response.send_message(
                "This giveaway has ended.", ephemeral=True
            )

        if interaction.guild_id != row[1]:
            return await interaction.response.send_message(
                "This giveaway belongs to another server.",
                ephemeral=True
            )

        entries = set(filter(None, row[7].split(",")))
        user_id = str(interaction.user.id)

        if user_id in entries:
            entries.remove(user_id)
            message = "You left the giveaway."
        else:
            entries.add(user_id)
            message = "You entered the giveaway! 🎉"

        DB.execute(
            "UPDATE giveaways SET entries = ? WHERE id = ?",
            (",".join(entries), self.gid)
        )
        DB.commit()

        await interaction.response.send_message(
            message, ephemeral=True
        )


class Giveaway(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_giveaways.start()

    def cog_unload(self):
        self.check_giveaways.cancel()

    @tasks.loop(seconds=15)
    async def check_giveaways(self):
        now = int(time.time())
        rows = DB.execute(
            "SELECT id FROM giveaways WHERE ended = 0 AND end_time <= ?",
            (now,)
        ).fetchall()

        for row in rows:
            await self.finish(row[0])

    @check_giveaways.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    @commands.Cog.listener()
    async def on_ready(self):
        rows = DB.execute(
            "SELECT id FROM giveaways WHERE ended = 0"
        ).fetchall()

        for row in rows:
            self.bot.add_view(GiveawayView(row[0]))

    async def finish(self, gid):
        row = get_giveaway(gid)

        if not row or row[8]:
            return

        DB.execute(
            "UPDATE giveaways SET ended = 1 WHERE id = ?",
            (gid,)
        )
        DB.commit()

        entries = list(filter(None, row[7].split(",")))
        winners = random.sample(
            entries, min(row[5], len(entries))
        ) if entries else []

        channel = self.bot.get_channel(row[2])

        if channel:
            if winners:
                mentions = ", ".join(
                    f"<@{uid}>" for uid in winners
                )
                await channel.send(
                    f"🏆 **Giveaway #{gid} ended!**\n"
                    f"Prize: **{row[4]}**\n"
                    f"Winner(s): {mentions}"
                )
            else:
                await channel.send(
                    f"Giveaway #{gid} ended with no entries."
                )

            try:
                message = await channel.fetch_message(row[3])
                embed = discord.Embed(
                    title="🎉 GIVEAWAY ENDED",
                    description=(
                        f"**Prize:** {row[4]}\n"
                        f"**Winner(s):** " +
                        (", ".join(f"<@{uid}>" for uid in winners)
                         if winners else "No entries")
                    ),
                    color=discord.Color.dark_grey()
                )
                await message.edit(embed=embed, view=None)
            except discord.HTTPException:
                pass

    @commands.command(name="gstart")
    @commands.has_permissions(manage_guild=True)
    async def gstart(self, ctx, duration: str, winners: int, *, prize: str):
        seconds = parse_duration(duration)

        if seconds is None:
            return await ctx.send(
                "❌ Use `30s`, `10m`, `2h`, or `1d`."
            )

        if not 1 <= winners <= 20:
            return await ctx.send(
                "❌ Winners must be between 1 and 20."
            )

        if not prize.strip() or len(prize) > 200:
            return await ctx.send("❌ Invalid prize name.")

        end_time = int(time.time()) + seconds

        cursor = DB.execute(
            """INSERT INTO giveaways
            (guild_id, channel_id, prize, winners, end_time)
            VALUES (?, ?, ?, ?, ?)""",
            (ctx.guild.id, ctx.channel.id, prize, winners, end_time)
        )
        DB.commit()
        gid = cursor.lastrowid

        embed = discord.Embed(
            title="🎉 NAYOA ULTRA GIVEAWAY",
            description=(
                f"**Prize:** {prize}\n"
                f"**Winners:** {winners}\n"
                f"**Ends:** <t:{end_time}:R>\n"
                f"**ID:** `{gid}`\n\n"
                "Click below to enter!"
            ),
            color=discord.Color.purple()
        )

        message = await ctx.send(
            embed=embed,
            view=GiveawayView(gid)
        )

        DB.execute(
            "UPDATE giveaways SET message_id = ? WHERE id = ?",
            (message.id, gid)
        )
        DB.commit()

    @commands.command(name="gend")
    @commands.has_permissions(manage_guild=True)
    async def gend(self, ctx, gid: int):
        row = get_giveaway(gid)

        if not row or row[1] != ctx.guild.id:
            return await ctx.send("❌ Giveaway not found.")

        if row[8]:
            return await ctx.send("❌ Already ended.")

        await self.finish(gid)
        await ctx.send(f"✅ Giveaway #{gid} ended.")

    @commands.command(name="gcancel")
    @commands.has_permissions(manage_guild=True)
    async def gcancel(self, ctx, gid: int):
        row = get_giveaway(gid)

        if not row or row[1] != ctx.guild.id:
            return await ctx.send("❌ Giveaway not found.")

        if row[8]:
            return await ctx.send("❌ Already ended.")

        DB.execute(
            "UPDATE giveaways SET ended = 1 WHERE id = ?",
            (gid,)
        )
        DB.commit()

        channel = self.bot.get_channel(row[2])
        if channel:
            try:
                message = await channel.fetch_message(row[3])
                await message.edit(
                    content="❌ Giveaway cancelled.",
                    embed=None,
                    view=None
                )
            except discord.HTTPException:
                pass

        await ctx.send(f"❌ Giveaway #{gid} cancelled.")

    @commands.command(name="greroll")
    @commands.has_permissions(manage_guild=True)
    async def greroll(self, ctx, gid: int):
        row = get_giveaway(gid)

        if not row or row[1] != ctx.guild.id:
            return await ctx.send("❌ Giveaway not found.")

        if not row[8]:
            return await ctx.send("❌ Giveaway is still active.")

        entries = list(filter(None, row[7].split(",")))

        if not entries:
            return await ctx.send("❌ No participants.")

        winner = random.choice(entries)

        await ctx.send(
            f"🎉 **New winner for giveaway #{gid}!**\n"
            f"Winner: <@{winner}>\n"
            f"Prize: **{row[4]}**"
        )

    @commands.command(name="glist")
    async def glist(self, ctx):
        rows = DB.execute(
            "SELECT id, prize, end_time FROM giveaways "
            "WHERE guild_id = ? AND ended = 0",
            (ctx.guild.id,)
        ).fetchall()

        if not rows:
            return await ctx.send("No active giveaways.")

        embed = discord.Embed(
            title="🎉 Active Giveaways",
            color=discord.Color.purple()
        )

        for gid, prize, end_time in rows:
            embed.add_field(
                name=f"Giveaway #{gid}",
                value=f"Prize: **{prize}**\nEnds: <t:{end_time}:R>",
                inline=False
            )

        await ctx.send(embed=embed)

    @commands.command(name="ginfo")
    async def ginfo(self, ctx, gid: int):
        row = get_giveaway(gid)

        if not row or row[1] != ctx.guild.id:
            return await ctx.send("❌ Giveaway not found.")

        entries = list(filter(None, row[7].split(",")))

        embed = discord.Embed(
            title=f"Giveaway #{gid}",
            description=(
                f"**Prize:** {row[4]}\n"
                f"**Winners:** {row[5]}\n"
                f"**Participants:** {len(entries)}\n"
                f"**Status:** {'Ended' if row[8] else 'Active'}"
            ),
            color=discord.Color.purple()
        )
        await ctx.send(embed=embed)

    @commands.command(name="swinner")
    @commands.has_permissions(administrator=True)
    async def swinner(self, ctx, gid: int, member: discord.Member):
        row = get_giveaway(gid)

        if not row or row[1] != ctx.guild.id:
            return await ctx.send("❌ Giveaway not found.")

        if row[8]:
            return await ctx.send("❌ Already ended.")

        entries = set(filter(None, row[7].split(",")))

        if str(member.id) not in entries:
            return await ctx.send("❌ Member hasn't entered.")

        DB.execute(
            "UPDATE giveaways SET ended = 1 WHERE id = ?",
            (gid,)
        )
        DB.commit()

        await ctx.send(
            f"🏆 **Manual Winner Selection**\n"
            f"Giveaway: `#{gid}`\n"
            f"Winner: {member.mention}\n"
            f"Prize: **{row[4]}**"
        )


async def setup(bot):
    await bot.add_cog(Giveaway(bot))
