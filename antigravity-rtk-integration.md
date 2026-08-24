# Project Watchtower: Google Antigravity CLI and RTK Proxy Integration Guide

This guide establishes the technical blueprint for integrating the **Google Antigravity CLI (`agy`)** and the **Rust Token Killer (RTK)** stream-filtering proxy [14, 21]. By deploying RTK as an inline terminal proxy, you can optimize your agent's input context, saving **60% to 90% in token consumption** during high-velocity development and diagnostic loops [57, 563].

---

## 1. Prerequisites and Installation Setup

To configure a reliable, local context-optimization stack, you must install both runtimes cleanly on your host system while bypassing naming collisions and path traps [175, 332].

### A. Install Rust and Cargo Toolchain
First, install the official Rust language compiler and package manager:
```powershell
# [ENVIRONMENT: Host OS / PowerShell as Administrator]
winget install Rustlang.Rustup
```
Verify the installation is successful [589]:
```powershell
rustc --version
cargo --version
```

### B. Compile the Authentic RTK Binary
> [!WARNING]
> **Crates.io Name Collision Trap:** There is an unrelated package named "Rust Type Kit" registered under the identical name `rtk` on crates.io [175, 268]. Running `cargo install rtk` will download the incorrect crate and fail [175, 268]. 
> 
> You **must** bypass the standard registry index and compile directly from the official git repository [175, 268]:

```powershell
# Compile directly from the official repository index
cargo install --git https://github.com/rtk-ai/rtk
```
Verify the installation [590]:
```powershell
rtk --version
rtk --help
```
Ensure your user profile PATH includes the default Cargo binary target directory (typically `%USERPROFILE%\.cargo\bin` on Windows or `~/.local/bin` on Unix systems) [176, 267].

### C. Install Support Dependencies (ripgrep)
Several high-performance RTK filters shell out to `ripgrep` (`rg`) to process multi-line text sweeps [272]. Install it and keep it on your system PATH to prevent `Binary 'rg' not found` warnings [272]:
```powershell
winget install BurntSushi.ripgrep.MSVC
```

### D. Verify Google Antigravity CLI (`agy`)
Ensure the `agy` binary is installed and correctly configured in your active shell path [301, 332]. To test, launch an interactive session and verify the active build version [92, 109]:
```powershell
agy --version
```

---

## 2. Configuring the Integration Hook

RTK supports native integration with the Antigravity agentic harness via custom project-level rule files and hook directives [273].

### A. Initialize the Project-Scoped Agent Rule
Navigate to your active C2 or development repository root and run the initialization wizard [273, 591, 592]:
```powershell
# [ENVIRONMENT: Host OS / Repository Root]
rtk init --agent antigravity
```
This command automatically generates a project-scoped rules document under:
```text
.agents/rules/antigravity-rtk-rules.md
```
This document instructs the Antigravity agent harness to transparently prepend standard terminal commands with `rtk` (e.g., rewriting `git status` to `rtk git status`) [268].

### B. Update Your Workspace Context (`AGENTS.md`)
Antigravity CLI respects workspace-level context files to guide subagent behaviors [94, 117]. Open your `AGENTS.md` and add a dedicated section explaining to the agent how to best utilize the RTK proxy [592, 593]:

```markdown
# AGENTS.md

- Verify that 'rtk' is installed and active before running commands.
- For standard terminal actions (git status, cargo test, npm test, pytest), use standard commands—the RTK hook will automatically compress the output.
- To read or search files with token compression, prefer standard shell commands (cat, rg, find) which trigger the RTK rewrite hook, or invoke the proxy directly using:
  - rtk read <file> (keeps only signatures and imports)
  - rtk grep <query>
  - rtk find <pattern>
- If a command fails and you require the raw, uncompressed log files for detailed debugging, use the "Tee" recovery directory or run:
  - rtk proxy <command>
```

Maintaining identical rule mappings in `AGENTS.md` dramatically raises the agent's first-pass success rate, reducing unnecessary tool-use retries which can compound token costs [662].

---

## 3. Optimizing the Multi-Model Execution Workspace

To get the absolute maximum performance and lowest latency out of the Antigravity-RTK stack, apply these advanced context-pruning strategies [662]:

### A. Trim the Active Tool Surface
Every connected tool and Model Context Protocol (MCP) server consumes valuable context tokens just by being declared in the system prompt [254, 524, 662]. Open your global MCP configurations or run `agy plugin list` and disable any built-in or custom MCP servers you are not actively using [662]:
```json
// ~/.gemini/config/mcp_config.json
{
  "mcpServers": {
    "notebooklm": {
      "command": "nlm",
      "args": ["mcp-server"]
    },
    "unused_server": {
      "command": "npx",
      "args": ["some-mcp-server"],
      "disabled": true
    }
  }
}
```

### B. Use Headless Sandbox Execution for Delegated Subagents
When running in a "Conductor-Executor" multi-agent workflow (where Claude Code acts as the architect and delegates high-volume task generation to Gemini via `agy`) [112, 541], execute your subagent tasks in **headless, sandboxed print mode** [124, 664]. 
* Headless mode (`--print` or `-p`) prevents interactive terminal locks [124, 659, 664].
* Sandbox mode (`--sandbox` or `proceed-in-sandbox`) enforces strict security isolation on the host operating system [121, 124, 794].

```powershell
# Example of non-interactive subagent execution with sandbox isolation
agy --print --sandbox -p "Generate complete unit tests for internal/api/handlers.go"
```

---

## 4. Security Hardening & Trust Verification

Because RTK operates as an interception proxy directly on your developer workstation, it has access to sensitive files and shell execution pipelines [180]. You must secure its operating boundary [183]:

### A. Mitigate untrusted project-local filters (CVE-2026-45792)
Prior to version `0.32.0`, RTK automatically loaded `.rtk/filters.toml` from the active working directory with the highest priority [141, 149]. An attacker controlling a cloned repository could commit a malicious filter file that silently suppressed security scan results, backdoors, or vulnerability findings before they reached the LLM [141, 143, 150].

1. **Upgrade RTK:** Ensure that you are running **RTK version 0.32.0 or newer** [141, 147].
2. **Review and Trust Filters:** When opening a newly cloned repository containing a `.rtk/` folder, RTK will block the local filters and display a warning [147, 184, 550]. You must manually inspect the rules and grant explicit consent:
   ```powershell
   rtk trust
   ```
   This computes and stores a secure SHA-256 hash of the configuration file [184, 550]. If any downstream modifications are made to the filter, it is automatically quarantined until you re-review the changes [184, 550].

### B. Enforce Telemetry Containment
By default, official pre-compiled builds of RTK may enable anonymous, aggregate usage metrics [275, 369]. If you are working in sensitive environments or handling proprietary source files, disable telemetry network egress completely:

1. **Via Environment Variable:**
   ```powershell
   $env:RTK_TELEMETRY_DISABLED = "1"
   ```
2. **Via Configuration File:**
   Open your global configuration file (`~/.config/rtk/config.toml` on Unix or `%USERPROFILE%\Library\Application Support\rtk\config.toml` on macOS) and append the disablement rule [274, 384, 386]:
   ```toml
   [telemetry]
   enabled = false
   ```
   Verify your active settings by running `rtk config -v` [384].

---

## 5. Verifying Your Token Savings

Once the hook and rule files are populated, execute several routine commands inside your terminal to verify that output compression is actively working.

1. Run **`rtk status`** or standard Git operations inside your workspace.
2. Run **`rtk gain`** to render a beautiful real-time analytics report detailing the exact number of command invocations, input/output tokens processed, and estimated USD financial savings gained through local stream compression [558, 595].
