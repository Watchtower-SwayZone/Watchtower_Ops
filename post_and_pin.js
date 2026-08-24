/**
 * post_and_pin.js
 * Posts an embed and pins it. Reads secrets from environment variables.
 * Usage: set $env:BOT_TOKEN and $env:CHANNEL_ID in PowerShell, then run node .\post_and_pin.js
 */

const fetch = globalThis.fetch || (await import('node-fetch')).default;

const CONFIG = {
  MODE: process.env.MODE || 'bot',
  BOT_TOKEN: process.env.BOT_TOKEN || '',
  CHANNEL_ID: process.env.CHANNEL_ID || '',
  WEBHOOK_URL: process.env.WEBHOOK_URL || ''
};

const payload = {
  embeds: [
    {
      title: "CULVER Daily Ops Dashboard",
      description: "High-signal daily focus.",
      url: "https://discord.com/developers/applications/1538828281707499580/information",
      color: 16753920,
      fields: [
        { name: "Critical Path", value: "• Metadata + compliance check\n• Endpoint + key validation\n• Pin 1–3 active research notebooks" },
        { name: "Engineering", value: "• Workstation component compatibility\n• Apply hardware warnings from Sheets\n• Staging + deployment checks" },
        { name: "OSINT", value: "• Sweep Gemini notebooks for actions\n• Tag + categorize" },
        { name: "Workspace Hygiene", value: "• Close duplicate tabs\n• Archive stale research" },
        { name: "Quick Links", value: "[MCP Discord App](https://discord.com/developers/applications/1538828281707499580/information)  •  [Gemini Notebook](https://notebook.google.com)" }
      ],
      footer: { text: "Pinned daily dashboard" }
    }
  ]
};

async function postWithBot() {
  if (!CONFIG.BOT_TOKEN) throw new Error('BOT_TOKEN missing');
  if (!CONFIG.CHANNEL_ID) throw new Error('CHANNEL_ID missing');
  const url = `https://discord.com/api/v10/channels/${CONFIG.CHANNEL_ID}/messages`;
  const res = await fetch(url, {
    method: 'POST',
    headers: {
      'Authorization': `Bot ${CONFIG.BOT_TOKEN}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Post failed ${res.status}: ${await res.text()}`);
  return (await res.json()).id;
}

async function postWithWebhook() {
  if (!CONFIG.WEBHOOK_URL) throw new Error('WEBHOOK_URL missing');
  const url = CONFIG.WEBHOOK_URL.includes('?') ? `${CONFIG.WEBHOOK_URL}&wait=true` : `${CONFIG.WEBHOOK_URL}?wait=true`;
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Webhook post failed ${res.status}: ${await res.text()}`);
  return (await res.json()).id;
}

async function pinMessage(messageId) {
  if (!CONFIG.BOT_TOKEN) throw new Error('BOT_TOKEN required to pin');
  const url = `https://discord.com/api/v10/channels/${CONFIG.CHANNEL_ID}/pins/${messageId}`;
  const res = await fetch(url, { method: 'PUT', headers: { 'Authorization': `Bot ${CONFIG.BOT_TOKEN}` } });
  if (res.status === 204) return;
  throw new Error(`Pin failed ${res.status}: ${await res.text()}`);
}

(async () => {
  try {
    let messageId;
    if (CONFIG.MODE === 'bot') {
      messageId = await postWithBot();
    } else {
      messageId = await postWithWebhook();
    }
    await pinMessage(messageId);
    console.log('Posted and pinned message id:', messageId);
  } catch (err) {
    console.error('Error:', err.message);
    process.exitCode = 1;
  }
})();
