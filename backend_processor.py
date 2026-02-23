import sqlite3
import json
import re
import datetime
import spacy
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut
import time

# Create a connection and table setup
def init_db(db_path='data_analyzed.db'):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_data TEXT,
            name TEXT,
            phones TEXT,
            dob TEXT,
            age INTEGER,
            age_group TEXT,
            religion TEXT,
            marital_status TEXT,
            program TEXT,
            sponsor TEXT,
            study_mode TEXT,
            location TEXT,
            lat REAL,
            lon REAL
        )
    ''')
    conn.commit()
    return conn

# Geocoder configuration
geolocator = Nominatim(user_agent="json_analyzer_app")
location_cache = {
    # Pre-caching some common Kenyan locations to speed up
    "Nairobi": (-1.2921, 36.8219),
    "Kiambu": (-1.1714, 36.8356),
    "Nakuru": (-0.3031, 36.0800),
    "Mombasa": (-4.0435, 39.6682),
    "Kisumu": (-0.0917, 34.7680),
    "Eldoret": (0.5143, 35.2698),
    "Machakos": (-1.5177, 37.2634),
    "Bomet": (-0.7813, 35.3416),
    "Kakamega": (0.2827, 34.7519),
    "Kisii": (-0.6773, 34.7796),
    "Murang'a": (-0.7183, 37.1482),
    "Kitui": (-1.3733, 38.0106),
    "Nyeri": (-0.4167, 36.9500),
    "Kajiado": (-1.8490, 36.7869),
    "Narok": (-1.0889, 35.8643),
    "Kilifi": (-3.5107, 39.9093),
    "Siaya": (-0.0622, 34.2882),
    "Homabay": (-0.5273, 34.4571),
    "Migori": (-1.0634, 34.4731),
    "Busia": (0.4608, 34.1115),
    "Bungoma": (0.5635, 34.5606),
    "Vihiga": (0.0823, 34.7225),
    "Nyamira": (-0.5630, 34.9358),
    "Laikipia": (0.3541, 36.9859),
    "Meru": (0.0463, 37.6559),
    "Embu": (-0.5311, 37.4506),
    "Kericho": (-0.3689, 35.2863)
}

def get_coordinates(loc_name):
    if not loc_name or loc_name == "Unknown":
        return None, None
    
    if loc_name in location_cache:
        return location_cache[loc_name]
    
    try:
        # Avoid hitting API too hard
        time.sleep(1)
        location = geolocator.geocode(f"{loc_name}, Kenya", timeout=3)
        if location:
            coords = (location.latitude, location.longitude)
            location_cache[loc_name] = coords
            return coords
    except Exception:
        pass
    
    return None, None
    
def calculate_age(dob_str):
    if not dob_str:
        return None
    try:
        dob = datetime.datetime.strptime(dob_str, "%Y-%m-%d")
        today = datetime.datetime.now()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return age
    except ValueError:
        return None

def get_age_group(age):
    if age is None:
        return "Unknown"
    if age < 18:
        return "<18"
    elif 18 <= age <= 20:
        return "18-20"
    elif 21 <= age <= 24:
        return "21-24"
    elif 25 <= age <= 30:
        return "25-30"
    else:
        return "31+"

def process_and_store(json_data, db_path='data_analyzed.db'):
    conn = init_db(db_path)
    cursor = conn.cursor()
    
    # Try loading spaCy
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        # Fallback if model not downloaded yet
        nlp = None

    records_to_insert = []
    
    # Clear existing data so we don't have duplicates for this run
    cursor.execute("DELETE FROM records")
    conn.commit()

    for item in json_data:
        if not item:
            continue
            
        text = str(item)
        
        # Phone
        phones = re.findall(r'\b(?:2547|25411|07|01|254\s*[71])[\s-]*\d{8}\b', text)
        cleaned_phones = [p.replace(" ", "").replace("-", "") for p in phones]
        phones_str = ", ".join(cleaned_phones)
        
        # DOB and Age
        dob_match = re.search(r'\b\d{4}-\d{2}-\d{2}\b', text)
        dob = dob_match.group(0) if dob_match else None
        age = calculate_age(dob)
        age_group = get_age_group(age)
        
        # Religion
        religion = "Unknown"
        if "Christian" in text:
            religion = "Christian"
        elif "Muslim" in text:
            religion = "Muslim"
            
        # Marital Status
        marital_status = "Unknown"
        if "Single" in text or "single" in text:
            marital_status = "Single"
        elif re.search(r'\b(Married|married|YES)\b', text):
            # some datasets show YES for married if Single is No
            marital_status = "Married"
            
        # Program
        program = "Unknown"
        prog_match = re.search(r'(Bachelor of [\w\s]+?)(?=\s+\d|\s+Day|\s+200|\s+07)', text)
        if prog_match:
            program = prog_match.group(1).strip()
        elif "DIP" in text or "Diploma" in text:
            program = "Diploma"
        elif "DEGREE" in text:
            program = "Degree"
            
        # Sponsor
        sponsor = "Unknown"
        kin_match = re.search(r'\b(Mother|Father|Sibling|Guardian)\b', text)
        if kin_match:
            sponsor = kin_match.group(1)
            
        # Study Mode
        study_mode = "Unknown"
        mode_match = re.search(r'\b(Day|Distance Learning)\b', text)
        if mode_match:
            study_mode = mode_match.group(1)
            
        # NLP Extraction for Name and Location
        name = "Unknown"
        location = "Unknown"
        
        if nlp:
            # Remove dates, phones, programs to help NER focus
            clean_text = re.sub(r'\b\d{4}-\d{2}-\d{2}\b', '', text)
            clean_text = re.sub(r'\b(?:2547|25411|07|01)\d{8}\b', '', clean_text)
            doc = nlp(clean_text)
            
            # Extract Location (GPE - GeoPolitical Entity)
            locations_found = [ent.text for ent in doc.ents if ent.label_ == "GPE" and ent.text in location_cache]
            if not locations_found:
                locations_found = [ent.text for ent in doc.ents if ent.label_ == "GPE"]
                
            if locations_found:
                location = locations_found[0].replace("'", "").strip()
                
            # Extract names as fallback but the heuristic approach inside dashboard is better for this specific dirty format.
            # So let's stick to the heuristic first, and fallback to NLP.
        
        # Heuristic Name (same as before, it worked well)
        clean_for_name = re.sub(r'SEP 2025|KCSE|\d+|-|Main Campus|Mother|Father|Sibling|Guardian|Bachelor of [\w\s]+|Diploma|DIP-DEG|DEGREE|Christian|Muslim|<[^>]+>|Kenya', '', text)
        name_words = [w for w in clean_for_name.split() if w.istitle()]
        # Remove locations from names if they got mixed in
        name_words = [w for w in name_words if w not in location_cache]
        
        if name_words:
            name = " ".join(name_words[:3])

        if location == "Unknown":
            # Heuristic location search if NLP failed
            for known_loc in location_cache.keys():
                if known_loc in text:
                    location = known_loc
                    break
                    
        lat, lon = get_coordinates(location)
        
        records_to_insert.append((
            text, name, phones_str, dob, age, age_group, religion, marital_status,
            program, sponsor, study_mode, location, lat, lon
        ))

    cursor.executemany('''
        INSERT INTO records (raw_data, name, phones, dob, age, age_group, religion, marital_status, program, sponsor, study_mode, location, lat, lon)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', records_to_insert)
    
    conn.commit()
    conn.close()
    
    return len(records_to_insert)

if __name__ == "__main__":
    with open('Kiriri_women.json', 'r') as f:
        data = json.load(f)
    print("Processing and storing data into SQLite DB...")
    count = process_and_store(data)
    print(f"Successfully processed {count} records!")
