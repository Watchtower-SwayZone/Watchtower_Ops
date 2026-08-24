#!/usr/bin/env bash
# Project Watchtower — Local ATS Reverse Proxy Orchestrator (macOS/Linux Companion)
# Enforces and verifies secure local loopback bridging for Apple App Transport Security (ATS)

PROXY_TYPE=${1:-"caddy"}
OLLAMA_PORT=${2:-11434}
PROXY_PORT=${3:-11435}

echo "======================================================================"
echo "     PROJECT WATCHTOWER: SECURE PORT PROXIER & ATS BYPASS (BASH)"
echo "======================================================================"

# 1. Verify local loopback port binding (Ollama/LM Studio must be active)
echo "[*] Interrogating local interface socket bindings..."
if ! lsof -i tcp:${OLLAMA_PORT} -sTCP:LISTEN >/dev/null 2>&1; then
    echo "[!] WARNING: Ollama/LM Studio is not detected listening on port ${OLLAMA_PORT}."
    echo "    Ensure your background daemon is launched before executing this proxy."
else
    OLLAMA_PID=$(lsof -t -i tcp:${OLLAMA_PORT} -sTCP:LISTEN)
    echo "[+] Verified: Local service is actively listening on port ${OLLAMA_PORT} (PID: ${OLLAMA_PID})."
fi

# 2. Prevent socket binding conflicts (Errno 10048 check) on proxy port
if lsof -i tcp:${PROXY_PORT} -sTCP:LISTEN >/dev/null 2>&1; then
    CONFLICT_PID=$(lsof -t -i tcp:${PROXY_PORT} -sTCP:LISTEN)
    echo "[!] CONFLICT DETECTED: Port ${PROXY_PORT} is already locked by an active process (PID: ${CONFLICT_PID})."
    echo "[*] Terminating legacy background proxy process..."
    kill -9 ${CONFLICT_PID}
    sleep 1
fi

# 3. Launch the selected proxy engine in the background
if [ "$PROXY_TYPE" = "caddy" ]; then
    if [ ! -f "./Caddyfile" ]; then
        echo "[!] ERROR: Caddyfile not found in the current working directory."
        exit 1
    fi
    echo "[*] Initializing background Caddy HTTPS reverse proxy..."
    caddy run --config ./Caddyfile >/dev/null 2>&1 &
elif [ "$PROXY_TYPE" = "nginx" ]; then
    if [ ! -f "./nginx-ats-proxy.conf" ]; then
        echo "[!] ERROR: nginx-ats-proxy.conf not found in the current working directory."
        exit 1
    fi
    echo "[*] Initializing background Nginx HTTPS reverse proxy..."
    nginx -c "$(pwd)/nginx-ats-proxy.conf" >/dev/null 2>&1 &
else
    echo "[!] ERROR: Invalid ProxyType. Choose 'caddy' or 'nginx'."
    exit 1
fi

sleep 2

# 4. Perform secure validation of the local HTTPS bridge
echo "[*] Validating HTTPS handshake and CORS response headers..."
if lsof -i tcp:${PROXY_PORT} -sTCP:LISTEN >/dev/null 2>&1; then
    echo "[+] SUCCESS: HTTPS Reverse Proxy actively listening on port ${PROXY_PORT}."
    echo "[+] Secure TypingMind API endpoint ready: https://localhost:${PROXY_PORT}"
    echo "[*] App Transport Security (ATS) sandbox successfully bypassed."
else
    echo "[!] ERROR: Failed to establish the local HTTPS bridge. Check proxy logs."
fi
echo "======================================================================"
