import os
import re
import sqlite3
from datetime import timedelta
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

PRICE_CHART = "## 🏆 TITLES\n• All fruit awakening prices — 20M (must have the fruits)\n• Custom Titles — Custom Price Depending on Title\n• Raging Demon — 300M\n\n## 🍇 FRUIT SKILL TREE\n• Sand Fruit — 90M\n• Spider Fruit — 120M\n• Quake Fruit — 140M\n• Magma Fruit — 120M\n• Phoenix Fruit — 160M\n• Buddha Fruit — 170M\n• Gravity Fruit — 200M\n• Lightning Fruit — 220M\n• Control Fruit — 290M\n• Dough Fruit — 270M\n• Flame Fruit — 450M\n• Ice Fruit — 500M\n• Dark Fruit — 520M\n• Light Fruit — 550M\n• Eagle Fruit — 550M\n• Pain Fruit — 600M\n• Venom Fruit — 900M\n• Dragon Fruit — 1.2B\n\n## 💎 SHARDS\n• Yellow Shards — 20M (per 100)\n• Orange Shards — 30M (per 100)\n• Green Shards — 45M (per 100)\n• Blue Shards — 115M (per 10)\n• Prismatic Shards — 250M (per 1)\n\n## 📈 MASTERY\n**Without 2x Mastery**\n• Till 100 Mastery — 20M\n• Till 200 Mastery — 30M\n• Till 300 Mastery — 50M\n• Till 400 Mastery — 80M\n• Till 500 Mastery — 130M\n• Till 600 Mastery — 200M\n\n**With 2x Mastery**\n• Till 100 Mastery — 5M\n• Till 200 Mastery — 10M\n• Till 300 Mastery — 20M\n• Till 400 Mastery — 30M\n• Till 500 Mastery — 50M\n• Till 600 Mastery — 80M\n\n## 🔫 GUN MASTERY\n**Without 2x Mastery**\n• Till 200 Mastery — 40M\n• Till 300 Mastery — 80M\n• Till 400 Mastery — 100M\n• Till 500 Mastery — 200M\n• Till 600 Mastery — 300M\n\n**With 2x Mastery**\n• Till 200 Mastery — 30M\n• Till 300 Mastery — 50M\n• Till 400 Mastery — 70M\n• Till 500 Mastery — 100M\n• Till 600 Mastery — 150M\n\n## 📊 LEVELS\n• 100 Levels — 10M\n• 200 Levels — 20M\n• 300 Levels — 30M\n• 500 Levels — 60M\n• 1000 Levels — 150M\n• 1500 Levels — 300M\n• 2000 Levels — 600M\n• Max Level — 1.2B\n\n## 👑 BOSSES\n• Darkbeard — 60M\n• Indra — 60M\n• Dough King — 60M\n• Tyrant — 40M\n• Cake Prince — 30M\n• Soul Reaper — 60M\n\n## 🎣 RODS\n• Gold Rod — 60M\n• Shark Rod — 100M\n• Shell Rod — 600M\n\n## 👑 ADMIN PANEL\n• Gravity — 500M\n• Lightning — 600M\n• Pain — 600M\n• Eagle — 150M\n• Control — 1.2B\n\n## 🏰 DUNGEONS\n**Normal**\n• 1–3 Dungeons — 60M\n• 4–6 Dungeons — 80M\n• 7–14 Dungeons — 180M\n• 15–25 Dungeons — 630M\n• 26+ Dungeons — Custom Price\n\n**Hard**\n• 1–2 Dungeons — 80M\n• 3–6 Dungeons — 180M\n• 7–14 Dungeons — 250M\n• 15+ Dungeons — Custom Price\n\n**Insane**\n• 1–2 Dungeons — 180M\n• 3–6 Dungeons — 250M\n• 7–14 Dungeons — 630M\n• 15+ Dungeons — Custom Price\n\n## 🎒 ACCESSORIES\n• Levi Shield — 1.2B\n• Kitsune Mask — 100M\n• Kitsune Ribbon — 80M\n• Dino Hood — 60M\n• Bandana / Hunter's Cape (Colour of Choice) — 20M\n• All belts — 30M\n• Black Belt — 80M\n\n## 📦 ORDER RAIDS\n• 1 Raid — 10M\n• 2 Raids — 20M\n• 3–5 Raids — 60M\n• 6–8 Raids — 120M\n• 8–10 Raids — 150M\n• 10+ Raids — Custom Price\n\n## 🌊 SEA EVENTS\n• Mirage Island — 60M\n• Mirage + Blue Gear — 100M\n• Prehistoric Island (Without Carry) — 30M per island\n• Prehistoric Island (With Carry) — 60M per island\n• Leviathan (To Tiki) — 300M\n• Leviathan (To Hydra) — 350M\n• Kitsune Shrine — 30M per island\n\n## 💰 BELI\n**Without 2x Money Gamepass**\n• 5M Beli — 10M\n• 10M Beli — 30M\n• 15M Beli — 60M\n• 25M Beli — 120M\n• 35M Beli — 200M\n• 50M Beli — 600M\n\n**With 2x Money Gamepass**\n• 10M Beli — 10M\n• 15M Beli — 20M\n• 25M Beli — 40M\n• 35M Beli — 70M\n• 50M Beli — 150M\n\n## 🔫 GUNS\n**Without Materials**\n• Soul Guitar — 100M\n• Dragon Storm — 120M\n\n**With Materials**\n• Soul Guitar — 30M\n• Dragon Storm — Custom Depending on Belt Progress\n• Skull Guitar (From Start, No Level Grinding) — 60M\n\n## ⚔️ SWORDS\n• Yama — 30M\n• Tushita — 40M\n• TTK Swords — 30M (each sword)\n• TTK Full (From Start) — 170M\n• Shark Anchor (No Materials) — 150M\n• Dragon Heart — 60M\n• Fox Lamp — 600M\n• CDK — Custom According to Progress\n• Tushita Scrolls — 10M (each trial)\n• Yama Scrolls — 30M (each trial)\n• Darkblade V3 — 600M\n• Hollow Scythe — 40M per boss\n• Dark Dagger — 600M\n\n## 🥋 FIGHTING STYLES\n• Sanguine Art — 600M\n• Godhuman — 600M\n• Dragon Talon (From Start) — 90M\n• Electric Claw (From Start) — 60M\n• Death Step (From Start) — 60M\n\n## 🌀 HAKI SERVICES\n**Rare Haki**\n• Any Rare Colour — 10M\n• Every Rare Colour — 25M\n\n**Legendary Haki**\n• Pure Red — 25M\n• Snow White — 25M\n\n**Mythical Haki**\n• Rainbow Saviour — 15M\n• Kitsune — 120M\n\n## 🍓 BERRY SERVICES\n• Any 5 Berries — 15M\n\n# 𖣘 EMBERCORE — OFFICIAL PRICE LIST\n\n## ⚔️ TRIALS\n*Draco Race Not Included*\n• 1 Trial — 20M\n• 2 Trials — 30M\n• 3 Trials — 50M\n• 4 Trials — 80M\n**Training Charges:** Not included.\n• Regular Training — 20M\n\n## 📦 TRIAL PACKAGES\n• Max Package — 150M (No Training Included)\n• Max Race Package — 190M (Includes Training & Raids)\n\n## 🐉 DRACO TRIALS\n• 1 Trial — 100M\n• 2 Trials — 200M\n• 3 Trials — 300M\n• 4 Trials — 400M\n**Training Charges:** Not included.\n• Regular Training — 20M\n\n## 📦 DRACO TRIAL PACKAGES\n• Max Package — 470M (No Training Included)\n• Max Race Package — 540M (Includes Training & Raids)\n\n## ⚙️ DRACO UPGRADES\n• 1st Upgrade — 5M\n• 2nd Upgrade — 10M (From Starting)\n• 3rd Upgrade — 20M (From Starting)\n• 4th Upgrade — 40M (From Starting)\n• 5th Upgrade — 60M (From Starting)\n\n## 🐲 DRACO RACE\n• V1 (From Start) — 250M (Custom Depending on Belt Progress)\n• V2 — 20M\n• V3 — 30M\n• V4 (From Start) — 600M\n\n## 🧬 RACES\n**V1**\n• Cyborg — 100M\n• Ghoul — 100M\n\n**V2**\n• Every Race — 20M\n\n**V3**\n• Every Race — 10M\n• Ghoul V3 — 30M\n\n## 🔥 RAIDS\n• 1–5 Raids — 5M\n• 6–10 Raids — 10M\n• 11–13 Raids — 15M\n• 14–18 Raids — 20M\n• 19–27 Raids — 30M\n• 28–36 Raids — 60M\n• 37+ Raids — Custom Price\n⚠️ All Buddha Raid services include a 20% price increase on any raid package.\n\n## ⚡ ADVANCE RAIDS\n• 1–2 Raids — 10M\n• 3–4 Raids — 15M\n• 5 Raids — 20M\n• 6–7 Raids — 30M\n• 8–9 Raids — 60M\n• 10+ Raids — Custom Price\n\n**Currency:** 1 SEVICE = 1M.\n"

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
        self.db.execute("UPDATE orders SET status = 'completed' WHERE id = ?", (order_id,))
        self.db.commit()
        await ctx.send(f"Order **#{order_id}** marked completed. This ticket can now be closed by staff.")

    @commands.command(name="close")
    async def close(self, ctx):
        if not self.is_staff(ctx.author):
            return await ctx.send("Only configured shop staff can close shop tickets.")
        row = self.db.execute(
            "SELECT id, status FROM orders WHERE channel_id = ?", (ctx.channel.id,)
        ).fetchone()
        if not row:
            return await ctx.send("This channel isn't a shop order ticket.")
        order_id, _ = row
        self.db.execute("UPDATE orders SET status = 'closed' WHERE id = ?", (order_id,))
        self.db.commit()
        await ctx.send("Closing this ticket in a few seconds.")
        await asyncio.sleep(5)
        await ctx.channel.delete(reason=f"Shop order #{order_id} closed by {ctx.author}")


    @commands.command(name="price")
    async def price(self, ctx):
        """Display the complete official price chart."""
        chart = PRICE_CHART
        sections = chart.split("\n\n")
        pages = []
        current = ""
        for section in sections:
            candidate = section if not current else current + "\n\n" + section
            if len(candidate) > 3900:
                if current:
                    pages.append(current)
                current = section
            else:
                current = candidate
        if current:
            pages.append(current)

        for index, page in enumerate(pages, start=1):
            embed = discord.Embed(
                title=f"🛒 NAYOA 2.0 — OFFICIAL PRICE LIST ({index}/{len(pages)})",
                description=page,
                color=discord.Color.from_rgb(25, 55, 100)
            )
            embed.set_footer(text="1 SEVICE = 1M • Prices are shown as provided")
            await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(NayoaShop(bot))
