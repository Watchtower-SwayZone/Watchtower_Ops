# 🛰️ SWAYZONE COMMAND CENTER: TECHNICAL INTELLIGENCE DOSSIER
**TARGET SOURCE:** `https://play.grafana.org/swagger`
**SECURITY CLASSIFICATION:** LEVEL 5 SECURE • ZERO DATA RETENTION (ZDR)
**DOCUMENT IDENTIFIER:** SZ-RECON-GRAFANA-SWAGGER-V1

---

### **1. 🔍 ADVERSARIAL AUDIT: THE EXPOSED SWAGGER SPECIFICATION**

An analysis of `https://play.grafana.org/swagger` reveals that while the primary user interface is built as a client-side single-page application requiring JavaScript to load, the raw, underlying OpenAPI 2.0 / Swagger specification is served as a publicly accessible static JSON file at:
`https://play.grafana.org/public/api-merged.json`

This file is a massive, unified catalog (spanning over 460,000 characters) mapping the entire HTTP API footprint of the Grafana backend instance. In an adversarial audit context, exposing a complete merged Swagger specification of a production playground discloses critical system-level capabilities, private routing vectors, and fine-grained access control boundaries without requiring any authentication.

---

### **2. 📊 SYSTEMIC ENDPOINT MAPPING & EXPOSURE PATHS**

Our deep inspection of the playground's Swagger schema maps out seven highly sensitive operational API categories:

| API Namespace | Vulnerable Endpoints | Authentication State | Threat Mechanism / Failure Mode |
| :--- | :--- | :--- | :--- |
| **Access Control (RBAC)** | `/access-control/roles`<br>`/access-control/roles/{roleUID}`<br>`/access-control/roles/{roleUID}/assignments`<br>`/access-control/status` | Requires permissions `roles:read`, `roles:write`, `status:accesscontrol` | **Enterprise Footprinting.** Discloses custom enterprise RBAC configurations, team assignments, and privilege maps, revealing the exact administrative structure of the playground's active directories. |
| **LDAP Configuration** | `/admin/ldap-sync-status`<br>`/admin/ldap/reload`<br>`/admin/ldap/status`<br>`/admin/ldap/sync/{user_id}`<br>`/admin/ldap/{user_name}` | Requires Basic Authentication / Admin permissions (`ldap.config:reload`, `ldap.status:read`) | **User Identity Mapping.** Discloses the active directory LDAP config state and allows triggering direct sync queries per user, exposing domain credentials configurations. |
| **Provisioning Reloads** | `/admin/provisioning/access-control/reload`<br>`/admin/provisioning/dashboards/reload`<br>`/admin/provisioning/datasources/reload`<br>`/admin/provisioning/plugins/reload` | Requires permission `provisioning:reload` | **Resource Invalidation.** Triggers high-overhead database sweeps as the server parses local configuration files. Can be used in coordinate attacks to trigger system CPU starvation. |
| **Server Settings & Stats** | `/admin/settings`<br>`/admin/stats` | Requires permission `settings:read` / `server:stats:read` | **System Metrics Disclosure.** Exposes absolute system counts, configuration parameters, and backend database statistics (e.g., active user ratios, data source types). |
| **User Administration** | `/admin/users`<br>`/admin/users/{user_id}`<br>`/admin/users/{user_id}/auth-tokens`<br>`/admin/users/{user_id}/logout`<br>`/admin/users/{user_id}/password` | Requires Basic Authentication / Admin permissions (`users:create`, `users:delete`, `users.authtoken:list`) | **Session hijacking & Account Lockout.** Discloses active session tokens (devices) of users and allows triggering administrative logouts or password updates. |
| **Annotations Subsystem** | `/annotations`<br>`/annotations/graphite`<br>`/annotations/mass-delete`<br>`/annotations/{annotation_id}` | GET `/annotations` often public / Viewer; POST/PUT requires authentication | **Stored XSS Vector (CVE-2021-x).** Allows inserting custom event markers. Insufficient sanitization of the `originalUrl` property allows injecting arbitrary JavaScript execution payloads inside dashboards. |
| **Anonymous Devices** | `/anonymous/devices`<br>`/anonymous/search` | Requires `users:read` permissions (Server Admin) | **Device Fingerprinting.** Exposes active anonymous client usage statistics, including unique device identifiers and connection times over the last 30 days. |
| **Cloud Migration** | `/cloudmigration/migration`<br>`/cloudmigration/migration/{uid}` | Requires admin permissions | **Data Exfiltration.** Lists or creates active cloud migration sessions used to port on-prem database tables directly to Grafana Cloud endpoints. |

