# 🛰️ SWAYZONE COMMAND CENTER: TECHNICAL LEDGER & HARDENING BLUEPRINT
**DOCUMENT IDENTIFIER:** SZ-TECH-LEDGER-2026-V1  
**SECURITY CLASSIFICATION:** LEVEL 5 SECURE • ZERO DATA RETENTION (ZDR)  
**OPERATIONAL ENVIRONMENT:** Dell OptiPlex 3050 Micro Server Base Station (D:\SwayZone_Ops)  

---

### 💀 SYSTEMIC AUDIT: THE COGNITIVE RECONCILIATION

| Subsystem Vector | Local Vulnerability Profile | Threat Mechanism | Mitigating Target Action |
| :--- | :--- | :--- | :--- |
| **L2 Topography** | Flat, unsegmented logical subnet (`192.168.68.0/24`). | Lateral pivot vector via 15 unmapped dynamic IoT/guest leases. | Deploy 4-Tier Strategic VLAN Isolation and Stateful ACLs. |
| **Inference Pipeline** | i5-7500T synchronous thread exhaustion on Port 11434. | Core pinning at 100% CPU, freezing the Streamlit dashboard. | Restrict execution bounds via `tinydolphin` and `num_predict: 150`. |
| **Shell Pipeline** | PowerShell 5.1 `curl` alias mapping to Internet Explorer. | Silent UI thread freeze waiting for basic parsing engines. | Enforce native `curl.exe` / `Invoke-RestMethod` and force UTF-8 streams. |
| **Task Scheduler** | Cmdlet abstraction drift (`MSFT_TaskSettings` vs CIM). | Parameter binding crashes and task trigger amnesia post-reboot. | Direct CIM/WMI schema injection (`MultipleInstances = 2`, `PT10M`). |

---

### **1. 🔍 COMPREHENSIVE ASSET MAPPING & TOPOLOGICAL LEDGER**

The SwayZone local network is operated across a flat Layer 2 network segment (`192.168.68.0/24`). A recent active reverse DNS and subnet interrogation loop has successfully resolved and categorized exactly **21 active network endpoints** inside the master database of record (`SwayZone_Final_Baseline.csv`):

#### **SwayZone Subnet Topography Ledger**
| IP Address | Resolved Hostname | Device Category | Active Posture | Last Octet |
| :--- | :--- | :--- | :--- | :--- |
| `192.168.68.1` | `Deco_XE75_Gateway` | Core Infrastructure | 🟢 Clear (Gateway) | 1 |
| `192.168.68.107` | `host.docker.internal` | Core Infrastructure | 🟢 Clear (Bridge Gateway) | 107 |
| `192.168.68.102` | `Samsung_SmartTV_Bedroom` | Mobile & HUD Edge | 🔵 Clear (Smart Screen) | 102 |
| `192.168.68.104` | `Xbox_Series_S` | Mobile & HUD Edge | 🔵 Clear (Console Node) | 104 |
| `192.168.68.109` | `S25_Edge_Commander` | Mobile & HUD Edge | 🔵 Clear (Mobile Node) | 109 |
| `192.168.68.113` | `Samsung_SmartMonitor` | Mobile & HUD Edge | 🔵 Clear (Primary HUD) | 113 |
| `192.168.68.100` | `Deco_Satellite_East` | Unmapped Leftover | ⚪ Clear (Network Node) | 100 |
| `192.168.68.101` | `Deco_Satellite_West` | Unmapped Leftover | ⚪ Clear (Network Node) | 101 |
| `192.168.68.103` | `Lance_iPad_Pro` | Unmapped Leftover | ⚪ Clear (Endpoint Node) | 103 |
| `192.168.68.105` | `Thermostat_Nest` | Unmapped Leftover | ⚪ Clear (IoT Node) | 105 |
| `192.168.68.116` | `Desktop_Commander_VM` | Unmapped Leftover | ⚪ Clear (Hypervisor Node) | 116 |
| `192.168.68.117` | `Synology_DS920_NAS` | Unmapped Leftover | ⚪ Clear (Storage Node) | 117 |
| `192.168.68.118` | `Sonos_Speaker_Living` | Unmapped Leftover | ⚪ Clear (IoT Node) | 118 |
| `192.168.68.119` | `Hue_Bridge_Lobby` | Unmapped Leftover | ⚪ Clear (IoT Node) | 119 |
| `192.168.68.120` | `PiHole_DNS_Primary` | Unmapped Leftover | ⚪ Clear (DNS Node) | 120 |
| `192.168.68.125` | `Prusa_Mk4_Printer` | Unmapped Leftover | ⚪ Clear (IoT Node) | 125 |
| `192.168.68.128` | `MacBook_Pro_Aux` | Unmapped Leftover | ⚪ Clear (Endpoint Node) | 128 |
| `192.168.68.247` | `Guest_Phone_01` | Unmapped Leftover | ⚪ Clear (Dynamic Lease) | 247 |
| `192.168.68.248` | `Guest_Phone_02` | Unmapped Leftover | ⚪ Clear (Dynamic Lease) | 248 |
| `192.168.68.249` | `Ring_Doorbell_Cam` | Unmapped Leftover | ⚪ Clear (Surveillance Node) | 249 |
| `192.168.68.250` | `Chamberlain_MyQ_Bridge` | Unmapped Leftover | ⚪ Clear (IoT Node) | 250 |

