import os
import discord
import asyncio
import getpass

TOKEN = os.environ.get("DISCORD_TOKEN")
if not TOKEN:
    TOKEN = getpass.getpass("[*] Tier 2 Runtime Prompt - Enter Discord Bot Token: ")

CHANNEL_NAME = "swayzone-telemetry"

intents = discord.Intents.default()
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f"[+] Connected to gateway as {client.user}")
    target_channel = None
    for guild in client.guilds:
        channel = discord.utils.get(guild.text_channels, name=CHANNEL_NAME)
        if channel:
            target_channel = channel
            break
            
    if target_channel:
        summary = (
            "**[SWAYZONE TELEMETRY DISPATCH: SESSION SUMMARY]**\n\n"
            "- **Layer 7 Socket Resolution:** Resolved Invoke-RestMethod connection receive crash by decoupling outbound C2 client from inbound HTTP server.\n"
            "- **Tri-Node Topology Deployed:** swayzone_api_listener (FastAPI JSON-RPC on :8001), swayzone_c2_isolated (Discord Bot), swayzone_streamlit_dashboard (UI on :8501).\n"
            "- **Protocol Compliance:** Enforced strict JSON-RPC 2.0 specs, standardized error codes (-32600, -32601, -32603), and fixed FastAPI scope variables (req_id).\n"
            "- **Environment Flush:** Cleared Winsock bindings, purged Kali Linux proxy states, and updated WSL config for Mirrored Networking (hostAddressLoopback).\n"
            "- **Verification Status:** Health and execute_command route validated successfully via local loopback."
        )
        await target_channel.send(summary)
        print(f"[+] Telemetry summary successfully pushed to #{CHANNEL_NAME}")
    else:
        print(f"[-] Error: Channel #{CHANNEL_NAME} not found across connected guilds.")
    await client.close()

if __name__ == "__main__":
    if not TOKEN:
        print("[-] Error: No token provided.")
    else:
        asyncio.run(client.start(TOKEN))