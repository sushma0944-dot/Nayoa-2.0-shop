
import os
import discord
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="NAYOA ULTRA API")

BOT_TOKEN = os.getenv("DISCORD_TOKEN")

class Setting(BaseModel):
    guild_id: int
    name: str
    value: bool

settings = {}

@app.get("/")
async def home():
    return {"status": "online", "bot": "NAYOA ULTRA"}

@app.get("/settings/{guild_id}")
async def get_settings(guild_id: int):
    return settings.get(str(guild_id), {})

@app.post("/settings")
async def save_settings(data: Setting):
    guild = str(data.guild_id)
    settings.setdefault(guild, {})
    settings[guild][data.name] = data.value
    return {"success": True, "settings": settings[guild]}
