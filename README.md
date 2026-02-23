# 📈 JSON Analyzer Pro

A powerful, high-performance toolkit for extracting, analyzing, and visualizing insights from unstructured or semi-structured JSON datasets. 

This project transforms raw JSON data into a fully queryable SQLite database and provides a sleek, interactive web dashboard built with **Streamlit**. It leverages **Natural Language Processing (NLP)**, **Regular Expressions (Regex)**, and **Geospatial mapping** to pull out hidden intelligence like demographics, geographical distribution, contact information, and more.

---

## 🚀 Features

### 1. Advanced Data Extraction (`backend_processor.py`)
- **Smart Parsing**: Uses `spaCy` for Named Entity Recognition (NER) to identify locations and names, combined with targeted regex heuristics.
- **Geocoding**: Integrates `geopy` (Nominatim) to convert extracted locations (especially Kenyan cities/counties) into precise latitude and longitude coordinates.
- **Data Structuring**: Automatically calculates age from date of birth, groups records into demographics, and extracts phones, religions, marital status, university programs, and sponsors.
- **SQLite Storage**: Cleans and normalizes the parsed data into a robust local `SQLite` database (`data_analyzed.db`) for lightning-fast querying.

### 2. Interactive Web Dashboard (`dashboard.py`)
- **Modern UI**: Features a custom premium "Glassmorphism" dark theme for a futuristic and immersive data exploration experience.
- **AgGrid Explorer**: Enterprise-grade data grid allowing users to sort, filter, group, and paginate through the massive formatted dataset interactively.
- **Geospatial Mapping**: Visualizes the origin and distribution of candidates on an interactive Folium map (`streamlit_folium`).
- **Demographic Profiling**: Provides clickable, interactive `Plotly` charts comparing age groups, study modes, programs, and marital statuses.
- **Downloadable Reports**: Cleaned and formatted data can be exported to CSV instantly.

### 3. Integrated AI Data Assistant
- **Natural Language Queries**: A floating chat widget allows you to ask plain-english questions about the dataset (e.g., *"What is the average age?"* or *"How many total records?"*), and the dashboard's heuristic engine answers dynamically.

### 4. Lightweight CLI Analyzer (`analyze_data.py`)
- A secondary, lightweight terminal script to quickly load JSONs and print out top-level metrics (total records, unique phone numbers, generic religion breakdowns) without spinning up the full DB or web app.

---

## 🛠️ Technology Stack

- **Frontend / Dashboard**: [Streamlit](https://streamlit.io/), HTML/CSS (Glassmorphism UI)
- **Data Engineering**: [Pandas](https://pandas.pydata.org/), SQLite3
- **Visualization**: [Plotly Express](https://plotly.com/python/), [Folium](https://python-visualization.github.io/folium/) (Maps), [Streamlit AgGrid](https://github.com/PablocFonseca/streamlit-aggrid)
- **NLP & Processing**: [spaCy](https://spacy.io/) (`en_core_web_sm`), [GeoPy](https://geopy.readthedocs.io/) (Nominatim)

---

## ⚙️ Installation & Setup

### Prerequisites
Make sure you have Python 3.8+ installed on your machine.

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Akubrecah/json-analyzer.git
   cd json-analyzer
   ```

2. **Set up a Virtual Environment (Recommended):**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
   ```

3. **Install Dependencies:**
   Install the required Python packages. If a `requirements.txt` is not present, you'll need the following:
   ```bash
   pip install streamlit pandas plotly folium streamlit-folium geopy spacy streamlit-aggrid
   ```

4. **Download the NLP Model:**
   The backend processor requires the English spaCy model to perform Named Entity Recognition.
   ```bash
   python3 -m spacy download en_core_web_sm
   ```

---

## 💻 Usage

### 1. Start the Interactive Dashboard
To launch the elegant web application:
```bash
streamlit run dashboard.py
```
This will open the application in your browser (usually at `http://localhost:8501`). You can use the sidebar to upload new JSON files for processing.

### 2. Run the Backend Processor Manually
If you want to manually clean a JSON file (like `Kiriri_women.json`) and populate the SQLite database without the UI:
```bash
python3 backend_processor.py
```

### 3. Quick CLI Analysis
To run a fast validation script directly in the terminal:
```bash
python3 analyze_data.py
```

---

## 📂 Project Structure

```text
json-analyzer/
│
├── dashboard.py           # Main Streamlit web application & UI
├── backend_processor.py   # Data ingestion, NLP parsing, Geocoding, SQLite builder
├── analyze_data.py        # Lightweight CLI statistical validation script
├── Kiriri_women.json      # Sample unstructured JSON dataset
├── data_analyzed.db       # Generated SQLite database (created after running processor)
├── .gitignore             # Git ignore file explicitly omitting DBs and Venvs
└── README.md              # Project documentation
```

---

## 🤝 Contributing
Contributions, issues, and feature requests are welcome! Feel free to check the issues page or submit a Pull Request.

## 📝 License
This project is open-source and available under the MIT License.
