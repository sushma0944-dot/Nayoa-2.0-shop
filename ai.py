
import os
import discord
from discord.ext import commands
from openai import AsyncOpenAI

class NAYOAAI(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.client = AsyncOpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
        self.history = {}

    @commands.command(name="ai")
    async def ai(self, ctx, *, prompt=None):
        if prompt and prompt.lower() == "reset":
            self.history.pop(ctx.author.id, None)
            return await ctx.send("🧠 Your AI conversation has been reset.")

        if not prompt:
            return await ctx.send("Usage: `$ai hello` or `$ai reset`")

        if not os.getenv("OPENAI_API_KEY"):
            return await ctx.send("⚠️ AI API key is not configured.")

        user_id = ctx.author.id
        messages = self.history.get(user_id, [])

        messages.append({
            "role": "user",
            "content": prompt[:2000]
        })

        messages = messages[-12:]

        try:
            async with ctx.typing():
                response = await self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are NAYOA AI, a helpful Discord assistant. "
                                "Be friendly, concise and respectful."
                            )
                        },
                        *messages
                    ],
                    max_tokens=500
                )

            answer = response.choices[0].message.content

            if not answer:
                return await ctx.send("The AI returned an empty response.")

            self.history[user_id] = messages + [{
                "role": "assistant",
                "content": answer
            }]

            await ctx.send(answer[:2000])

        except Exception as error:
            print("NAYOA AI error:", error)
            await ctx.send("⚠️ NAYOA AI encountered an error.")

async def setup(bot):
    await bot.add_cog(NAYOAAI(bot))
