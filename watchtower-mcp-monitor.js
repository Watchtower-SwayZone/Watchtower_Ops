#!/usr/bin/env node

/**
 * PROJECT WATCHTOWER: MCP SERVER HEALTH & STABILITY MONITOR
 * 
 * This script continuously monitors the health, responsiveness, and resource
 * footprint of your TypingMind MCP server running on Port 50880.
 * 
 * Usage:
 *   node watchtower-mcp-monitor.js --token <your_auth_token> [--port 50880] [--interval 5000]
 */

const http = require('http');
const os = require('os');
const { execSync } = require('child_process');

// Parse CLI arguments
const args = process.argv.slice(2);
let token = process.env.MCP_AUTH_TOKEN || "GprGPmp5fUHJ0nohWU2wm";
let port = 50880;
let intervalMs = 5000;

for (let i = 0; i < args.length; i++) {
  if (args[i] === '--token' || args[i] === '-t') {
    token = args[++i];
  } else if (args[i] === '--port' || args[i] === '-p') {
    port = parseInt(args[++i], 10);
  } else if (args[i] === '--interval' || args[i] === '-i') {
    intervalMs = parseInt(args[++i], 10);
  }
}

if (!token) {
  console.error('\x1b[31m[!] Error: Auth token is required. Pass --token <token> or set MCP_AUTH_TOKEN env variable.\x1b[0m');
  process.exit(1);
}

// Colors for terminal formatting
const colors = {
  reset: '\x1b[0m',
  bright: '\x1b[1m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  red: '\x1b[31m',
  cyan: '\x1b[36m',
  magenta: '\x1b[35m'
};

console.log(`${colors.bright}${colors.cyan}======================================================`);
console.log(`         PROJECT WATCHTOWER: MCP GATEWAY MONITOR      `);
console.log(`======================================================${colors.reset}`);
console.log(`[*] Target Host:      http://127.0.0.1:${port}`);
console.log(`[*] Query Interval:   ${intervalMs / 1000}s`);
console.log(`[*] Token Custody:    ${token.substring(0, 4)}...${token.substring(token.length - 4)}`);
console.log(`[*] System OS:        ${os.type()} (${os.release()})`);
console.log(`[*] Monitoring loop initiated... Press Ctrl+C to stop.\n`);

function getSystemMetrics() {
  const freeMem = os.freemem();
  const totalMem = os.totalmem();
  const memUsagePercent = (((totalMem - freeMem) / totalMem) * 100).toFixed(1);
  
  // Calculate a basic CPU load average (simulated load over 1 min for Win/Unix)
  const loadAvg = os.loadavg();
  const cpuLoad = loadAvg[0] ? loadAvg[0].toFixed(2) : 'N/A';
  
  return {
    cpuLoad,
    memUsagePercent,
    freeMemGb: (freeMem / (1024 * 1024 * 1024)).toFixed(2),
    totalMemGb: (totalMem / (1024 * 1024 * 1024)).toFixed(2)
  };
}

function checkPortBinding(targetPort) {
  try {
    let output = '';
    if (process.platform === 'win32') {
      output = execSync(`netstat -ano | findstr :${targetPort}`, { encoding: 'utf8', stdio: [] });
    } else {
      output = execSync(`lsof -i :${targetPort} -t`, { encoding: 'utf8', stdio: [] });
    }
    return output.trim().length > 0;
  } catch (e) {
    return false;
  }
}

function queryEndpoint(path) {
  return new Promise((resolve, reject) => {
    const options = {
      hostname: '127.0.0.1',
      port: port,
      path: path,
      method: 'GET',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      timeout: 2000
    };

    const req = http.request(options, (res) => {
      let data = '';
      res.on('data', (chunk) => data += chunk);
      res.on('end', () => {
        if (res.statusCode === 200) {
          try {
            resolve(JSON.parse(data));
          } catch (e) {
            resolve(data);
          }
        } else {
          reject(new Error(`HTTP Status ${res.statusCode}`));
        }
      });
    });

    req.on('error', (err) => reject(err));
    req.on('timeout', () => {
      req.destroy();
      reject(new Error('Query Timeout'));
    });
    req.end();
  });
}

async function runAudit() {
  const timestamp = new Date().toISOString().replace('T', ' ').substring(0, 19);
  const sys = getSystemMetrics();
  const isBound = checkPortBinding(port);

  if (!isBound) {
    console.log(`[${timestamp}] [${colors.red}CRITICAL${colors.reset}] Port ${port} is NOT bound! MCP Server is offline or crashed.`);
    return;
  }

  try {
    const startPing = Date.now();
    await queryEndpoint('/ping');
    const latencyPing = Date.now() - startPing;

    // Query active clients
    const clients = await queryEndpoint('/clients');
    const clientCount = Array.isArray(clients) ? clients.length : (clients.result ? 1 : 0);

    console.log(
      `[${timestamp}] [${colors.green}NOMINAL${colors.reset}] ` +
      `Ping: ${colors.bright}${latencyPing}ms${colors.reset} | ` +
      `Clients: ${colors.bright}${clientCount}${colors.reset} | ` +
      `CPU Load: ${colors.yellow}${sys.cpuLoad}${colors.reset} | ` +
      `RAM: ${colors.yellow}${sys.memUsagePercent}%${colors.reset} (${sys.freeMemGb}GB/${sys.totalMemGb}GB Free)`
    );
  } catch (err) {
    console.log(
      `[${timestamp}] [${colors.yellow}WARNING${colors.reset}] ` +
      `Port ${port} is listening, but API failed. Error: ${colors.red}${err.message}${colors.reset}`
    );
  }
}

// Execute immediately, then loop
runAudit();
const timer = setInterval(runAudit, intervalMs);

process.on('SIGINT', () => {
  clearInterval(timer);
  console.log(`\n${colors.bright}${colors.cyan}[*] Monitoring loop stopped gracefully. Exit.${colors.reset}`);
  process.exit(0);
});
