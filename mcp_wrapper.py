#!/usr/bin/env python3
"""
PROJECT WATCHTOWER: INSTRUMENTED MCP STREAM ISOLATION PROXY
Description: Isolates standard output streams to prevent IDE parser deadlocks.
             Streams real-time metrics (throughput, diverted logs, server status)
             directly to the local InfluxDB telemetry stack.
"""

import sys
import os
import subprocess
import json
import threading
import time
import re
import psutil
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# Telemetry Configuration
INFLUX_URL    = os.getenv("INFLUX_URL", "http://host.docker.internal:8086")
INFLUX_TOKEN  = os.getenv("INFLUX_TOKEN", "your-rotated-dashboard-token")
INFLUX_ORG    = os.getenv("INFLUX_ORG", "watchtower")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "watchtower")

# Determine Server Identity for Telemetry Tagging
cmd_args = sys.argv[1:]
server_identity = "unknown_node"
for arg in cmd_args:
    if "@beledarian" in arg or "memory" in arg:
        server_identity = "memory_node"
        break
    elif "notebooklm" in arg:
        server_identity = "notebooklm_node"
        break
    elif "chrome-devtools" in arg:
        server_identity = "chrome_node"
        break

# Thread-safe telemetry counters
telemetry_lock = threading.Lock()
metrics = {
    "bytes_transmitted": 0,
    "valid_json_frames": 0,
    "diverted_log_lines": 0,
    "is_running": 1
}

def is_valid_json(line):
    line = line.strip()
    if not line:
        return False
    try:
        json.loads(line)
        return True
    except ValueError:
        return False

# Non-blocking telemetry worker thread to write metrics to InfluxDB
def telemetry_worker():
    try:
        client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        write_api = client.write_api(write_options=SYNCHRONOUS)
    except Exception as e:
        sys.stderr.write(f"[Telemetry Error] Failed to connect to InfluxDB: {e}\n")
        return

    # Bind psutil to this process for resource sampling
    _process = psutil.Process(os.getpid())

    while True:
        time.sleep(5)  # Stream stats every 5 seconds

        # Sample CPU and memory OUTSIDE the lock to avoid blocking I/O threads
        cpu_load = _process.cpu_percent(interval=1.0)
        mem_rss  = _process.memory_info().rss

        with telemetry_lock:
            pt = Point("mcp_server_telemetry") \
                .tag("server_name", server_identity) \
                .field("status", float(metrics["is_running"])) \
                .field("bytes_transmitted", float(metrics["bytes_transmitted"])) \
                .field("valid_json_frames", float(metrics["valid_json_frames"])) \
                .field("diverted_log_lines", float(metrics["diverted_log_lines"])) \
                .field("cpu_percent", float(cpu_load)) \
                .field("memory_rss_bytes", int(mem_rss)) \
                .time(time.time_ns(), WritePrecision.NS)

            # Reset delta counters after write
            metrics["bytes_transmitted"] = 0
            metrics["valid_json_frames"] = 0
            metrics["diverted_log_lines"] = 0

        try:
            write_api.write(bucket=INFLUX_BUCKET, record=pt)
        except Exception as err:
            sys.stderr.write(f"[Telemetry Error] Write failed: {err}\n")

# Start background metrics daemon
telemetry_thread = threading.Thread(target=telemetry_worker, daemon=True)
telemetry_thread.start()

def stream_pipe(source_stream, target_stream, is_stdout=False):
    for line in source_stream:
        if not line:
            continue
        
        line_bytes = len(line.encode('utf-8'))
        
        if is_stdout:
            if is_valid_json(line):
                with telemetry_lock:
                    metrics["bytes_transmitted"] += line_bytes
                    metrics["valid_json_frames"] += 1
                target_stream.write(line)
                target_stream.flush()
            else:
                # Intercept non-compliant logs and divert them safely to stderr
                with telemetry_lock:
                    metrics["diverted_log_lines"] += 1
                sys.stderr.write(f"[DIVERted LOG] {line}")
                sys.stderr.flush()
        else:
            # Stderr from the server goes directly to the parent stderr
            target_stream.write(line)
            target_stream.flush()

def main():
    if len(sys.argv) < 2:
        sys.stderr.write("[Wrapper Error] No target command specified.\n")
        sys.exit(1)
        
    cmd_to_run = sys.argv[1:]
    
    # Spawn child process directly using explicit path targets
    proc = subprocess.Popen(
        cmd_to_run,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )

    # Pipe Parent stdin to Child stdin
    def pipe_parent_stdin():
        try:
            for line in sys.stdin:
                proc.stdin.write(line)
                proc.stdin.flush()
        except IOError:
            pass

    stdin_thread = threading.Thread(target=pipe_parent_stdin, daemon=True)
    stdin_thread.start()

    # Pipe Child stderr to Parent stderr (Direct Pass-Through)
    stderr_thread = threading.Thread(target=stream_pipe, args=(proc.stderr, sys.stderr, False), daemon=True)
    stderr_thread.start()

    try:
        # Process Child stdout dynamically on the main thread
        stream_pipe(proc.stdout, sys.stdout, is_stdout=True)
    except Exception as e:
        sys.stderr.write(f"[Wrapper Error] Process bridge crash: {str(e)}\n")
    finally:
        with telemetry_lock:
            metrics["is_running"] = 0
        proc.terminate()
        sys.exit(proc.wait())

if __name__ == "__main__":
    main()
