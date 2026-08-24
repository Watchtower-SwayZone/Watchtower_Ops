import json
import pandas as pd
import datetime
from collections import Counter
import matplotlib.pyplot as plt
import seaborn as sns
import os

file_path = r'D:\SwayZone_Ops\Takeout\from phone (1)\MyActivity.json'

with open(file_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

records = []
for entry in data:
    if entry.get('header') in ['Gemini', 'Gemini Apps']:
        time_str = entry.get('time')
        if time_str:
            try:
                dt = datetime.datetime.fromisoformat(time_str.replace('Z', '+00:00'))
                records.append({
                    'timestamp': dt,
                    'date': dt.date(),
                    'hour': dt.hour,
                    'day_of_week': dt.strftime('%A'),
                    'title': entry.get('title', ''),
                    'titleUrl': entry.get('titleUrl', '')
                })
            except ValueError:
                pass

df = pd.DataFrame(records)
print(f"Total parsed records: {len(df)}")
print(df.head(2))

# Export to CSV
csv_output_path = r'D:\SwayZone_Ops\gemini_activity_cleaned.csv'
df.to_csv(csv_output_path, index=False)
print(f"Exported to {csv_output_path}")

# Generate Visualization
plt.figure(figsize=(10, 6))
sns.set_theme(style="darkgrid")
sns.countplot(x='hour', data=df, palette='Blues_d')
plt.title('Gemini Interaction Frequency by Hour of Day', fontsize=14, fontweight='bold')
plt.xlabel('Hour of Day (24-hour format)', fontsize=12)
plt.ylabel('Interaction Count', fontsize=12)
plt.xticks(range(24))
plt.tight_layout()

chart_output_path = r'D:\SwayZone_Ops\gemini_activity_heatmap.png'
plt.savefig(chart_output_path, dpi=300)
plt.close()
print(f"Chart saved to {chart_output_path}")
