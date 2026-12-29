import os
import re
import sqlite3
import asyncio
import discord
from discord.ext import commands

# NAYOA 2.0 SHOP COG
# Requires: pip install -U discord.py
# Load with: await bot.load_extension("shop")
# Enable Message Content Intent in the Discord Developer Portal and in your bot code.

DB_PATH = os.getenv("SHOP_DB_PATH", "nayoa_shop.sqlite3")
CURRENCY = "SEVICE"
STAFF_ROLE_ID = int(os.getenv("SHOP_STAFF_ROLE_ID", "0"))  # Optional; can also use $shopstaff @Role
OWNER_ID = 1504060916575113307

# Prices are stored as SEVICE. 1 SEVICE = 1M.
CATALOG = {
    "🏆 TITLES": [
        ("All Fruit Awakening (must own the fruits)", 20),
        ("Raging Demon", 300),
    ],
    "🍇 FRUIT SKILL TREE": [
        ("Sand Fruit", 90), ("Spider Fruit", 120), ("Quake Fruit", 140),
        ("Magma Fruit", 120), ("Phoenix Fruit", 160), ("Buddha Fruit", 170),
        ("Gravity Fruit", 200), ("Lightning Fruit", 220), ("Control Fruit", 290),
        ("Dough Fruit", 270), ("Flame Fruit", 450), ("Ice Fruit", 500),
        ("Dark Fruit", 520), ("Light Fruit", 550), ("Eagle Fruit", 550),
        ("Pain Fruit", 600), ("Venom Fruit", 900), ("Dragon Fruit", 1200),
    ],
    "💎 SHARDS": [
        ("Yellow Shards (100)", 20), ("Orange Shards (100)", 30),
        ("Green Shards (100)", 45), ("Blue Shards (10)", 115),
        ("Prismatic Shards (1)", 250),
    ],
    "📈 MASTERY": [
        ("Mastery to 100 (without 2x)", 20), ("Mastery to 200 (without 2x)", 30),
        ("Mastery to 300 (without 2x)", 50), ("Mastery to 400 (without 2x)", 80),
        ("Mastery to 500 (without 2x)", 130), ("Mastery to 600 (without 2x)", 200),
        ("Mastery to 100 (with 2x)", 5), ("Mastery to 200 (with 2x)", 10),
        ("Mastery to 300 (with 2x)", 20), ("Mastery to 400 (with 2x)", 30),
        ("Mastery to 500 (with 2x)", 50), ("Mastery to 600 (with 2x)", 80),
    ],
    "🔫 GUN MASTERY": [
        ("Gun Mastery to 200 (without 2x)", 40),
        ("Gun Mastery to 300 (without 2x)", 80),
        ("Gun Mastery to 400 (without 2x)", 100),
        ("Gun Mastery to 500 (without 2x)", 200),
        ("Gun Mastery to 600 (without 2x)", 300),
        ("Gun Mastery to 200 (with 2x)", 30),
        ("Gun Mastery to 300 (with 2x)", 50),
        ("Gun Mastery to 400 (with 2x)", 70),
        ("Gun Mastery to 500 (with 2x)", 100),
        ("Gun Mastery to 600 (with 2x)", 150),
    ],
    "📊 LEVELS": [
        ("100 Levels", 10), ("200 Levels", 20), ("300 Levels", 30),
        ("500 Levels", 60), ("1000 Levels", 150), ("1500 Levels", 300),
        ("2000 Levels", 600), ("Max Level", 1200),
    ],
    "👑 BOSSES": [
        ("Darkbeard", 60), ("Indra", 60), ("Dough King", 60),
        ("Tyrant", 40), ("Cake Prince", 30), ("Soul Reaper", 60),
    ],
    "🎣 RODS": [
        ("Gold Rod", 60), ("Shark Rod", 100), ("Shell Rod", 600),
    ],
    "👑 ADMIN PANEL": [
        ("Admin Panel - Gravity", 500), ("Admin Panel - Lightning", 600),
        ("Admin Panel - Pain", 600), ("Admin Panel - Eagle", 150),
        ("Admin Panel - Control", 1200),
    ],
    "🏰 DUNGEONS": [
        ("Normal Dungeon (1-3)", 60), ("Normal Dungeon (4-6)", 80),
        ("Normal Dungeon (7-14)", 180),
        ("Hard Dungeon (1-2)", 80), ("Hard Dungeon (3-6)", 180),
        ("Hard Dungeon (7-14)", 250),
        ("Insane Dungeon (1-2)", 180), ("Insane Dungeon (3-6)", 250),
        ("Insane Dungeon (7-14)", 630),
    ],
    "🎒 ACCESSORIES": [
        ("Levi Shield", 1200), ("Kitsune Mask", 100), ("Kitsune Ribbon", 80),
        ("Dino Hood", 60), ("Bandana / Hunter's Cape (colour of choice)", 20),
        ("All Belts", 30), ("Black Belt", 80),
    ],
}
# Custom Titles and custom-price dungeon tiers are intentionally not listed as fixed-price items.
# Staff can add a custom item with $shopadditem "Name" price.


