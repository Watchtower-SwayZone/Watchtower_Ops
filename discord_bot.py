import os
import sys
import asyncio
import logging
import signal
import getpass
import aiohttp
import discord
from discord.ext import commands
from datetime import datetime

# ==========================================
# 0. LOGGING SETUP
# ==========================================
log_dir = "/var/log/discord-bot"
os.makedirs(log_dir, exist_ok=True)

log_format = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
log_file = os.path.join(log_dir, f"discord_bot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")

# File handler
file_handler = logging.FileHandler(log_file)
file_handler.setFormatter(logging.Formatter(log_format))

# Console handler
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(log_format))

# Root logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(file_handler)
logger.addHandler(console_handler)

logger.info("=" * 60)
logger.info("Discord C2 Bot Starting")
logger.info("=" * 60)
logger.info(f"Logs saved to: {log_file}")

# ==========================================
# 1. TWO-TIER AUTHENTICATION (Discord Token)
# ==========================================
DISCORD_TOKEN = os.environ.get("DISCORD_BOT_TOKEN") or os.environ.get("DISCORD_TOKEN")
if not DISCORD_TOKEN:
    logger.critical("DISCORD_BOT_TOKEN or DISCORD_TOKEN not found in environment variables.")
    logger.critical("Container will not start without a valid token.")
    sys.exit(1)

logger.info("Discord token loaded from environment.")

# ==========================================
# 2. BRIDGE CONFIGURATION
# ==========================================
BRIDGE_URL = os.environ.get("BRIDGE_URL", "http://127.0.0.1:8001/rpc")
BRIDGE_TIMEOUT = int(os.environ.get("BRIDGE_TIMEOUT", "10"))
BRIDGE_RETRIES = int(os.environ.get("BRIDGE_RETRIES", "3"))

logger.info(f"Bridge URL: {BRIDGE_URL}")
logger.info(f"Bridge Timeout: {BRIDGE_TIMEOUT}s, Retries: {BRIDGE_RETRIES}")

# ==========================================
# 3. DISCORD CLIENT INITIALIZATION
# ==========================================
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Track shutdown state
shutdown_event = asyncio.Event()
reconnect_count = 0

# ==========================================
# 4. RPC BRIDGE COMMUNICATION
# ==========================================
async def send_rpc_command(command: str) -> str:
    """Dispatches command to local MCP Boundary Listener via JSON-RPC with retries."""
    payload = {
        "jsonrpc": "2.0",
        "method": "execute_command",
        "params": {"command": command},
        "id": 100
    }
    
    for attempt in range(BRIDGE_RETRIES):
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(BRIDGE_URL, json=payload, timeout=BRIDGE_TIMEOUT) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        result = data.get("result", "Error: No result key in RPC response.")
                        logger.info(f"RPC Command executed: {command[:50]}...")
                        return result
                    else:
                        logger.warning(f"RPC Bridge returned HTTP {resp.status}")
                        return f"Error: Bridge returned HTTP status {resp.status}"
            except asyncio.TimeoutError:
                logger.warning(f"RPC timeout (attempt {attempt + 1}/{BRIDGE_RETRIES})")
                if attempt < BRIDGE_RETRIES - 1:
                    await asyncio.sleep(1)
                    continue
                return f"Error: Bridge timeout after {BRIDGE_RETRIES} retries."
            except Exception as e:
                logger.warning(f"RPC connection error (attempt {attempt + 1}/{BRIDGE_RETRIES}): {e}")
                if attempt < BRIDGE_RETRIES - 1:
                    await asyncio.sleep(1)
                    continue
                return f"Error connecting to MCP Bridge at {BRIDGE_URL}: {e}"
    
    return "Error: All bridge connection attempts failed."

# ==========================================
# 5. DISCORD EVENT HANDLERS
# ==========================================
@bot.event
async def on_ready():
    global reconnect_count
    logger.info(f"[+] Discord C2 Bot online as {bot.user}")
    logger.info(f"[+] Bridge URL: {BRIDGE_URL}")
    logger.info(f"[+] Ready to receive commands.")
    logger.info(f"[+] Reconnection count: {reconnect_count}")
    reconnect_count += 1

@bot.event
async def on_disconnect():
    logger.warning("[!] Disconnected from Discord. Attempting to reconnect...")

@bot.event
async def on_error(event, *args, **kwargs):
    """Log errors without crashing the bot."""
    logger.error(f"Error in {event}: ", exc_info=True)

# ==========================================
# 6. BOT COMMANDS
# ==========================================
@bot.command(name="exec")
async def exec_command(ctx, *, command: str):
    """Executes an authorized shell command via the local bridge."""
    logger.info(f"Command received from {ctx.author}: {command[:100]}...")
    await ctx.send(f"[*] Dispatched to OptiPlex host: `{command}`...")
    
    result = await send_rpc_command(command)
    
    # Discord message length safety split (2000 char limit)
    if len(result) > 1900:
        result = result[:1900] + "\n[Output truncated...]"
        logger.warning(f"Command output truncated (original length: {len(result)} chars)")
        
    await ctx.send(f"```ansi\n{result}\n```")
    logger.info(f"Command result sent to {ctx.author}.")

@bot.command(name="status")
async def status_command(ctx):
    """Returns bot status."""
    await ctx.send(f"[+] Bot online and ready. Bridge: {BRIDGE_URL}")
    logger.info(f"Status command from {ctx.author}.")

# ==========================================
# 7. GRACEFUL SHUTDOWN HANDLERS
# ==========================================
def signal_handler(signum, frame):
    """Handle SIGTERM and SIGINT signals gracefully."""
    logger.info(f"[!] Received signal {signum}. Shutting down gracefully...")
    asyncio.create_task(shutdown_bot())

async def shutdown_bot():
    """Graceful bot shutdown."""
    try:
        logger.info("Closing Discord connection...")
        await bot.close()
        shutdown_event.set()
    except Exception as e:
        logger.error(f"Error during shutdown: {e}", exc_info=True)
        sys.exit(1)

# ==========================================
# 8. MAIN EXECUTION
# ==========================================
if __name__ == "__main__":
    # Register signal handlers
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        logger.info("Starting Discord bot event loop...")
        bot.run(DISCORD_TOKEN)
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        logger.info("Discord bot process terminated.")
