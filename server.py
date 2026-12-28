
import os
import asyncio
import discord
from discord.ext import commands
from aiohttp import web

TOKEN = os.environ.get("DISCORD_BOT_TOKEN")
PORT = int(os.environ.get("PORT", 10000))

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

settings = {}


class TimeModal(discord.ui.Modal, title="Notification Settings"):
    minutes = discord.ui.TextInput(
        label="Interval (1-60 minutes)",
        placeholder="Example: 5",
        min_length=1,
        max_length=2
    )

    async def on_submit(self, interaction: discord.Interaction):
        try:
            minutes = int(self.minutes.value)
            if not 1 <= minutes <= 60:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(
                "Enter a number between 1 and 60.",
                ephemeral=True
            )
            return

        settings[interaction.channel_id] = {
            "minutes": minutes,
            "next": asyncio.get_running_loop().time() + minutes * 60
        }

        await interaction.response.send_message(
            f"Great! We'll ping you every {minutes} minutes "
            "to let you know!\n\n@everyone",
            allowed_mentions=discord.AllowedMentions(everyone=True)
        )


class NotificationView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Every snap",
        style=discord.ButtonStyle.primary
    )
    async def every_snap(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_message(
            "Great! Every snap notifications selected!"
        )

    @discord.ui.button(
        label="Set time",
        style=discord.ButtonStyle.success
    )
    async def set_time(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.send_modal(TimeModal())


@bot.command(name="setup")
async def setup(ctx):
    await ctx.send("Webhook saved!")

    await ctx.send(
        "Hi! I'm here to inform you about the process!\n"
        "Let's just set up your notification real quick."
    )

    await ctx.send(
        "When do you want to be notified?",
        view=NotificationView()
    )


async def notification_loop():
    await bot.wait_until_ready()

    while not bot.is_closed():
        now = asyncio.get_running_loop().time()

        for channel_id, data in list(settings.items()):
            if now >= data["next"]:
                channel = bot.get_channel(channel_id)

                if channel:
                    await channel.send(
                        f"Great! We'll ping you every "
                        f"{data['minutes']} minutes to let you know!\n\n"
                        "@everyone",
                        allowed_mentions=discord.AllowedMentions(everyone=True)
                    )

                data["next"] = now + data["minutes"] * 60

        await asyncio.sleep(10)


async def health(request):
    return web.json_response({
        "status": "Snap Booster is running"
    })


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_BOT_TOKEN is missing")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/wake", health)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()

    asyncio.create_task(notification_loop())

    await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
