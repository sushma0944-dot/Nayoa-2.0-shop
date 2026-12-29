
import random
import discord
from discord.ext import commands


class Fun(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="8ball")
    async def eightball(self, ctx, *, question: str):
        answers = [
            "Yes! 🎉",
            "Definitely!",
            "Maybe...",
            "Ask again later.",
            "Nope!",
            "Absolutely not.",
            "The future is unclear."
        ]
        await ctx.send(
            f"🎱 **Question:** {question}\n"
            f"**Answer:** {random.choice(answers)}"
        )

    @commands.command()
    async def coinflip(self, ctx):
        await ctx.send(
            f"🪙 It's **{random.choice(['Heads', 'Tails'])}**!"
        )

    @commands.command()
    async def roll(self, ctx):
        await ctx.send(f"🎲 You rolled **{random.randint(1, 6)}**!")

    @commands.command()
    async def joke(self, ctx):
        jokes = [
            "Why did the computer get cold? It left its Windows open. 😂",
            "Why was the math book sad? It had too many problems. 🥀",
            "What do you call a fake noodle? An impasta! 🍝",
            "Why did the developer go broke? Because he used up all his cache!"
        ]
        await ctx.send(random.choice(jokes))

    @commands.command()
    async def rps(self, ctx, choice: str):
        choice = choice.lower()
        choices = ["rock", "paper", "scissors"]

        if choice not in choices:
            return await ctx.send("Use: `$rps rock`, `$rps paper`, or `$rps scissors`.")

        bot_choice = random.choice(choices)

        if choice == bot_choice:
            result = "It's a draw! 🤝"
        elif (
            (choice == "rock" and bot_choice == "scissors") or
            (choice == "paper" and bot_choice == "rock") or
            (choice == "scissors" and bot_choice == "paper")
        ):
            result = "You win! 🏆"
        else:
            result = "I win! 😎"

        await ctx.send(
            f"🕹️ You: **{choice}**\n"
            f"🤖 Bot: **{bot_choice}**\n"
            f"**{result}**"
        )

    @commands.command()
    async def ship(self, ctx, user1: discord.Member, user2: discord.Member):
        score = random.randint(0, 100)
        await ctx.send(
            f"💞 **Compatibility Calculator**\n"
            f"{user1.mention} + {user2.mention}\n"
            f"❤️ Compatibility: **{score}%**"
        )

    @commands.command()
    async def funhelp(self, ctx):
        await ctx.send(
            "**🎉 NAYOA FUN COMMANDS**\n"
            "`$8ball question`\n"
            "`$coinflip`\n"
            "`$roll`\n"
            "`$joke`\n"
            "`$rps rock/paper/scissors`\n"
            "`$ship @user @user`"
        )


async def setup(bot):
    await bot.add_cog(Fun(bot))
