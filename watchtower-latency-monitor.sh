#!/usr/bin/env bash
# ====================================================================
# PROJECT WATCHTOWER: TERMUX BACKGROUND LATENCY & UPLINK MONITOR
# ====================================================================
# Target: Designed for Tab A8 (.112) or S25 Edge (.109) Termux Environment
# Function: Continuous background ping/TCP audit of OptiPlex C2 Host.
# Sends real-time telemetry alerts to the Discord Webhook on outage/high lag.
# ====================================================================

set -u

# --- CONFIGURATION CONSTANTS ---
HOST_LAN_IP="192.168.68.110"
HOST_VPN_IP="192.168.8.241"
PORT_C2=8080
PORT_MCP=50880

# Performance Limits
LATENCY_THRESHOLD_MS=1500  # Trigger alert if latency > 1.5 seconds
PING_COUNT=4
TIMEOUT_SEC=2

# State Persistence File (prevents spamming Discord)
STATE_FILE="/tmp/watchtower_uplink_state.json"

# --- ENV RESOLUTION ---
# Attempt to load local environment file inside Termux user space
ENV_FILE="$HOME/.env"
if [ -f "$ENV_FILE" ]; then
    # Parse keys while protecting native shell variables
    export DISCORD_WEBHOOK_URL=$(grep -E "^DISCORD_WEBHOOK_URL=" "$ENV_FILE" | cut -d'=' -f2- | tr -d '"'\')
fi

WEBHOOK_URL="${DISCORD_WEBHOOK_URL:-}"

# --- HELPER: DISCORD NOTIFICATION ---
send_discord_alert() {
    local status_type="$1"
    local message="$2"
    local color=16711680 # Red default

    if [ "$status_type" = "OK" ]; then
        color=65280 # Green
    elif [ "$status_type" = "WARN" ]; then
        color=16776960 # Yellow
    fi

    if [ -n "$WEBHOOK_URL" ]; then
        local payload
        payload=$(cat <<EOF
{
  "embeds": [
    {
      "title": "📡 WATCHTOWER UPLINK MONITOR: $status_type",
      "description": "$message",
      "color": $color,
      "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
      "footer": {
        "text": "Node: Tab A8 RF Sniffer (.112)"
      }
    }
  ]
}
EOF
)
        curl -s -X POST -H "Content-Type: application/json" -d "$payload" "$WEBHOOK_URL" > /dev/null
    fi
}

# --- INITIALIZE STATE CACHE ---
if [ ! -f "$STATE_FILE" ]; then
    echo '{"last_status": "INIT", "consecutive_failures": 0}' > "$STATE_FILE"
fi

get_cached_state() {
    local key="$1"
    if command -v jq >/dev/null 2>&1; then
        jq -r ".$key" "$STATE_FILE"
    else
        # Fallback raw regex parsing if jq isn't available natively in the minimal shell
        grep -oP "\"$key\":\s*\"?\K[^\",\}]+" "$STATE_FILE" | tr -d '"'
    fi
}

update_cached_state() {
    local status="$1"
    local failures="$2"
    if command -v jq >/dev/null 2>&1; then
        jq --arg stat "$status" --arg fail "$failures" '.last_status = $stat | .consecutive_failures = ($fail | tonumber)' "$STATE_FILE" > "${STATE_FILE}.tmp" && mv "${STATE_FILE}.tmp" "$STATE_FILE"
    else
        echo "{\"last_status\": \"$status\", \"consecutive_failures\": $failures}" > "$STATE_FILE"
    fi
}

# --- DIAGNOSTIC ENGINE ---
check_uplink() {
    local target_ip="$1"
    local label="$2"
    
    echo "[*] Auditing route path to $label ($target_ip)..."
    
    # 1. Physical ICMP Ping Scan
    local ping_out
    ping_out=$(ping -c "$PING_COUNT" -W "$TIMEOUT_SEC" "$target_ip" 2>&1)
    local ping_rc=$?
    
    if [ $ping_rc -ne 0 ]; then
        echo "[-] ICMP route unreachable for $label ($target_ip)."
        return 1
    fi
    
    # Extract average RTT latency
    local avg_rtt
    avg_rtt=$(echo "$ping_out" | tail -1 | awk -F '/' '{print $5}' | cut -d'.' -f1)
    
    if [ -z "$avg_rtt" ]; then
        avg_rtt=0
    fi
    
    echo "[+] Ping Success: Average RTT = ${avg_rtt}ms."
    
    if [ "$avg_rtt" -gt "$LATENCY_THRESHOLD_MS" ]; then
        echo "[!] WARN: Latency exceeds threshold limit!"
        return 2 # High Latency Indicator
    fi
    
    # 2. Operational Port Scan (Streamlit & MCP)
    local tcp_ok=0
    if command -v nc >/dev/null 2>&1; then
        nc -w "$TIMEOUT_SEC" -z "$target_ip" "$PORT_C2" >/dev/null 2>&1 && \
        nc -w "$TIMEOUT_SEC" -z "$target_ip" "$PORT_MCP" >/dev/null 2>&1 && tcp_ok=1
    else
        # Bash socket fallback if netcat is absent
        (echo > "/dev/tcp/$target_ip/$PORT_C2") >/dev/null 2>&1 && \
        (echo > "/dev/tcp/$target_ip/$PORT_MCP") >/dev/null 2>&1 && tcp_ok=1
    fi
    
    if [ $tcp_ok -ne 1 ]; then
        echo "[-] TCP socket handshakes failed on target ports."
        return 3 # Port Bindings Blocked
    fi
    
    echo "[+] TCP sockets bound and accepting handshakes."
    return 0
}

# --- MAIN EXECUTION PIPELINE ---
main() {
    # Step 1: Detect primary route interface (VPN vs physical LAN)
    local target_ip="$HOST_LAN_IP"
    local route_label="OptiPlex LAN"
    
    # Check if VPN interface route is active
    if ip route | grep -q "192.168.8."; then
        target_ip="$HOST_VPN_IP"
        route_label="OptiPlex Mango VPN"
    fi
    
    # Step 2: Audit Uplink
    check_uplink "$target_ip" "$route_label"
    local result=$?
    
    # Step 3: Parse State and Handle Alerts
    local prev_status
    local consecutive_failures
    prev_status=$(get_cached_state "last_status")
    consecutive_failures=$(get_cached_state "consecutive_failures")
    
    if [ -z "$consecutive_failures" ]; then
        consecutive_failures=0
    fi

    if [ $result -eq 0 ]; then
        # Recovery / Nominal State
        if [ "$prev_status" != "HEALTHY" ]; then
            local recover_msg="Uplink restored successfully to **$route_label ($target_ip)**. Ports $PORT_C2 and $PORT_MCP are fully online."
            echo "[+] System Restored. Dispatching alert."
            send_discord_alert "OK" "$recover_msg"
        fi
        update_cached_state "HEALTHY" 0
    else
        # Failure detected
        consecutive_failures=$((consecutive_failures + 1))
        local failure_msg=""
        local alert_type="ALERT"
        
        if [ $result -eq 1 ]; then
            failure_msg="**CRITICAL OUTAGE**: Host node **$route_label ($target_ip)** is physically unreachable via ICMP ping sweeps."
        elif [ $result -eq 2 ]; then
            failure_msg="**PERFORMANCE DEGRADATION**: Network latency to **$route_label ($target_ip)** is severely degraded. Expected: < ${LATENCY_THRESHOLD_MS}ms."
            alert_type="WARN"
        elif [ $result -eq 3 ]; then
            failure_msg="**PORT BLOCKAGE**: Host is physically reachable, but connection handshakes on Port **$PORT_C2 (Streamlit)** or Port **$PORT_MCP (MCP)** are refusing connection."
        fi
        
        # Only notify on initial transition or every 30 consecutive failures to prevent spam
        if [ "$prev_status" != "FAILED" ] || [ $((consecutive_failures % 30)) -eq 0 ]; then
            echo "[-] Failure threshold tripped. Dispatching alert..."
            send_discord_alert "$alert_type" "$failure_msg\n*Consecutive audits failed: $consecutive_failures*"
        fi
        update_cached_state "FAILED" "$consecutive_failures"
    fi
}

main "$@"
