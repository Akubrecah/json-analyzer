import json
import re
from collections import Counter
from pprint import pprint

def load_data(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    # Filter out null values
    return [item for item in data if item is not None]

def extract_phone_numbers(text):
    # Matches Kenyan phone numbers starting with 07, 01, or 254
    pattern = r'\b(?:2547|25411|07|01)\d{8}\b'
    return re.findall(pattern, text)

def extract_dates(text):
    # Matches dates in YYYY-MM-DD format
    pattern = r'\b\d{4}-\d{2}-\d{2}\b'
    return re.findall(pattern, text)

def analyze_dataset(data):
    total_records = len(data)
    all_phones = []
    religions = Counter()
    
    for item in data:
        # Extract phone numbers
        phones = extract_phone_numbers(item)
        all_phones.extend(phones)
        
        # Simple keyword checks
        if "Christian" in item:
            religions["Christian"] += 1
        elif "Muslim" in item:
            religions["Muslim"] += 1
            
    print(f"Total valid records: {total_records}")
    print(f"Total phone numbers found: {len(all_phones)}")
    print(f"Unique phone numbers: {len(set(all_phones))}")
    print("\nReligion Breakdown:")
    pprint(dict(religions))
    
    return all_phones

if __name__ == "__main__":
    file_path = "Kiriri_women.json"
    
    try:
        print("Loading and analyzing data...\n")
        data = load_data(file_path)
        analyze_dataset(data)
    except FileNotFoundError:
        print(f"Error: Could not find {file_path}")
    except json.JSONDecodeError:
        print(f"Error: {file_path} is not a valid JSON file")
