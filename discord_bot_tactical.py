import discord
from discord.ext import commands
import os
import json
import asyncio
import aiohttp
from pathlib import Path

# --- CORE INITIALIZATION ---
DISCORD_TOKEN = os.environ.get("DISCORD_BOT_TOKEN")
if not DISCORD_TOKEN:
    import getpass
    DISCORD_TOKEN = getpass.getpass("[?][SECURE PROMPT] Enter your Discord Bot Token: ")

DOSSIER_PATH = Path("D:/Watchtower_Ops/Dossiers")
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"[+] Watchtower TACTICAL Bot online as {bot.user}")
    print("[*] Nmap and Sherlock correlation modules loaded.")

# --- EXISTING MODULES (Summarized for brevity, keep your existing logic for these) ---
@bot.command(name="status")
async def system_status(ctx):
    embed = discord.Embed(title="🛡️ Watchtower C2 System Status", color=discord.Color.green())
    embed.add_field(name="Host OS", value="OptiPlex 3050 (x64)", inline=True)
    embed.add_field(name="Ollama Engine", value="ONLINE", inline=True)
    await ctx.send(embed=embed)

@bot.command(name="list")
async def list_dossiers(ctx):
    files = [f.stem for f in DOSSIER_PATH.glob("*.json")]
    await ctx.send(f"📁 **Available Dossiers:** {', '.join(files) if files else 'None'}")

# --- NEW TACTICAL MODULE: NMAP ---
@bot.command(name="nmap")
async def run_nmap(ctx, target: str):
    """Executes a fast Nmap scan against a target IP/Domain."""
    await ctx.send(f"📡 `[NMAP]` Initiating fast scan against **{target}**...")
    
    try:
        # Runs 'nmap -F <target>' asynchronously 
        proc = await asyncio.create_subprocess_exec(
            "nmap", "-F", target,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        
        if proc.returncode != 0:
            await ctx.send(f"[-] Nmap Execution Failed. Ensure Nmap is installed on the OptiPlex PATH.\nError: `{stderr.decode().strip()}`")
            return

        # Parse and clean output
        raw_output = stdout.decode().strip()
        # Find the ports section
        lines = raw_output.split('\n')
        port_data = [line for line in lines if "/tcp" in line or "/udp" in line]
        
        if not port_data:
            await ctx.send(f"🛡️ `[NMAP]` **{target}**: No open ports detected or host is blocking pings.")
            return
            
        embed = discord.Embed(title=f"📡 Nmap Recon: {target}", color=discord.Color.dark_red())
        ports_formatted = "\n".join(port_data)
        embed.add_field(name="Open Ports", value=f"```text\n{ports_formatted}\n```", inline=False)
        await ctx.send(embed=embed)

    except FileNotFoundError:
        await ctx.send("[-] Nmap executable not found. Install Nmap on the OptiPlex.")

# --- NEW TACTICAL MODULE: SHERLOCK (Lightweight Async Correlation) ---
@bot.command(name="sherlock")
async def run_sherlock(ctx, username: str):
    """Correlates a username across major platforms."""
    await ctx.send(f"🔍 `[SHERLOCK]` Hunting footprint for **{username}**...")
    
    # Target high-value OSINT endpoints
    endpoints = {
        "GitHub": f"https://github.com/{username}",
        "Instagram": f"https://www.instagram.com/{username}/",
        "Twitter/X": f"https://nitter.net/{username}", 
        "Reddit": f"https://www.reddit.com/user/{username}/about.json"
    }
    
    found_profiles = []
    
    async with ctx.typing():
        async with aiohttp.ClientSession() as session:
            for platform, url in endpoints.items():
                try:
                    # Execute async check
                    async with session.get(url, timeout=3) as resp:
                        if resp.status == 200:
                            found_profiles.append(f"✅ **{platform}:** [Link]({url})")
                except Exception:
                    pass # Ignore timeouts
                    
    if not found_profiles:
        await ctx.send(f"👻 `[SHERLOCK]` No footprints found for **{username}** on primary nodes.")
        return
        
    embed = discord.Embed(title=f"🔍 Footprint Correlation: {username}", color=discord.Color.purple())
    embed.description = "\n".join(found_profiles)
    await ctx.send(embed=embed)

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
