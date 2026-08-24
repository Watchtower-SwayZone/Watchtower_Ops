# PROJECT WATCHTOWER: SECURE CORS, ATS, AND REVERSE PROXY DEPLOYMENT GUIDE
## Unified Integration Checklist for Local LLM Handshakes and Data Sovereignty

This guide consolidates the local networking, cryptographic, and reverse proxy files developed for **Project Watchtower**. It provides step-by-step instructions to bridge browser-based Progressive Web Apps (PWAs) like **TypingMind** (`https://www.typingmind.com`) with your offline local inference engines (**Ollama** or **LM Studio**) running on your **OptiPlex 3050** host node. 

By implementing this architecture, you satisfy Apple's strict **App Transport Security (ATS)** policies for native/Setapp desktop environments, mathematically resolve **Cross-Origin Resource Sharing (CORS)** preflight constraints, and maintain 100% local data sovereignty.

---

## 1. ARCHITECTURAL OVERVIEW & SECURITY THREAT MODEL

The modern web security landscape enforces a strict isolation sandbox between different origins. When you deploy a client-side interface that needs to interact with local hardware, you run into three primary architectural boundaries:

### A. Same-Origin Policy (SOP) & CORS Preflights
Browsers restrict client-side scripts running on one origin (e.g., `https://www.typingmind.com`) from programmatically reading resources at another origin (e.g., `http://192.168.68.110:11434`) [58, 75]. To bypass this, the local API must respond to the browser's preflight **HTTP `OPTIONS`** request [135, 143]. 
*   **Simple vs. Complex Requests:** Requests containing JSON payloads (`Content-Type: application/json`) are "complex" and force the browser to send a preflight check before the actual payload [89, 136, 143].
*   **The Wildcard Conflict:** Setting `Access-Control-Allow-Origin: *` works for uncredentialed requests [41, 125]. However, if your connection includes credentials (cookies, HTTP Auth, or TLS Client Certificates), the browser **explicitly rejects** wildcards [41, 138, 212]. The server must instead dynamically echo the exact requesting origin and return `Access-Control-Allow-Credentials: true` [125, 216, 246].

### B. Apple App Transport Security (ATS) Sandboxing
If you run TypingMind inside native macOS desktop wrappers or Setapp environments, Apple's **App Transport Security (ATS)** policies block unencrypted HTTP traffic to local loopback addresses (`http://localhost` or `http://127.0.0.1`) [637]. To handshake successfully, your local API endpoints must be wrapped in an **encrypted HTTPS tunnel** [637]. 

### C. Subnet Dual-Routing: Local Mesh vs. VPN Airlock
Your OptiPlex host operate across two networks:
1.  **Physical Local Mesh (`192.168.68.x`):** Housing your primary hardware nodes (Samsung S25 Edge Commander, Tab A8, Xbox Series S, and Deco XE75 Gateway) [431].
2.  **Mango VPN Airlock (`192.168.8.x`):** Formed by your GL-MT300N-V2 router running a hardware-level VPN tunnel with a global kill switch [433].
Your backend API and reverse proxies are multi-homed and configured to authorize both subnets, guaranteeing that dropping the VPN route immediately fails-safe back to physical mesh routing without breaking your telemetry dashboard [719].

---

## 2. FILE INVENTORY & ROLES