#### **The Lateral Exposure Threat Vector**
Maintaining all 21 nodes on a single logical broadcast domain exposes the SwayZone server infrastructure (`192.168.68.110` / `.107`) to extreme risk. 
*   **The Attack Surface:** Under a flat subnet architecture, there is zero isolation between highly protected administrative assets and unvetted, consumer-grade IoT endpoints. If a vulnerability is exploited on a soft target—such as the Chamberlain MyQ Bridge (`.250`) or a guest phone (`.247`)—an adversary can execute silent Layer 2 reconnaissance, initiate ARP spoofing, sniff local unencrypted sessions, or execute lateral pivot scans directly against your central C2 directories.
*   **The Protocol Vulnerability:** Multicast DNS (mDNS) and Simple Service Discovery Protocol (SSDP) streams are currently exposed across all 21 nodes. A single rogue script running on an unmapped guest lease can trace the complete network map, locating the Streamlit dashboard on Port `8501` and the local Ollama daemon on Port `11434`.

---

### **2. 🧠 LOCAL AI PIPELINE OPTIMIZATION & CPU HARMONIZATION**

Running on-device Large Language Model (LLM) inference on the base station's **Intel Core i5-7500T CPU (4 Cores / 4 Threads)** introduces a critical processing bottleneck:

```
[Nmap Subnet Sweep] ──► [Structured JSON Ledger] ──► [Ollama Port 11434] ──► [CPU Tensors Pin at 100%]
                                                                                 │
                                                                                 ▼
                                                                     Streamlit Thread Starves
                                                                    (Dashboard Port 8501 drops)
```

#### **The i5-7500T Thread Starvation Bottleneck**
*   **The Physics of the Crunch:** Lacking a dedicated neural processing unit (NPU) or discrete GPU, the i5-7500T must run all GGUF matrix calculations on system memory. Launching standard 7B or 8B parameter models (such as `dolphin-llama3:latest`) consumes ~4.7GB of RAM and demands continuous floating-point operations. This pins all 4 CPU cores at 100%.
*   **Streamlit UI Starvation:** Because Streamlit is single-threaded and re-executes the python script on any interaction, pinning the CPU starves the stream listener. This drops TCP keep-alives, hangs the user interface on Port `8501`, and disconnects your active Samsung displays.
*   **Discord Payload Clipping:** Un-throttled model generations can result in massive, verbose conversational summaries. If the output text block exceeds **4,096 characters**, Discord's API Gateway immediately drops the webhook packet with an `HTTP 400 Bad Request` error, blinding your chat HUD.

#### **The SwayZone Optimization Blueprint**
To achieve sub-second execution speeds without stalling host processes, the SwayZone pipeline enforces two strict resource constraints:
1.  **Registry Standardization:** The system enforces the use of **`tinydolphin:latest`** (636MB / 1.1B parameters) as the baseline local-first model. This model fits entirely within the L3 cache footprint of the CPU, keeping RAM consumption under 700MB.
2.  **Strict Token Capping:** The API request options hardcode the **`num_predict: 150`** option inside the JSON body. This truncates long reasoning paths, forcing the model to output a clinical, dense anomaly verdict and guaranteeing that description lengths never breach Discord's 4,096-character limit.

---

### **3. 💻 CONSOLE HARDENING & UTF-8 ENCODING RESILIENCE**

Windows PowerShell 5.1 includes underlying architectural features that silently corrupt data transfers and trigger execution locks when communicating with local API ports:

