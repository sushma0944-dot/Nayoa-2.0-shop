
import os
import re
import time
import random
import sqlite3
import asyncio
import discord

from collections import defaultdict, deque
from datetime import datetime, timezone
from discord.ext import commands


# =====================================
# NAYOA 2.0 CONFIGURATION
# =====================================

OWNER_ID = 1504060916575113307
PREFIX = "$"

STAFF_ROLE_ID = int(os.getenv("TICKET_STAFF_ROLE_ID", "0"))
TICKET_CATEGORY_ID = int(os.getenv("TICKET_CATEGORY_ID", "0"))
SUGGESTION_CHANNEL_ID = int(os.getenv("SUGGESTION_CHANNEL_ID", "0"))

DB = sqlite3.connect("nayoa.sqlite3")
DB.execute("""
CREATE TABLE IF NOT EXISTS warnings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER,
    user_id INTEGER,
    moderator_id INTEGER,
    reason TEXT
)
""")
DB.execute("""
CREATE TABLE IF NOT EXISTS tickets (
    channel_id INTEGER PRIMARY KEY,
    owner_id INTEGER,
    claimed_by INTEGER,
    created_at TEXT
)
""")
DB.commit()


# =====================================
# MAIN COG
# =====================================

class AllCommands(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.afk_users = {}
        self.spam_history = defaultdict(lambda: deque(maxlen=6))
        self.blocked_words = set()
        self.maintenance = False

    async def is_owner(self, ctx):
        return ctx.author.id == OWNER_ID

    async def staff_check(self, ctx):
        return (
            ctx.author.guild_permissions.manage_channels
            or ctx.author.id == OWNER_ID
        )

    # =================================
    # OWNER COMMANDS
    # =================================

    @commands.command()
    async def owner(self, ctx):
        if not await self.is_owner(ctx):
            return await ctx.send("❌ Owner only.")

        embed = discord.Embed(
            title="👑 NAYOA 2.0 OWNER PANEL",
            color=discord.Color.gold()
        )
        embed.add_field(name="Bot", value=str(self.bot.user))
        embed.add_field(name="Servers", value=str(len(self.bot.guilds)))
        embed.add_field(name="Users", value=str(len(self.bot.users)))
        embed.add_field(name="Latency", value=f"{round(self.bot.latency * 1000)} ms")
        await ctx.send(embed=embed)

    @commands.command()
    async def announce(self, ctx, channel: discord.TextChannel, *, message):
        if not await self.is_owner(ctx):
            return await ctx.send("❌ Owner only.")

        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions.none()
        )
        await ctx.send("✅ Announcement sent.")

    @commands.command()
    async def setstatus(self, ctx, *, status):
        if not await self.is_owner(ctx):
            return await ctx.send("❌ Owner only.")

        await self.bot.change_presence(
            activity=discord.Game(name=status)
        )
        await ctx.send("✅ Bot status updated.")

    @commands.command()
    async def serverlist(self, ctx):
        if not await self.is_owner(ctx):
            return await ctx.send("❌ Owner only.")

        names = [f"• {g.name} (`{g.id}`)" for g in self.bot.guilds]
        result = "\n".join(names) or "No servers."

        if len(result) > 3900:
            result = result[:3900] + "\n..."

        await ctx.send(f"**Connected servers:**\n{result}")

    @commands.command()
    async def maintenance(self, ctx, mode: str):
        if not await self.is_owner(ctx):
            return await ctx.send("❌ Owner only.")

        if mode.lower() not in ("on", "off"):
            return await ctx.send("Use `$maintenance on` or `$maintenance off`.")

        self.maintenance = mode.lower() == "on"
        await ctx.send(f"🔧 Maintenance: **{mode.upper()}**")

    # =================================
    # MODERATION
    # =================================

    @commands.command()
    @commands.has_permissions(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason="No reason provided"):
        if member.top_role >= ctx.author.top_role and ctx.author != ctx.guild.owner:
            return await ctx.send("❌ Your role is not high enough.")

        if member == ctx.guild.owner or member == self.bot.user:
            return await ctx.send("❌ Cannot kick this member.")

        await member.kick(reason=reason)
        await ctx.send(f"✅ Kicked {member.mention}. Reason: {reason}")

    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def ban(self, ctx, member: discord.Member, *, reason="No reason provided"):
        if member.top_role >= ctx.author.top_role and ctx.author != ctx.guild.owner:
            return await ctx.send("❌ Your role is not high enough.")

        if member == ctx.guild.owner or member == self.bot.user:
            return await ctx.send("❌ Cannot ban this member.")

        await member.ban(reason=reason)
        await ctx.send(f"✅ Banned {member}. Reason: {reason}")

    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def unban(self, ctx, user_id: int):
        user = await self.bot.fetch_user(user_id)
        await ctx.guild.unban(user)
        await ctx.send(f"✅ Unbanned {user}.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def clear(self, ctx, amount: int):
        if not 1 <= amount <= 100:
            return await ctx.send("Enter an amount from 1 to 100.")

        deleted = await ctx.channel.purge(limit=amount + 1)
        await ctx.send(f"🧹 Deleted {len(deleted) - 1} messages.", delete_after=5)

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def mute(self, ctx, member: discord.Member, minutes: int, *, reason="No reason provided"):
        if not 1 <= minutes <= 40320:
            return await ctx.send("Choose between 1 and 40320 minutes.")

        await member.timeout(
            discord.utils.utcnow() + discord.timedelta(minutes=minutes),
            reason=reason
        )
        await ctx.send(f"🔇 Timed out {member.mention} for {minutes} minutes.")

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def unmute(self, ctx, member: discord.Member):
        await member.timeout(None)
        await ctx.send(f"🔊 Timeout removed for {member.mention}.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def warn(self, ctx, member: discord.Member, *, reason="No reason provided"):
        DB.execute(
            "INSERT INTO warnings (guild_id,user_id,moderator_id,reason) VALUES (?,?,?,?)",
            (ctx.guild.id, member.id, ctx.author.id, reason)
        )
        DB.commit()
        await ctx.send(f"⚠️ {member.mention} has been warned. Reason: {reason}")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def warnings(self, ctx, member: discord.Member):
        rows = DB.execute(
            "SELECT id,reason FROM warnings WHERE guild_id=? AND user_id=?",
            (ctx.guild.id, member.id)
        ).fetchall()

        if not rows:
            return await ctx.send("No warnings found.")

        result = "\n".join(f"`#{r[0]}` {r[1]}" for r in rows)
        await ctx.send(f"⚠️ **Warnings for {member}:**\n{result}")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def unwarn(self, ctx, warning_id: int):
        result = DB.execute(
            "DELETE FROM warnings WHERE id=? AND guild_id=?",
            (warning_id, ctx.guild.id)
        )
        DB.commit()

        if result.rowcount:
            await ctx.send("✅ Warning removed.")
        else:
            await ctx.send("❌ Warning not found.")

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def slowmode(self, ctx, seconds: int):
        if not 0 <= seconds <= 21600:
            return await ctx.send("Use a value from 0 to 21600.")

        await ctx.channel.edit(slowmode_delay=seconds)
        await ctx.send(f"✅ Slowmode set to {seconds} seconds.")

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def lock(self, ctx):
        await ctx.channel.set_permissions(
            ctx.guild.default_role,
            send_messages=False
        )
        await ctx.send("🔒 Channel locked.")

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def unlock(self, ctx):
        await ctx.channel.set_permissions(
            ctx.guild.default_role,
            send_messages=None
        )
        await ctx.send("🔓 Channel unlocked.")

    # =================================
    # AUTOMOD
    # =================================

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return

        if message.author.guild_permissions.manage_messages:
            return

        content = message.content.lower()
        key = (message.guild.id, message.author.id)

        # Repeated message detection
        now = time.monotonic()
        history = self.spam_history[key]
        history.append(now)

        if len(history) >= 5 and now - history[0] <= 5:
            try:
                await message.delete()
                await message.channel.send(
                    f"⚠️ {message.author.mention}, slow down!",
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
                    "⚠️ Excessive mentions are not allowed.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass
            return

        # Invite links
        if re.search(r"(discord\.gg/|discord\.com/invite/)", content):
            try:
                await message.delete()
                await message.channel.send(
                    "⚠️ Discord invites are not allowed.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass
            return

        # Blocked words
        if any(word in content for word in self.blocked_words):
            try:
                await message.delete()
                await message.channel.send(
                    "⚠️ That word is not allowed.",
                    delete_after=5
                )
            except discord.Forbidden:
                pass
            return

        # AFK return for everyone, in ticket channels
        if message.author.id in self.afk_users:
            is_ticket = DB.execute(
                "SELECT 1 FROM tickets WHERE channel_id=?",
                (message.channel.id,)
            ).fetchone()

            if is_ticket:
                del self.afk_users[message.author.id]
                await message.channel.send(
                    f"👋 Welcome back {message.author.mention}! "
                    "You're no longer AFK. 🥀"
                )

        # AFK mention notification
        for member in message.mentions:
            if member.id in self.afk_users:
                await message.channel.send(
                    f"💤 {member.display_name} is AFK: "
                    f"{self.afk_users[member.id]}"
                )

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def blockword(self, ctx, *, word):
        self.blocked_words.add(word.lower())
        await ctx.send(f"✅ Blocked word added: `{word}`")

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def unblockword(self, ctx, *, word):
        self.blocked_words.discard(word.lower())
        await ctx.send(f"✅ Blocked word removed: `{word}`")

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def automodstatus(self, ctx):
        await ctx.send(
            "🛡️ **AUTOMOD STATUS**\n"
            "Anti-spam: Enabled\n"
            "Invite filter: Enabled\n"
            "Mention filter: Enabled\n"
            f"Blocked words: {len(self.blocked_words)}"
        )

    # =================================
    # AFK SYSTEM
    # =================================

    @commands.command()
    async def afk(self, ctx, *, reason="No reason provided"):
        self.afk_users[ctx.author.id] = reason
        await ctx.send(f"💤 {ctx.author.mention} is now AFK: {reason}")

    # =================================
    # FUN COMMANDS
    # =================================

    @commands.command(name="8ball")
    async def eightball(self, ctx, *, question):
        answers = [
            "Yes!", "Definitely!", "Maybe...", "Ask again later.",
            "Nope!", "Absolutely not!", "The future is unclear."
        ]
        await ctx.send(f"🎱 {question}\n**{random.choice(answers)}**")

    @commands.command()
    async def coinflip(self, ctx):
        await ctx.send(f"🪙 **{random.choice(['Heads', 'Tails'])}**")

    @commands.command()
    async def roll(self, ctx):
        await ctx.send(f"🎲 You rolled **{random.randint(1, 6)}**")

    @commands.command()
    async def joke(self, ctx):
        jokes = [
            "Why did the computer get cold? It left its Windows open.",
            "Why was the math book sad? It had too many problems.",
            "What do you call a fake noodle? An impasta!",
            "Why did the developer go broke? They used all their cache."
        ]
        await ctx.send(random.choice(jokes))

    @commands.command()
    async def rps(self, ctx, choice):
        choice = choice.lower()
        options = ["rock", "paper", "scissors"]

        if choice not in options:
            return await ctx.send("Use rock, paper, or scissors.")

        bot_choice = random.choice(options)

        if choice == bot_choice:
            result = "Draw!"
        elif (choice, bot_choice) in [
            ("rock", "scissors"),
            ("paper", "rock"),
            ("scissors", "paper")
        ]:
            result = "You win!"
        else:
            result = "I win!"

        await ctx.send(
            f"You: **{choice}**\nBot: **{bot_choice}**\n{result}"
        )

    @commands.command()
    async def ship(self, ctx, user1: discord.Member, user2: discord.Member):
        score = random.randint(0, 100)
        await ctx.send(
            f"💞 {user1.mention} + {user2.mention}\n"
            f"Compatibility: **{score}%** (just for fun)"
        )

    @commands.command()
    async def hug(self, ctx, member: discord.Member):
        await ctx.send(f"🤗 {ctx.author.mention} sends a friendly hug to {member.mention}!")

    # =================================
    # USER AND SERVER INFO
    # =================================

    @commands.command()
    async def avatar(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        await ctx.send(member.display_avatar.url)

    @commands.command()
    async def userinfo(self, ctx, member: discord.Member = None):
        member = member or ctx.author

        embed = discord.Embed(
            title=f"User Information: {member}",
            color=discord.Color.blue()
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="ID", value=member.id)
        embed.add_field(name="Joined", value=member.joined_at or "Unknown")
        embed.add_field(name="Created", value=member.created_at)
        await ctx.send(embed=embed)

    @commands.command()
    async def serverinfo(self, ctx):
        guild = ctx.guild
        embed = discord.Embed(
            title=guild.name,
            color=discord.Color.blue()
        )
        embed.add_field(name="Members", value=guild.member_count)
        embed.add_field(name="Channels", value=len(guild.channels))
        embed.add_field(name="Roles", value=len(guild.roles))
        embed.add_field(name="Owner", value=str(guild.owner))
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        await ctx.send(embed=embed)

    @commands.command()
    async def ping(self, ctx):
        await ctx.send(f"🏓 Pong! `{round(self.bot.latency * 1000)}ms`")

    # =================================
    # POLLS AND SUGGESTIONS
    # =================================

    @commands.command()
    async def poll(self, ctx, *, question):
        embed = discord.Embed(
            title="📊 Community Poll",
            description=question,
            color=discord.Color.blue()
        )
        embed.set_footer(text=f"Poll by {ctx.author}")
        msg = await ctx.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")

    @commands.command()
    async def suggest(self, ctx, *, suggestion):
        channel = self.bot.get_channel(SUGGESTION_CHANNEL_ID) if SUGGESTION_CHANNEL_ID else ctx.channel
        if channel is None:
            return await ctx.send("❌ Suggestion channel not found.")

        embed = discord.Embed(
            title="💡 New Suggestion",
            description=suggestion,
            color=discord.Color.gold()
        )
        embed.set_footer(text=f"Suggested by {ctx.author}")
        msg = await channel.send(embed=embed)
        await msg.add_reaction("👍")
        await msg.add_reaction("👎")
        await ctx.send("✅ Suggestion submitted.")

    # =================================
    # REMINDERS
    # =================================

    @commands.command()
    async def remindme(self, ctx, seconds: int, *, reminder):
        if not 5 <= seconds <= 604800:
            return await ctx.send("Choose between 5 seconds and 7 days.")

        await ctx.send(f"⏰ I'll remind you in {seconds} seconds.")
        await asyncio.sleep(seconds)

        try:
            await ctx.author.send(f"⏰ Reminder: {reminder}")
        except discord.Forbidden:
            await ctx.send(f"{ctx.author.mention} Reminder: {reminder}")

    # =================================
    # TICKET SYSTEM
    # =================================

    @commands.command()
    async def ticket(self, ctx):
        existing = DB.execute(
            "SELECT channel_id FROM tickets WHERE owner_id=?",
            (ctx.author.id,)
        ).fetchone()

        if existing:
            channel = self.bot.get_channel(existing[0])
            if channel:
                return await ctx.send(f"❌ You already have a ticket: {channel.mention}")

        category = self.bot.get_channel(TICKET_CATEGORY_ID) if TICKET_CATEGORY_ID else None

        if category is None:
            category = await ctx.guild.create_category("NAYOA TICKETS")

        overwrites = {
            ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            ctx.author: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            ),
            ctx.guild.me: discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                manage_channels=True
            )
        }

        staff_role = ctx.guild.get_role(STAFF_ROLE_ID) if STAFF_ROLE_ID else None
        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True
            )

        channel = await ctx.guild.create_text_channel(
            f"ticket-{ctx.author.name}".lower()[:90],
            category=category,
            overwrites=overwrites
        )

        DB.execute(
            "INSERT INTO tickets VALUES (?,?,?,?)",
            (channel.id, ctx.author.id, None, datetime.now(timezone.utc).isoformat())
        )
        DB.commit()

        await channel.send(
            f"🎫 Welcome {ctx.author.mention}!\n"
            "Staff will assist you soon.\n"
            "Use $close to close this ticket."
        )
async def setup(bot):
    await bot.add_cog(AllCommands(bot))
