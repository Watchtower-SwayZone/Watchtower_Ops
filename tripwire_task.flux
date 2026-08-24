import "http"
import "json"
import "influxdata/influxdb/secrets"

// [ENVIRONMENT: InfluxDB 2.x Flux Task Engine]
option task = {name: "Watchtower_C2_Critical_Tripwire", every: 15m}

// Define the external telemetry push vector securely
webhook_url = secrets.get(key: "DISCORD_WEBHOOK_URL")

from(bucket: "telemetry")
  |> range(start: -15m)
  |> filter(fn: (r) => r._measurement == "aws_iam_audit")
  |> filter(fn: (r) => r._field == "anomalies_detected")
  |> filter(fn: (r) => r._value > 0)
  |> map(fn: (r) => {
      body = {
          content: "🚨 **[CRITICAL ALERT]** Unauthorized AWS IAM Key detected in Sentinel Sweep! Sovereign Compliance breached. Immediate lockdown required. Check Grafana HUD."
      }
      response = http.post(
          url: webhook_url,
          headers: {"Content-Type": "application/json"},
          data: json.encode(v: body)
      )
      return {r with status_code: response}
  })