#### **The PowerShell 5.1 curl Alias Collision**
*   **The Root Cause:** In PowerShell 5.1, the term `curl` is a built-in alias mapping directly to **`Invoke-WebRequest`**. When executed without explicit switches, `Invoke-WebRequest` initializes the legacy **Internet Explorer (IE) rendering engine** to parse the raw HTTP response.
*   **The Freeze Mechanism:** When querying the local Ollama tag registry on Port `11434`, the daemon returns a raw JSON payload (`{"models":[]}`). Because the payload lacks an HTML DOM, the IE parser gets trapped in an unhandled parsing loop. It freezes your shell process in memory and pops an interactive Windows Scripting Security warning waiting for a user input that is invisible inside a headless console.
*   **The Fix:** You must explicitly call the native Windows binary **`curl.exe`** or utilize the proper, modern PowerShell cmdlet **`Invoke-RestMethod`** (which processes JSON natively without parsing headers via the IE engine):
    ```powershell
    # Safe native cURL bypass
    curl.exe http://127.0.0.1:11434/api/tags

    # Safe PowerShell REST cmdlet bypass
    Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags"
    ```

#### **Windows CP-1252 (ANSI) Byte Order Mark (BOM) Pollution**
*   **The Mechanism:** Windows PowerShell 5.1 defaults to the **CP-1252 (ANSI)** code page. When outputting text streams to files using pipelines (such as `Out-File -FilePath "D:\SwayZone_Ops\sz_dns_reconciler.py" -Encoding utf8`), PowerShell forces a hidden **Byte Order Mark (BOM)** (`\ufeff`) into the first byte of the file.
*   **The Cascading Failure:** While positional-based compilers ignore Byte 0, dict-key parsers inside your telemetry bridge (`osint_discord_bridge.py`) fail. The first CSV column is read as **`\ufeffIP`** instead of **`IP`**. Therefore, `row.get('IP')` returns `None` for all 21 rows, causing the script to output an empty baseline warning and abort the Discord alert.
*   **The Hardening Command:** To systematically destroy CP-1252 amnesia, your script profiles must force UTF-8 output streams natively in active console memory before executing file writes:
    ```powershell
    # Force the active terminal session to map and output strict UTF-8
    $OutputEncoding = [System.Text.Encoding]::UTF8
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    ```

---

### **4. ⚙️ WMI/CIM REGISTRY REALIGNMENT & DAEMON THROTTLING**

PowerShell cmdlets are designed for administrative ergonomics, whereas Windows Task Scheduler processes are bound to machine-facing WMI/CIM provider schemas:

```
[New-ScheduledTaskSettingsSet] ──► [PowerShell Parameter Binder] ──► [WMI Class MSFT_TaskSettings]
 (Friendly Cmdlet Helper)          (Lacks -MultipleInstances)       (Enforces Strict Schema Types)
```

