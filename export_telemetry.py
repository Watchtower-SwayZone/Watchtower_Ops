# [Environment: Host OS (OptiPlex) / SwayZone Python Virtual Environment]
import json
import datetime
import pandas as pd

FILE_PATH = r"D:\SwayZone_Ops\Takeout\from phone (1)\MyActivity.json"
OUTPUT_CSV = r"D:\SwayZone_Ops\gemini_activity_cleaned.csv"

def export_gemini_telemetry(file_path, output_csv):
    print(f"Loading activity logs from: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    records = []
    for entry in data:
        # Filter for Gemini and Gemini Apps headers
        if entry.get('header') in ['Gemini', 'Gemini Apps']:
            time_str = entry.get('time')
            if time_str:
                try:
                    dt = datetime.datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                    records.append({
                        'timestamp': dt.isoformat(),
                        'date': dt.date().isoformat(),
                        'hour': dt.hour,
                        'day_of_week': dt.strftime('%A'),
                        'title': entry.get('title', ''),
                        'titleUrl': entry.get('titleUrl', '')
                    })
                except ValueError:
                    pass

    df = pd.DataFrame(records)
    df.to_csv(output_csv, index=False, encoding='utf-8')
    print(f"Successfully exported {len(df)} records to {output_csv}")

if __name__ == "__main__":
    export_gemini_telemetry(FILE_PATH, OUTPUT_CSV)
