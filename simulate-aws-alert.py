import json
import os
import sys
from datetime import datetime, timezone

def main():
    print("======================================================================")
    print("      PROJECT WATCHTOWER: AWS TELEMETRY ALERT SIMULATION UTILITY")
    print("======================================================================")

    # 1. Resolve target log path
    # Check default Windows path first, fallback to local directory for portability
    default_win_path = "D:\\Watchtower_Ops\\C2_Activity.log"
    local_path = "C2_Activity.log"
    
    log_path = default_win_path if os.path.exists(os.path.dirname(default_win_path)) else local_path

    print(f"[*] Target Log File: {os.path.abspath(log_path)}")

    # 2. Construct mock critical anomaly payload matching Telegraf mapping
    current_time_iso = datetime.now(timezone.utc).astimezone().isoformat()
    
    mock_payload = {
        "timestamp": current_time_iso,
        "module": "aws_iam_sentinel",
        "event": "unauthorized_key_detected",
        "status": "CRITICAL",
        "anomalies_detected": 1,
        "compliance_score": 0.0,
        "details": "CRITICAL ANOMALY: Unrecognized programmatic AWS Access Key ID 'AKIA_MOCK_COMPROMISED_KEY' detected under user 'watchtower-admin'."
    }

    try:
        # Append structured JSON line to target file
        with open(log_path, "a", encoding="utf-8") as log_file:
            log_file.write(json.dumps(mock_payload) + "\n")
        
        print("\n[+] SUCCESS: Mock security alert successfully injected into log file.")
        print(f"    Timestamp:  {current_time_iso}")
        print("    Event:      unauthorized_key_detected")
        print("    Status:     CRITICAL")
        print("    Score:      0.0% (Compliance Breached)")
        print("----------------------------------------------------------------------")
        print("[*] TRIGGERING PIPELINE ANALYSIS:")
        print("    1. Telegraf tails C2_Activity.log and ingests the raw JSON.")
        print("    2. Metric streamed to InfluxDB 'watchtower' bucket.")
        print("    3. Flux Alerting Task evaluates compliance_score < 100.")
        print("    4. Webhook payload fired to SecOps Discord Channel.")
        print("----------------------------------------------------------------------")
        print("[+] CHECK YOUR DISCORD ALERTS & GRAFANA GAUGE FOR THE BREACH STATE!")
        print("======================================================================")

    except Exception as e:
        print(f"[-] FATAL ERROR: Failed to write to {log_path}.", file=sys.stderr)
        print(f"    Details: {str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