class NayoaShop(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = sqlite3.connect(DB_PATH)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                balance INTEGER NOT NULL DEFAULT 0,
                message_count INTEGER NOT NULL DEFAULT 0
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                item TEXT NOT NULL,
                price INTEGER NOT NULL,
                channel_id INTEGER,
                status TEXT NOT NULL DEFAULT 'open',
                claimed_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS custom_items (
                name TEXT PRIMARY KEY COLLATE NOCASE,
                price INTEGER NOT NULL
            )
        """)
        self.db.commit()

    def cog_unload(self):
        self.db.close()

    def get_user(self, user_id):
        self.db.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
        self.db.commit()
        return self.db.execute(
            "SELECT balance, message_count FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()

    def get_price(self, item_name):
        wanted = item_name.strip().casefold()
        for category, items in CATALOG.items():
            for name, price in items:
                if name.casefold() == wanted:
                    return name, price
        row = self.db.execute(
            "SELECT name, price FROM custom_items WHERE name = ? COLLATE NOCASE",
            (item_name.strip(),)
        ).fetchone()
        return row if row else None

    def is_staff(self, member):
        if member.guild_permissions.administrator or member.guild_permissions.manage_guild:
            return True
        role_id = self.get_staff_role_id(member.guild.id)
        return bool(role_id and discord.utils.get(member.roles, id=role_id))

    def get_staff_role_id(self, guild_id):
        row = self.db.execute(
            "SELECT value FROM settings WHERE guild_id = ? AND name = 'staff_role'",
            (guild_id,)
        ).fetchone() if self.db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='settings'"
        ).fetchone() else None
        return int(row[0]) if row else STAFF_ROLE_ID

    async def ensure_settings(self):
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                guild_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                value TEXT NOT NULL,
                PRIMARY KEY (guild_id, name)
            )
        """)
        self.db.commit()

    async def create_order_ticket(self, ctx, order_id, item, price):
        guild = ctx.guild
        await self.ensure_settings()
        category_id_row = self.db.execute(
            "SELECT value FROM settings WHERE guild_id = ? AND name = 'ticket_category'",
            (guild.id,)
        ).fetchone()
        category = guild.get_channel(int(category_id_row[0])) if category_id_row else None
        if not isinstance(category, discord.CategoryChannel):
            category = await guild.create_category("NAYOA SHOP TICKETS")
            self.db.execute(
                "INSERT OR REPLACE INTO settings (guild_id, name, value) VALUES (?, 'ticket_category', ?)",
                (guild.id, str(category.id))
            )
            self.db.commit()

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            ctx.author: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, read_message_history=True),
        }
        role_id = self.get_staff_role_id(guild.id)
        role = guild.get_role(role_id) if role_id else None
        if role:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)

        safe_name = re.sub(r"[^a-z0-9-]", "-", ctx.author.name.lower())[:18].strip("-") or "member"
        channel = await guild.create_text_channel(
            f"shop-{order_id}-{safe_name}", category=category, overwrites=overwrites,
            topic=f"NAYOA shop order #{order_id} | Buyer: {ctx.author.id}"
        )
        self.db.execute("UPDATE orders SET channel_id = ? WHERE id = ?", (channel.id, order_id))
        self.db.commit()

        embed = discord.Embed(
            title=f"🛒 NAYOA Shop Order #{order_id}",
            color=discord.Color.blue()
        )
        embed.add_field(name="Buyer", value=ctx.author.mention, inline=True)
        embed.add_field(name="Item", value=item, inline=True)
        embed.add_field(name="Price", value=f"{price:,} SEVICE", inline=True)
        embed.add_field(name="Status", value="Open — waiting for staff", inline=False)
        await channel.send(content=role.mention if role else None, embed=embed)
        await channel.send("Staff commands: `$claim` then `$complete`. The buyer can discuss delivery here.")
        return channel

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return
        balance, count = self.get_user(message.author.id)
        count += 1
        earned = 1 if count % 2 == 0 else 0
        self.db.execute(
            "UPDATE users SET balance = balance + ?, message_count = ? WHERE user_id = ?",
            (earned, count, message.author.id)
        )
        self.db.commit()

    @commands.command(name="shop")
    async def shop(self, ctx):
        """Show the full NAYOA 2.0 service catalogue."""
        embeds = []
        for category, items in CATALOG.items():
            lines = [f"**{name}** — `{price:,} SEVICE`" for name, price in items]
            # Split long categories safely under Discord's embed field limit.
            description = "\n".join(lines)
            embed = discord.Embed(
                title=f"NAYOA 2.0 SHOP | {category}",
                description=description,
                color=discord.Color.from_rgb(25, 55, 100)
            )
            embed.set_footer(text="1 SEVICE = 1M • Use $buy <exact item name>")
            embeds.append(embed)
        embeds.append(discord.Embed(
            title="Custom-price services",
            description=(
                "**Custom Titles** — price decided by staff.\n"
                "**Custom Dungeon quantities** — price decided by staff.\n\n"
                "Ask staff for a quote. Staff can add a quoted service with "
                "`$shopadditem \"Item Name\" price`."
            ),
            color=discord.Color.from_rgb(25, 55, 100)
        ))
        for start in range(0, len(embeds), 10):
            await ctx.send(embeds=embeds[start:start + 10])

    @commands.command(name="price")
    async def price(self, ctx, *, item_name: str = None):
        """Show all fixed prices, or look up one exact item."""
        if item_name:
            found = self.get_price(item_name.strip().strip('"').strip("'"))
            if not found:
                return await ctx.send(
                    "❌ Item not found. Use `$shop` to view the catalogue."
                )
            name, amount = found
            embed = discord.Embed(
                title="💰 NAYOA SHOP PRICE",
                description=f"**{name}**\nPrice: **{amount:,} SEVICE**",
                color=discord.Color.blue()
            )
            embed.set_footer(text="1 SEVICE = 1M")
            return await ctx.send(embed=embed)

        embeds = []
        for category, items in CATALOG.items():
            description = "\n".join(
                f"**{name}** — `{amount:,} SEVICE`"
                for name, amount in items
            )
            embed = discord.Embed(
                title=f"💰 {category}",
                description=description,
                color=discord.Color.from_rgb(25, 55, 100)
            )
            embed.set_footer(text="1 SEVICE = 1M • Use $buy <exact item name>")
            embeds.append(embed)

        custom_items = self.db.execute(
            "SELECT name, price FROM custom_items ORDER BY name COLLATE NOCASE"
        ).fetchall()
        if custom_items:
            description = "\n".join(
                f"**{name}** — `{amount:,} SEVICE`"
                for name, amount in custom_items
            )
            embeds.append(discord.Embed(
                title="🛍️ CUSTOM ITEMS",
                description=description[:4000],
                color=discord.Color.from_rgb(25, 55, 100)
            ))

        for start in range(0, len(embeds), 10):
            await ctx.send(embeds=embeds[start:start + 10])

    @commands.command(name="balance", aliases=["bal"])
    async def balance(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        amount, _ = self.get_user(member.id)
        await ctx.send(embed=discord.Embed(
            title=f"{member.display_name}'s balance",
            description=f"💰 **{amount:,} SEVICE**",
            color=discord.Color.blue()
        ))

    @commands.command(name="buy")
    async def buy(self, ctx, *, item_name: str):
        """Buy an item by its exact catalogue name. Put quotes around names if needed."""
        found = self.get_price(item_name.strip('"').strip("'"))
        if not found:
            return await ctx.send("I couldn't find that item. Use `$shop` and copy its exact name.")
        item, price = found
        balance, _ = self.get_user(ctx.author.id)
        if balance < price:
            return await ctx.send(
                f"Insufficient SEVICE. Price: **{price:,}**; your balance: **{balance:,}**."
            )
        # Debit and create order in one database transaction.
        try:
            self.db.execute("BEGIN IMMEDIATE")
            current = self.db.execute(
                "SELECT balance FROM users WHERE user_id = ?", (ctx.author.id,)
            ).fetchone()
            if not current or current[0] < price:
                self.db.rollback()
                return await ctx.send("Your balance changed; please try again.")
            self.db.execute(
                "UPDATE users SET balance = balance - ? WHERE user_id = ?",
                (price, ctx.author.id)
            )
            cursor = self.db.execute(
                "INSERT INTO orders (user_id, item, price) VALUES (?, ?, ?)",
                (ctx.author.id, item, price)
            )
            order_id = cursor.lastrowid
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        try:
            ticket = await self.create_order_ticket(ctx, order_id, item, price)
        except discord.Forbidden:
            self.db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (price, ctx.author.id))
            self.db.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (order_id,))
            self.db.commit()
            return await ctx.send("I couldn't create a private ticket. Check my Manage Channels permission. Your SEVICE was refunded.")
        except discord.HTTPException:
            self.db.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (price, ctx.author.id))
            self.db.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (order_id,))
            self.db.commit()
            return await ctx.send("Ticket creation failed. Your SEVICE was refunded.")
        await ctx.send(f"Purchase created! Order **#{order_id}**: {ticket.mention}. Your remaining balance is **{balance - price:,} SEVICE**.")

    @commands.command(name="inventory")
    async def inventory(self, ctx):
        rows = self.db.execute(
            "SELECT id, item, price, status FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 15",
            (ctx.author.id,)
        ).fetchall()
        if not rows:
            return await ctx.send("You don't have any shop orders yet.")
        lines = [f"`#{oid}` **{item}** — {price:,} SEVICE — *{status}*" for oid, item, price, status in rows]
        await ctx.send(embed=discord.Embed(
            title=f"{ctx.author.display_name}'s orders",
            description="\n".join(lines),
            color=discord.Color.blue()
        ))

    @commands.command(name="say")
    async def say(self, ctx, channel: discord.TextChannel, *, message: str):
        """Owner-only: send a message through the bot in a chosen channel."""
        if ctx.author.id != OWNER_ID:
            return await ctx.send("❌ This command is owner-only.")

        try:
            await channel.send(message, allowed_mentions=discord.AllowedMentions.none())
        except discord.Forbidden:
            return await ctx.send("❌ I don't have permission to send messages in that channel.")
        except discord.HTTPException:
            return await ctx.send("❌ Discord couldn't send that message. Try again.")

        await ctx.send(f"✅ Message sent to {channel.mention}.")

    @commands.command(name="shopstaff")
    @commands.has_guild_permissions(manage_guild=True)
    async def shopstaff(self, ctx, role: discord.Role):
        await self.ensure_settings()
        self.db.execute(
            "INSERT OR REPLACE INTO settings (guild_id, name, value) VALUES (?, 'staff_role', ?)",
            (ctx.guild.id, str(role.id))
        )
        self.db.commit()
        await ctx.send(f"Shop staff role set to {role.mention}.")

    @commands.command(name="shopadditem")
    @commands.has_guild_permissions(manage_guild=True)
    async def shopadditem(self, ctx, price: int, *, item_name: str):
        if price <= 0:
            return await ctx.send("Price must be greater than zero.")
        self.db.execute(
            "INSERT OR REPLACE INTO custom_items (name, price) VALUES (?, ?)",
            (item_name.strip(), price)
        )
        self.db.commit()
        await ctx.send(f"Added **{item_name}** for **{price:,} SEVICE**.")

    @commands.command(name="shopremoveitem")
    @commands.has_guild_permissions(manage_guild=True)
    async def shopremoveitem(self, ctx, *, item_name: str):
        cur = self.db.execute("DELETE FROM custom_items WHERE name = ? COLLATE NOCASE", (item_name.strip(),))
        self.db.commit()
        await ctx.send("Custom item removed." if cur.rowcount else "That custom item wasn't found.")

    @commands.command(name="claim")
    async def claim(self, ctx):
        if not self.is_staff(ctx.author):
            return await ctx.send("Only configured shop staff can claim orders.")
        row = self.db.execute(
            "SELECT id, user_id, item, price, status FROM orders WHERE channel_id = ?",
            (ctx.channel.id,)
        ).fetchone()
        if not row:
            return await ctx.send("This channel isn't a shop order ticket.")
        order_id, user_id, item, price, status = row
        if status != "open":
            return await ctx.send(f"This order is already **{status}**.")
        self.db.execute(
            "UPDATE orders SET status = 'claimed', claimed_by = ? WHERE id = ?",
            (ctx.author.id, order_id)
        )
        self.db.commit()
        await ctx.send(f"Order **#{order_id}** claimed by {ctx.author.mention}.")

    @commands.command(name="complete")
    async def complete(self, ctx):
        if not self.is_staff(ctx.author):
            return await ctx.send("Only configured shop staff can complete orders.")
        row = self.db.execute(
            "SELECT id, status FROM orders WHERE channel_id = ?", (ctx.channel.id,)
        ).fetchone()
        if not row:
            return await ctx.send("This channel isn't a shop order ticket.")
        order_id, status = row
        if status not in ("open", "claimed"):
            return await ctx.send(f"This order is already **{status}**.")
        self.db.execute("UPDATE orders SET status = 'completed' WHERE id = ?")
        async def setup(bot):
    await bot.add_cog(NayoaShop(bot))
