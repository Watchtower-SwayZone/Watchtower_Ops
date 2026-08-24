# [Environment: Isolated Python Virtual Environment]
import csv
import json
import re
from collections import Counter
from pathlib import Path

# 1. Define Architecture Paths
INPUT_CSV = Path(r"D:\SwayZone_Ops\gemini_activity_cleaned.csv")
OUTPUT_JSONL = Path(r"D:\SwayZone_Ops\gemini_activity_staged.jsonl")
TOP_N_WORDS = 15

def analyze_and_stage():
    if not INPUT_CSV.exists():
        print(f"[!] Error: Target payload not found at {INPUT_CSV}")
        return

    title_words = []
    
    with INPUT_CSV.open(mode='r', encoding='utf-8') as infile, \
         OUTPUT_JSONL.open(mode='w', encoding='utf-8') as outfile:
        
        reader = csv.DictReader(infile)
        
        for row in reader:
            # Safely extract headers (accounting for potential capitalization variations)
            row_lower = {k.lower().strip(): v for k, v in row.items() if k}
            
            title = row_lower.get('title', '').lower()
            date_val = row_lower.get('date', 'Unknown')
            day_val = row_lower.get('day of week', row_lower.get('day_of_week', 'Unknown'))
            
            # Extract keywords for OSINT analysis (excluding short filler words)
            words = re.findall(r'\b[a-z]{4,}\b', title)
            title_words.extend(words)
            
            # Format for local model ingestion (JSONL)
            json_record = {
                "instruction": "Analyze historical operational context.",
                "context": f"Date: {date_val}, Day: {day_val}",
                "response": title
            }
            outfile.write(json.dumps(json_record) + "\n")
            
    # Output NLP Intelligence
    common_words = Counter(title_words).most_common(TOP_N_WORDS)
    print("\n--- TOP OPERATIONAL KEYWORDS ---")
    for word, count in common_words:
        print(f"[*] {word.ljust(15)} : {count}")
        
    print(f"\n[+] SUCCESS: Staged JSONL payload for local model ingestion at: {OUTPUT_JSONL}")

if __name__ == "__main__":
    analyze_and_stage()