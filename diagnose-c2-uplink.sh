#!/bin/bash
# [ENVIRONMENT: Mobile Node / Termux / Android Shell]
# Project Watchtower: Local Mesh C2 Connectivity Diagnostic

OPTIPLEX_LAN="192.168.68.110"
OPTIPLEX_VPN="192.168.8.241"
PORT_GUI=8080
PORT_MCP=50880

# Color definitions
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${CYAN}====================================================================${NC}"
echo -e "${CYAN}        PROJECT WATCHTOWER: EDGE-TO-C2 DIAGNOSTIC SUITE             ${NC}"
echo -e "${CYAN}====================================================================${NC}"

# 1. Ping test
test_ping() {
    local target=$1
    local name=$2
    echo -e "[*] Testing latency to ${CYAN}${name} (${target})${NC}..."
    if ping -c 3 -W 2 "$target" > /dev/null 2>&1; then
        echo -e "  ${GREEN}[+] SUCCESS: ${name} is reachable.${NC}"
        return 0
    else
        echo -e "  ${RED}[-] FAILURE: ${name} is unreachable.${NC}"
        return 1
    fi
}

# 2. Socket check (curl or nc)
test_port() {
    local target=$1
    local port=$2
    local service=$3
    echo -e "[*] Interrogating ${CYAN}${service}${NC} on port ${port}..."
    
    # Try nc first, then fallback to curl, then fallback to bash sockets
    if command -v nc >/dev/null 2>&1; then
        if nc -z -w 3 "$target" "$port" > /dev/null 2>&1; then
            echo -e "  ${GREEN}[+] SUCCESS: ${service} socket is active.${NC}"
            return 0
        fi
    elif command -v curl >/dev/null 2>&1; then
        if curl -I -s --connect-timeout 3 "http://${target}:${port}" >/dev/null 2>&1; then
            echo -e "  ${GREEN}[+] SUCCESS: ${service} socket is active.${NC}"
            return 0
        fi
    else
        # Pure bash socket test fallback
        if (echo > /dev/tcp/"$target"/"$port") >/dev/null 2>&1; then
            echo -e "  ${GREEN}[+] SUCCESS: ${service} socket is active.${NC}"
            return 0
        fi
    fi
    echo -e "  ${RED}[-] FAILURE: ${service} socket on port ${port} is closed or blocked.${NC}"
    return 1
}

# Run diagnostics
echo -e "\n${YELLOW}--- PHASE 1: ICMP ROUTING CHECK ---${NC}"
test_ping "$OPTIPLEX_LAN" "OptiPlex LAN"
test_ping "$OPTIPLEX_VPN" "OptiPlex VPN Airlock"

echo -e "\n${YELLOW}--- PHASE 2: C2 SOCKET VERIFICATION ---${NC}"
echo -e "[*] Probing LAN Interfaces..."
test_port "$OPTIPLEX_LAN" "$PORT_GUI" "Streamlit C2 GUI"
test_port "$OPTIPLEX_LAN" "$PORT_MCP" "MCP Server Daemon"

echo -e "\n[*] Probing VPN Interfaces..."
test_port "$OPTIPLEX_VPN" "$PORT_GUI" "Streamlit C2 GUI"
test_port "$OPTIPLEX_VPN" "$PORT_MCP" "MCP Server Daemon"

echo -e "\n${CYAN}====================================================================${NC}"
echo -e "${CYAN}                     DIAGNOSTIC SWEEP COMPLETE                      ${NC}"
echo -e "${CYAN}====================================================================${NC}"
