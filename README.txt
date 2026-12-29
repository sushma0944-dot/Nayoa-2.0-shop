NAYOA 2.0 SHOP BOT

Files:
- main.py: starts the separate Discord bot
- shop.py: shop catalogue, SEVICE balances, purchases and tickets
- requirements.txt: Python dependency

Run:
1. Install requirements: pip install -r requirements.txt
2. Set environment variable DISCORD_TOKEN to the NEW shop bot token.
3. Start: python main.py

Important:
- Enable Message Content Intent in Discord Developer Portal > Bot.
- Give the bot View Channels, Send Messages, Embed Links, Read Message History,
  and Manage Channels permissions.
- Set a staff role in your server with: $shopstaff @Role
- Keep the SQLite database file on persistent storage. If the host wipes files
  on restart, balances and orders will be lost.
- The bot awards 1 SEVICE per every 2 messages from each member.
- 1 SEVICE = 1M.
- $shop shows the catalogue; $buy requires the exact item name.
- Fixed-price custom titles and custom dungeon tiers need staff to quote and
  add them using $shopadditem <price> <item name>.