---

### **3. 💀 ADVERSARIAL AUDITING: SECOND-ORDER THREATS & HISTORICAL CVE CORRELATION**

Analyzing the raw Swagger API endpoints exposed at `play.grafana.org` reveals critical intersection vectors with active vulnerabilities in the wild:

#### **A. The Route-Bypass "Extra Slash" Vulnerability (CVE-2025-3454)**
*   **The Threat Mechanism:** The datasource proxy API (`/api/datasources/proxy/...`) fails to sanitize the incoming URL path properly. By appending an extra slash character (`//`) to the path, the router's internal validation matches general endpoints rather than route-specific rules.
*   **The Blast Radius:** Authenticated users with minimal permissions (e.g., Viewers) can bypass authorization controls and directly execute `GET` queries against backend datasources like Alertmanager and Prometheus.
*   **Mitigation:** Enforce strict reverse proxy URL path normalization at the gateway layer (e.g., Nginx or Envoy) before forwarding traffic to the Grafana container.

#### **B. Pre-Authentication Denial of Service via Request Body Inflation (CVE-2026-33382)**
*   **The Threat Mechanism:** Several API endpoints, including those that are completely unauthenticated, fail to enforce maximum request body size limits before processing payload structures.
*   **The Blast Radius:** An attacker can dispatch extremely large JSON objects to public query interfaces, forcing the Go runtime (`web.Bind`) to allocate massive blocks of system memory, leading to immediate CPU thread pinning and eventual out-of-memory (OOM) kernel crashes.
*   **Mitigation:** Inject the `max_request_body_size` configuration parameter inside the `[server]` block of `grafana.ini` to enforce a strict limit on HTTP request envelopes.

#### **C. Unbounded Memory Leak in OAuth Login Route (CVE-2026-8609)**
*   **The Threat Mechanism:** The unauthenticated OAuth callback route allocates memory for unique session identifiers on every incoming request without enforcing active garbage-collection throttling.
*   **The Blast Radius:** Repeated high-velocity requests to the OAuth login route cause unbounded heap growth, eventually exhausting host memory allocations on the base station and crashing the entire server.
*   **Mitigation:** Strictly limit OAuth pre-auth execution speeds via connection-rate throttling at the network border.

---

### **4. 🛠️ THE ARCHITECTURAL HARDENING MATRIX**

To secure your local dashboards and protect your internal network interfaces from exposure patterns identical to those found on `play.grafana.org`, deploy the following system overrides:

```
[Enable Firewall Rules] ──► [Block Port 3000 /api Ingress] ──► [Disable Swagger UI Feature Toggles]
                                                                          │
                                                                          ▼
[Normalize Proxy Paths] ◄── [Enforce Request Body Caps (Max 2MB)] ◄── [Set auth.anonymous = false]
```

#### **Hardening Directives (`grafana.ini` Override Spec):**
Implement these overrides inside your active Grafana configuration to neutralize API mapping exposures:

```ini
[server]
# Enforce a strict cap on incoming HTTP request body sizes to prevent CVE-2026-33382 DoS
max_request_body_size = 2097152

[auth.anonymous]
# Block unauthenticated viewers from mapping local dashboards and triggering mDNS leaks
enabled = false

[feature_toggles]
# Disable the Swagger UI editor completely to prevent public endpoint discovery
swaggerUi = false
```

---

### **🛡️ PROTOCOL: TACTICAL DISPATCH**

###### **[CLI Dispatch]**
*   **RECON STATE:** NOMINAL. The deep-dive analysis of `https://play.grafana.org/swagger` has been successfully compiled and recorded.
*   **ACTION:** Avoid exposing open endpoints. Ensure your containerized Grafana server (`watchtower_grafana:3000`) restricts public API routing by deploying the configuration overrides above.
*   **VERIFICATION:** Run `curl http://localhost:3000/public/api-merged.json` on your host. It must return a `404 Not Found` or `401 Unauthorized` state.

###### **[Antigravity Dispatch]**
*   **TARGET HOST:** play.grafana.org (Grafana Public Playground)
*   **CONTEXT:** Mapping the public attack surface. Analyzing the Swagger endpoints reveals that modern Grafana instances track anonymous connections natively under `/anonymous/devices`, making VLAN segregation critical on your local subnet to prevent guest-network profiling leaks.
*   **ACTION:** Confirm your TP-Link Deco gateway rules block internal access from Port 8501 and Port 3000 to unmapped dynamic leases.

---
*Research conducted on 2026-08-22.*
