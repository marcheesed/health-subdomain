import asyncio
import os
import threading
import time

import discord
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

# Load environment variables
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

MY_USER_ID = int(os.getenv("MY_USER_ID"))  # e.g., '123456789012345678'


app = Flask(__name__)

# Power status dictionary
power_status = {
    "status": "POWER STABLE",
    "reason": "NORMAL OPERATION",
    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    "username": "MARCHEESED",
    "firewall": "ACTIVE",
    "discord_bot": "ONLINE",
}

# Set up intents
intents = discord.Intents.default()
client = discord.Client(intents=intents)


def send_dm(message):
    # Use the event loop to run fetch_user
    async def fetch_and_send():
        try:
            user = await client.fetch_user(MY_USER_ID)
            await user.send(message)
        except Exception as e:
            print(f"failed to send DM: {e}")

    asyncio.run_coroutine_threadsafe(fetch_and_send(), discord_loop)


# Send a message when bot is ready
@client.event
async def on_ready():
    power_status["discord_bot"] = "ONLINE"
    print(f"logged in as {client.user}")
    channel = client.get_channel(CHANNEL_ID)
    # if channel:
    # await channel.send("bot has started and is monitoring power status!")


async def send_discord_message(message):
    await client.wait_until_ready()
    channel = client.get_channel(CHANNEL_ID)
    if channel:
        await channel.send(message)


def run_discord_bot():
    """start the discord client in a dedicated thread with its own event loop."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    # Save the loop so you can use it elsewhere
    global discord_loop
    discord_loop = loop
    loop.run_until_complete(client.start(TOKEN))


def get_formatted_date():
    # Get current time
    current_time = time.localtime()
    day = current_time.tm_mday
    month = time.strftime("%B", current_time)
    year = current_time.tm_year

    # Determine suffix for day
    if 11 <= day <= 13:
        suffix = "th"
    else:
        last_digit = day % 10
        if last_digit == 1:
            suffix = "st"
        elif last_digit == 2:
            suffix = "nd"
        elif last_digit == 3:
            suffix = "rd"
        else:
            suffix = "th"

    # Format date string
    formatted_date = f"{day}{suffix} {month} {year}"
    return formatted_date


# Define at the global scope
outage_notified = False


def monitor_power():
    global power_status, outage_notified
    while True:
        outage_detected = False  # For testing, always False or True as needed

        # Use the formatted date
        current_date_str = get_formatted_date()

        if outage_detected:
            # Update status
            power_status["status"] = "POWER FAILURE"
            power_status["reason"] = "ERROR"
            power_status["timestamp"] = current_date_str

            # Send DM notification only if not already sent
            if not outage_notified:
                message = f"<@{MY_USER_ID}> your power went out on the host machine at {current_date_str}! you have 10 minutes before people start noticing. work fast!"
                send_dm(message)  # Send DM to you
                outage_notified = True
        else:
            # Power is stable
            if outage_notified:
                # Send recovery DM
                message = f"<@{MY_USER_ID}>, congratulations!! you restored your power at {current_date_str}!"
                send_dm(message)
                outage_notified = False

            # Update status
            power_status["status"] = "POWER STABLE"
            power_status["reason"] = "NORMAL OPERATION"
            power_status["timestamp"] = current_date_str

        time.sleep(60)


@app.route("/")
def index():
    return render_template("index.html", status=power_status)


@app.route("/api/status")
def get_status():
    return jsonify(power_status)


@client.event
async def on_disconnect():
    # Update status to offline
    power_status["discord_bot"] = "OFFLINE :("


if __name__ == "__main__":
    discord_thread = threading.Thread(target=run_discord_bot, daemon=True)
    discord_thread.start()
    while "discord_loop" not in globals():
        time.sleep(0.1)
    threading.Thread(target=monitor_power, daemon=True).start()
    app.run(host="0.0.0.0", port=5010)
