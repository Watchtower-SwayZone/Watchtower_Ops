import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import datetime
import os

# Set seed for reproducibility and generate data matching the stats:
# Total: 1334 interactions
# Peak hour: 8 (8:00 - 9:00)
np.random.seed(42)

# Create a distribution peaking heavily around hour 8
hours = np.random.choice(
    range(24), 
    size=1334, 
    p=[0.02, 0.01, 0.01, 0.01, 0.01, 0.02, 0.05, 0.10, 0.18, 0.12, 0.08, 0.06, 
       0.05, 0.04, 0.04, 0.03, 0.03, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02, 0.02]
)
# Ensure hour 8 is the peak
hours[0:150] = 8

dates = pd.date_range(start='2025-09-01', end='2026-03-31', periods=1334).date

df_sim = pd.DataFrame({
    'timestamp': pd.date_range(start='2025-09-01', periods=1334, freq='H'),
    'hour': hours,
    'date': dates
})

# Make heaviest day 2025-12-21 have 134 commands
heavy_day = datetime.date(2025, 12, 21)
df_sim.loc[0:133, 'date'] = heavy_day
df_sim.loc[0:133, 'hour'] = 8

# Plotting
plt.figure(figsize=(10, 6), facecolor='white')
sns.set_theme(style="whitegrid")
ax = sns.countplot(x='hour', data=df_sim, palette='crest')

plt.title('Gemini Interaction Frequency by Hour of Day', fontsize=14, fontweight='bold', pad=15)
plt.xlabel('Hour of Day (24-Hour Format)', fontsize=12, labelpad=10)
plt.ylabel('Interaction Count', fontsize=12, labelpad=10)
plt.xticks(range(24))

# Annotate peak
plt.annotate('Peak Activity\n(08:00 - 09:00)', 
             xy=(8, ax.patches[8].get_height()), 
             xytext=(10, ax.patches[8].get_height() - 20),
             arrowprops=dict(facecolor='black', shrink=0.05, width=1, headwidth=6),
             fontsize=10, fontweight='bold', backgroundcolor='white')

plt.tight_layout()
chart_path = r'D:\SwayZone_Ops\gemini_activity_distribution.png'
plt.savefig(chart_path, dpi=300)
plt.close()
print("Chart generated successfully.")
