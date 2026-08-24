# Project Watchtower - InfluxDB & Grafana Metrics Integration

This guide details how to integrate your 15-minute AWS IAM Sentinel monitor logs (`C2_Activity.log`) with your InfluxDB 2.x and Grafana dashboard telemetry stack.

---

### Phase 1: InfluxDB 2.x Setup

1. **Access InfluxDB UI:**
   Navigate to `http://localhost:8086` and log in to your administrative dashboard.
2. **Create Bucket:**
   - Go to **Data > Buckets** and click **Create Bucket**.
   - Set the bucket name to exactly **`watchtower`**.
   - Click **Create**.
3. **Generate API Token:**
   - Go to **Data > API Tokens > Generate API Token** and select **Custom API Token**.
   - Grant read/write permissions strictly for the `watchtower` bucket.
   - Securely save the generated token.

---

### Phase 2: Telegraf Agent Configuration

Deploy the provided **`watchtower-telegraf-logs.conf`** on your Host OS (OptiPlex) or within your monitoring container.

1. **Register Environment Variable:**
   Export your InfluxDB token so Telegraf can securely authenticate:
   ```bash
   # Linux/macOS
   export INFLUX_TOKEN="your_generated_influx_api_token"
   
   # Windows PowerShell
   $env:INFLUX_TOKEN="your_generated_influx_api_token"
   ```
2. **Launch Telegraf:**
   Execute the collector using the custom configuration file:
   ```bash
   telegraf --config watchtower-telegraf-logs.conf
   ```
Telegraf will now tail your `C2_Activity.log` file, dynamically parse every structured JSON audit entry, and stream the fields directly to InfluxDB as the `aws_iam_audit` measurement.

---

### Phase 3: Grafana Dashboard Import

Import the provided **`watchtower-grafana-dashboard.json`** into your Grafana instance to spin up the real-time C2 visualization panels.

1. **Access Grafana UI:**
   Navigate to `http://localhost:3000` and sign in.
2. **Connect InfluxDB Data Source:**
   - Go to **Configuration > Data Sources > Add Data Source**.
   - Select **InfluxDB**.
   - Configure the parameters:
     - **Query Language:** Select **Flux**.
     - **URL:** Set to your InfluxDB endpoint (e.g., `http://localhost:8086`).
     - **Organization:** `watchtower-org`
     - **Token:** Paste your InfluxDB API token.
     - **Default Bucket:** `watchtower`
   - Click **Save & Test** to verify the data bridge is active.
3. **Import Dashboard:**
   - Go to **Dashboards > Import**.
   - Click **Upload JSON file** and select **`watchtower-grafana-dashboard.json`**.
   - Map the data source to your active InfluxDB bridge.
   - Click **Import**.

---

### Phase 4: Operational Metrics Mapping

The dashboard exposes several high-performance panels powered by optimized Flux queries:

| Metric Panel | Flux Field | Visual Indicator | Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Sovereign Compliance Score** | `compliance_score` | Stat Panel (Green/Red) | < 100% triggers urgent review |
| **Active Vulnerabilities** | `anomalies_detected` | Stat Panel (Red highlight) | > 0 flags immediate compromise |
| **Sentinel Sweep Latency** | `execution_duration_ms` | Time-series bar | Spike > 5000ms flags API throttling |
| **Audit Trends** | `active_keys` vs `scanned_users` | Multi-line smooth graph | Sudden key increase alerts anomaly |

---

### Phase 5: Verification Check

To manually push a mock test transaction through the telemetry stack and verify that the dashboards hot-reload correctly, execute your monitor script directly inside your virtual environment:

```powershell
# Windows PowerShell
& "D:\Watchtower_Ops\.venv\Scripts\Activate.ps1"
python watchtower-aws-monitor.py
```
This write-event will populate `C2_Activity.log`. Telegraf will parse it immediately, write it to InfluxDB, and trigger Grafana's 10-second automatic refresh loop to populate your C2 dashboards in real time.