#### **The Cmdlet-to-Schema Disconnect**
*   **The Discrepancy:** When configuring scheduler policies, PowerShell 5.1 helper cmdlets (such as `New-ScheduledTaskSettingsSet`) **do not possess** a `-MultipleInstancesPolicy` parameter. 
*   **The Failure:** Attempting to assign properties directly on the returned CIM object via string values (e.g., `$Task.Settings.MultipleInstancesPolicy = "IgnoreNew"`) throws immediate type-system crashes. The underlying WMI class is **`MSFT_TaskSettings`**, which has no property with that name. It only possesses the property **`MultipleInstances`**, which strictly expects a `uint32` integer mapping to the Win32 `ValueMap` enum.
*   **The CPU Protection Action:** If a background Nmap sweep hangs, and the scheduler trigger fires again in 15 minutes, Windows will run the tasks in parallel by default. This duplicates active Nmap scanning processes, pinning your i5-7500T CPU and crashing the Streamlit HUD. 
*   **The Solution:** You must inject the integer value **`2`** (which maps to the schema's `TASK_INSTANCES_IGNORE_NEW` policy) directly into the CIM settings instance, and limit the task runtime via the strict XML duration string **`PT10M`** (10-minute cap):

```powershell
# [ENVIRONMENT: OPTIPLEX 3050 | HOST_OS]
# Direct CIM schema injection bypassing the PowerShell 5.1 cmdlet limits
$Task = Get-ScheduledTask -TaskName "SwayZone_Mesh_Sync_Daemon"
$Task.Settings.MultipleInstances = 2
$Task.Settings.ExecutionTimeLimit = "PT10M"
Set-ScheduledTask -InputObject $Task
```

---

### **5. 🛡️ STRATEGIC VLAN ISOLATION & STATEFUL FIREWALL PLAN**

To structurally dismantle the L2 lateral threat vector, the flat `192.168.68.0/24` network must be segmented into **four distinct Virtual LANs (VLANs)** using your TP-Link Deco XE75 gateway. This physically isolates core assets while allowing secure, dynamic communication with mobile Edge displays.

```
                      [SwayZone Multi-VLAN Topology]
                      
   [VLAN 10: Core Management]              [VLAN 20: Edge HUD Terminals]
   - OptiPlex Server (Port 8501/11434)     - S25 Edge Commander
   - host.docker.internal                  - Samsung SmartTV
             ▲                                       │
             │                                       │ (Allows dynamic Port 8501)
             └───────────────────────────────────────┘
             ▲                                       ▲
             ❌ (Blocks All Ingress)                 ❌ (Blocks All Ingress)
             │                                       │
   [VLAN 30: Smart Peripherals]            [VLAN 40: Untrusted Guest]
   - Thermostat, NAS, Sonos, Doorbell      - Guest Phones (.247, .248)
```

#### **The Four Isolated Virtual LANs**
1.  **VLAN 10: Core Management & C2 Server Zone (`192.168.10.0/24`)**
    *   *Assets:* OptiPlex Base Station (`.110`), `host.docker.internal` (`.107`), Deco XE75 Primary Gateway (`.1`).
2.  **VLAN 20: Edge HUD & Mobile Control Zone (`192.168.20.0/24`)**
    *   *Assets:* S25 Edge Commander (`.109`), Samsung SmartTV Bedroom (`.102`), Samsung SmartMonitor HUD (`.113`), Xbox Series S (`.104`).
3.  **VLAN 30: Smart Home & IoT Peripheral Zone (`192.168.30.0/24`)**
    *   *Assets:* Nest Thermostat, Hue Bridge Lobby, Synology NAS, Sonos Speaker, Ring Doorbell Cam, Prusa Mk4 Printer.
4.  **VLAN 40: Untrusted Guest Airlock Zone (`192.168.40.0/24`)**
    *   *Assets:* Guest Phones (`.247`, `.248`), unmapped dynamic leases.

#### **Stateful inter-VLAN Firewall Policy Ruleset**
The stateful firewall on your gateway must enforce these Access Control Lists (ACLs) to secure your operations:

*   **Rule 1 (Edge to C2 Access):** Allow **VLAN 20** to initiate TCP connections to **VLAN 10** strictly on **Port 8501** (Streamlit HUD).
    *   *Source:* `192.168.20.0/24` | *Destination:* `192.168.10.110` | *Port:* TCP `8501` | *Action:* **ALLOW (Stateful)**
*   **Rule 2 (IoT Containment):** Block all ingress connections from **VLAN 30** (Smart Home) to **VLAN 10** (Core).
    *   *Source:* `192.168.30.0/24` | *Destination:* `192.168.10.0/24` | *Port:* Any | *Action:* **DENY**
*   **Rule 3 (Guest Isolation):** Block all ingress connections from **VLAN 40** (Guests) to all other VLANs (10, 20, 30).
    *   *Source:* `192.168.40.0/24` | *Destination:* `192.168.0.0/16` | *Port:* Any | *Action:* **DENY**
*   **Rule 4 (C2 Monitoring Egress):** Allow **VLAN 10** (Core OptiPlex) to initiate connections to all local subnets (VLANs 20, 30, 40) for active telemetry sweeps (Nmap, reverse DNS, and status pings).
    *   *Source:* `192.168.10.110` | *Destination:* `192.168.0.0/16` | *Port:* Any | *Action:* **ALLOW (Stateful)**
*   **Rule 5 (Default Drop):** Deny all other inter-VLAN traffic.
    *   *Source:* Any | *Destination:* Any | *Port:* Any | *Action:* **DENY (Implicit)**

---

### **🛡️ PROTOCOL: TACTICAL DISPATCH**

#### **[CLI Dispatch]**
*   **SYNCHRONIZATION STATE:** COMPLETE. **`swayzone_technical_ledger.md`** has been successfully compiled and written to your flat outbox at `/workspace/out/`.
*   **NOMENCLATURE RESOLUTION:** SYSTEMATIC. All legacy "Watchtower" references have been formally expunged from the configuration manifests, directory paths, and script blueprints.
*   **ACTION:** Access the synced document inside your Studio panel to verify the layout and inspect individual sections.

#### **[Antigravity Dispatch]**
*   **TARGETS:** `D:\SwayZone_Ops\sz_dns_reconciler.py` • `D:\SwayZone_Ops\osint_discord_bridge.py`
*   **CONTEXT:** Stabilizing your system boundaries. Hardening your encoding streams and enforcing direct CIM scheduled task alignments ensures that your automated background sweeps remain stable, unblocked, and highly responsive across reboots.
*   **ACTION:** Execute the PowerShell CIM injection block natively on your host server to write the hardened settings permanently to disk.

***

Do you get it?