The following configuration files are deployed in your project directory (`D:\Watchtower_Ops\`):

*   **`Caddyfile`:** A zero-configuration proxy. Automatically provisions local self-signed TLS certificates and registers them in your system's trust store [103, 776]. Excellent for rapid setup.
*   **`nginx-ats-proxy.conf`:** A hardened Nginx proxy configuration. Features dynamic origin-reflection, strict safety headers, and zero-buffering for real-time Server-Sent Events (SSE) token streaming [519, 520, 774].
*   **`start-ats-proxy.ps1`:** Windows PowerShell 5.1+ orchestrator script. Automates port checks, resolves port conflicts, and boots the chosen background proxy [775, 776].
*   **`start-ats-proxy.sh`:** Bash companion script for macOS and Linux environments, delivering full cross-platform parity.
*   **`watchtower-cors-tracker.xlsx`:** A Microsoft Excel audit workbook mapping the CORS capabilities and vulnerabilities of all 21 subnet nodes.

---

## 3. STEP-BY-STEP DEPLOYMENT WORKFLOW

Follow these steps to initialize and verify your secure local loopback bridge:

### STEP 1: Configure CORS on the Local Inference Engine (Ollama)
Ollama binds to local loopback (`127.0.0.1:11434`) by default. To authorize browser connections, you must inject the `OLLAMA_ORIGINS` environment variable.

#### On Windows (Host OS):
1.  Open PowerShell as an Administrator and execute:
    ```powershell
    setx OLLAMA_ORIGINS "*"
    ```
2.  Close and restart the Ollama application from the system tray to apply the new system-level environment variables [147].

#### Verification:
Confirm Ollama is online and listening on port `11434` [538]:
```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:11434/" -Method GET
# Expected response: "Ollama is running"
```

---

### STEP 2: Deploy the HTTPS Reverse Proxy Layer (Bypassing Apple ATS)
You can choose either Caddy (recommended for speed) or Nginx (for advanced control) to serve as your local SSL termination proxy.

#### Option A: Caddy Setup (Using `Caddyfile`)
Caddy dynamically generates and trust-authorizes local certificates [103].
1.  Install Caddy (Windows: `scoop install caddy` or download binary; macOS: `brew install caddy`).
2.  Open your terminal in `D:\Watchtower_Ops\` and run:
    ```bash
    caddy run --config Caddyfile
    ```
3.  Caddy will listen on `https://localhost:11435` and forward traffic securely to `http://localhost:11434`.

#### Option B: Nginx Setup (Using `nginx-ats-proxy.conf`)
Nginx is preferred for production-grade routing and dynamic origin whitelisting [62].
1.  Generate a local self-signed certificate pair using OpenSSL [62]:
    ```bash
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout localhost.key \
      -out localhost.crt \
      -subj "/CN=localhost"
    ```
2.  Launch Nginx pointing to your custom config file [774]:
    ```bash
    nginx -c nginx-ats-proxy.conf
    ```
3.  **Hardening Features Explained:**
    *   `proxy_buffering off;` - Disables downstream caching to allow Server-Sent Events (SSE) to stream your LLM text tokens instantly character-by-character.
    *   `add_header ... always;` - Using the `always` directive ensures CORS headers are returned on error responses (such as `4xx` and `5xx` codes), preventing browser crashes during model timeouts [527, 531].

---

### STEP 3: Automate Execution Using the Orchestrators
To avoid manual port binding conflicts, execute the provided orchestrator scripts which automatically check dependencies, terminate stale proxy processes, and start the proxy in the background.

#### On Windows (PowerShell):
```powershell
# Set execution policy if blocked
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# Launch Caddy-based proxy (Default)
.\start-ats-proxy.ps1 -ProxyType "caddy"

# Launch Nginx-based proxy
.\start-ats-proxy.ps1 -ProxyType "nginx"
```

#### On macOS / Linux (Bash):
```bash
# Grant execution permissions
chmod +x start-ats-proxy.sh

# Launch the proxy
./start-ats-proxy.sh caddy  # or ./start-ats-proxy.sh nginx
```

---

### STEP 4: Configure the TypingMind Interface
With the local reverse proxy active, configure your client-side workspace to route inference traffic securely.

1.  Open your **TypingMind PWA** or **Native Desktop Client**.
2.  Navigate to **Settings** -> **Model Settings** -> **Add Custom Model** [135].
3.  Input the following details:
    *   **API Endpoint:** `https://localhost:11435` (Notice the **`https`** and port **`11435`**).
    *   **Model Type:** Select **Ollama** or **OpenAI-Compatible** depending on your local gateway.
4.  Click **Test Connection**. Once validated, your local models are ready to execute 100% private, zero-token-cost inference [135].

---

## 4. CONSOLE TROUBLESHOOTING & DIAGNOSTIC SIGNATURES

If a request fails, inspect your browser's Developer Tools (F12 -> Console & Network tabs) to match the diagnostic signature [88]:

| Console Error Signature | Root Cause Analysis | Corrective Action |
| :--- | :--- | :--- |
| **`ERR_CONNECTION_REFUSED`** | The reverse proxy is offline or Ollama is not active on port 11434 [538]. | Run the orchestrator script to verify Ollama's port state and restart the background proxy daemon. |
| **`CORS Blocked: Wildcard with Credentials`** [8] | You attempted to use credentials (such as cookies) while your endpoint was configured with `CAO: *` [8, 212]. | Update your local API gateway to explicitly echo the request's origin and append `Access-Control-Allow-Credentials: true` [125]. |
| **`Apple ATS SSL Handshake Block`** | Native wrapper blocking due to self-signed certificate not being trusted. | If using Nginx, manually install `localhost.crt` into your Keychain / System Certificates and set trust to "Always Trust". If using Caddy, ensure `tls internal` is enabled to automate system trust injection [103]. |
| **`Token Streaming Stalled (Lag)`** | Proxy buffering is intercepting and holding server-sent events (SSE). | Verify your proxy config contains `proxy_buffering off;` and `proxy_set_header Connection "";`. |

---

## 5. REVISION LOG & VERSION CONTROL

*   **v1.0 (Nov/Dec):** Initial local integration. Achieved weight loss from 115kg to 111kg. Loopback was configured on generic HTTP localhost.
*   **v2.0 (July 2026 - CURRENT):** Security hardened. Implemented macOS ATS proxy routing (`localhost:11435`), streamlined local Model Context Protocol (MCP) memory servers, and multi-subnet CORS whitelisting (local mesh `192.168.68.x` & VPN airlock `192.168.8.x`) [431, 433, 719].
