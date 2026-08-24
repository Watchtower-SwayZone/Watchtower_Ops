import os
import re
import glob
import matplotlib.pyplot as plt
from datetime import datetime

# SwayZone Design System - Dark Cyber Palette
COLORS = {
    'bg': '#0A0E17',
    'panel': '#121824',
    'cyan': '#00F0FF',
    'pink': '#FF007F',
    'green': '#00FF66',
    'text': '#E2E8F0',
    'muted': '#64748B',
    'grid': '#1E293B'
}

LOG_DIR = r"D:\SwayZone_Ops"
LOG_FILE = os.path.join(LOG_DIR, "telemetry_boot_log.txt")

def parse_log_file(file_path):
    """
    Parses a single log file and extracts timestamps, GFLOPS, and CPU temperatures.
    Robust regex handles potential text decorations or anomalies.
    """
    data_points = []
    if not os.path.exists(file_path):
        return data_points

    # Regex matching pattern for timestamp and metric pairs
    # Expected format: [2026-08-16 18:31:06] [TELEMETRY] GFLOPS: 124.5 | Temp: 58.2°C
    pattern = re.compile(
        r"\[(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\].*?GFLOPS:\s*(?P<gflops>\d+\.?\d*).*?Temp:\s*(?P<temp>\d+\.?\d*)"
    )

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                match = pattern.search(line)
                if match:
                    try:
                        ts = datetime.strptime(match.group("timestamp"), "%Y-%m-%d %H:%M:%S")
                        gflops = float(match.group("gflops"))
                        temp = float(match.group("temp"))
                        data_points.append((ts, gflops, temp))
                    except Exception:
                        continue
    except Exception as e:
        print(f"[WARN] Error reading {file_path}: {e}")
    
    return data_points

def stitch_rotated_logs():
    """
    Scans the operations folder for rotated log backups (.txt.1, .txt.2, etc.)
    and stitches them together in strict historical chronological order.
    """
    all_data = []
    
    # 1. Gather all historical backup logs
    backups = glob.glob(os.path.join(LOG_DIR, "telemetry_boot_log.txt.*"))
    # Sort backups numerically in reverse (e.g., .5, .4, .3, .2, .1) to preserve timeline
    backups.sort(key=lambda x: [int(s) if s.isdigit() else s for s in re.split(r'(\d+)', x)], reverse=True)
    
    # 2. Parse backups first
    for backup in backups:
        all_data.extend(parse_log_file(backup))
        
    # 3. Parse active log file last
    all_data.extend(parse_log_file(LOG_FILE))
    
    # 4. Sort holistically by timestamp to prevent out-of-order anomalies
    all_data.sort(key=lambda x: x[0])
    return all_data

def generate_telemetry_chart():
    print("[SYSTEM] Stitching SwayZone log files...")
    dataset = stitch_rotated_logs()
    
    if not dataset:
        print("[INFO] Telemetry log contains no valid data points yet.")
        print("[INFO] Generating diagnostic calibration baseline...")
        # Fallback to calibration dummy trend so the script executes without crashing
        now = datetime.now()
        dataset = [
            (now, 150.0, 35.0),
            (now, 150.0, 35.0)
        ]
        is_fallback = True
    else:
        is_fallback = False

    # Extract axes
    timestamps = [point[0] for point in dataset]
    gflops = [point[1] for point in dataset]
    temps = [point[2] for point in dataset]

    # Convert timestamps to string representation for clean X-axis labeling
    x_labels = [ts.strftime("%m-%d %H:%M") for ts in timestamps]

    # Set up dark-cyber canvas
    plt.style.use('dark_background')
    fig, ax1 = plt.subplots(figsize=(10, 5), facecolor=COLORS['bg'])
    ax1.set_facecolor(COLORS['panel'])

    # Dual Axis Y1: GFLOPS (Compute Velocity)
    color_gflops = COLORS['cyan']
    ax1.set_xlabel('Boot Timeline', color=COLORS['text'], fontweight='bold', labelpad=10)
    ax1.set_ylabel('Compute Throughput (GFLOPS)', color=color_gflops, fontweight='bold')
    
    if is_fallback:
        line1 = ax1.plot(x_labels, gflops, color=color_gflops, linestyle='--', marker='o', alpha=0.5, label='GFLOPS (Calibration)')
    else:
        line1 = ax1.plot(x_labels, gflops, color=color_gflops, linewidth=2.5, marker='o', markersize=4, label='GFLOPS')
    
    ax1.tick_params(axis='y', labelcolor=color_gflops)
    ax1.tick_params(axis='x', colors=COLORS['muted'], rotation=30)
    ax1.grid(True, color=COLORS['grid'], linestyle=':', alpha=0.6)

    # Dual Axis Y2: Thermal Profile
    ax2 = ax1.twinx()
    color_temp = COLORS['pink']
    ax2.set_ylabel('CPU Junction Temperature (°C)', color=color_temp, fontweight='bold')
    
    if is_fallback:
        line2 = ax2.plot(x_labels, temps, color=color_temp, linestyle='--', marker='s', alpha=0.5, label='Temp (Calibration)')
    else:
        line2 = ax2.plot(x_labels, temps, color=color_temp, linewidth=1.8, marker='s', markersize=4, label='CPU Temp')
        
    ax2.tick_params(axis='y', labelcolor=color_temp)

    # Spines and Styling
    for ax in [ax1, ax2]:
        ax.spines['top'].set_visible(False)
        ax.spines['bottom'].set_color(COLORS['grid'])
        ax.spines['left'].set_color(COLORS['grid'])
        ax.spines['right'].set_color(COLORS['grid'])

    # Merged Legend
    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    legend = ax1.legend(lines, labels, loc='upper left', frameon=True, facecolor=COLORS['bg'], edgecolor=COLORS['grid'])
    for text in legend.get_texts():
        text.set_color(COLORS['text'])

    # Annotation / Watermark
    title_text = "SWAYZONE HOST PERFORMANCE PROFILE"
    if is_fallback:
        title_text += " [CALIBRATION MODE]"
    plt.title(title_text, color=COLORS['text'], fontsize=12, fontweight='bold', pad=15)
    
    # Save the plot
    output_image = os.path.join(LOG_DIR, "telemetry_performance_trend.png")
    plt.tight_layout()
    try:
        plt.savefig(output_image, dpi=150, facecolor=COLORS['bg'])
        print(f"[SUCCESS] Telemetry trend plot rendered: {output_image}")
    except Exception as e:
        print(f"[FAIL] Failed to save plot: {e}")
    finally:
        plt.close()

if __name__ == "__main__":
    generate_telemetry_chart()
