import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import folium
from streamlit_folium import folium_static
import subprocess
import os
import json
from st_aggrid import AgGrid, GridOptionsBuilder, ColumnsAutoSizeMode
from streamlit_plotly_events import plotly_events

st.set_page_config(page_title="JSON Analyzer Pro", layout="wide", page_icon="📈")

# --- Custom CSS for Glassmorphism & Modern UI ---
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #0e1117;
    }
    
    /* Glassmorphism Cards for Metrics */
    div[data-testid="metric-container"] {
        background: rgba(255, 255, 255, 0.05);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 10px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-5px);
        box-shadow: 0 6px 12px rgba(0, 0, 0, 0.2);
    }
    
    /* Custom Headers */
    h1, h2, h3 {
        color: #f8f9fa !important;
        font-family: 'Inter', sans-serif;
    }
</style>
""", unsafe_allow_html=True)

def setup_database_with_file(file_path):
    with st.spinner("Processing data with NLP Model & Geo-Coding... This may take a minute."):
        subprocess.run(["python3", "backend_processor.py"])
        
@st.cache_data(ttl=60)
def load_data_from_db():
    try:
        conn = sqlite3.connect('data_analyzed.db')
        df = pd.read_sql_query("SELECT * FROM records", conn)
        conn.close()
        return df
    except sqlite3.OperationalError:
        return pd.DataFrame()

def handle_chat_query(query, df):
    """Basic NLP/Heuristic engine to answer questions based on the dataframe."""
    query = query.lower()
    
    if "how many" in query and "total" in query:
        return f"There are a total of **{len(df)}** candidate records in the database."
    elif "religion" in query:
        counts = df['religion'].value_counts()
        most_common = counts.idxmax()
        return f"The most common religion is **{most_common}** with {counts.max()} candidates. Here is the full breakdown:\n\n{counts.to_string()}"
    elif "program" in query or "degree" in query:
        counts = df['program'].value_counts().head(3)
        return f"The top 3 programs are:\n\n1. {counts.index[0]} ({counts.iloc[0]} students)\n2. {counts.index[1]} ({counts.iloc[1]} students)\n3. {counts.index[2]} ({counts.iloc[2]} students)"
    elif "average age" in query or "old" in query:
        avg_age = df['age'].mean()
        return f"The average age of candidates in the database is **{avg_age:.1f} years old**."
    elif "where" in query or "location" in query or "city" in query:
        locs = df['location'].value_counts().head(3)
        return f"Most candidates come from:\n\n1. {locs.index[0]} ({locs.iloc[0]} candidates)\n2. {locs.index[1]} ({locs.iloc[1]} candidates)"
    else:
        return "I'm not exactly sure how to answer that yet based on the dataset. Try asking about 'total records', 'religions', 'average age', or 'top programs'!"

def main():
    st.title("📈 Advanced JSON Dataset Intelligence")
    st.markdown("This dashboard leverages NLP (spaCy), Regex heuristics, and Geo-Coding to analyze unstructured data.")
    
    # 1. Uploader functionality
    with st.sidebar:
        st.header("1. Upload Data")
        uploaded_file = st.file_uploader("Upload a raw JSON file", type=['json'])
        if uploaded_file is not None:
            try:
                data = json.load(uploaded_file)
                with open('Kiriri_women.json', 'w') as f:
                    json.dump(data, f)
                
                if st.button("▶️ Process New Data"):
                    setup_database_with_file('Kiriri_women.json')
                    st.success("Database successfully updated!")
                    st.cache_data.clear()
                    st.rerun()
            except Exception as e:
                st.error(f"Invalid JSON file: {e}")
                
        st.info("By default, the dashboard parses `Kiriri_women.json`.")

    df = load_data_from_db()
    
    if df.empty:
        st.warning("Database is empty or missing. Please ensure the backend processor runs successfully.")
        if st.button("Run Backend Processor"):
            setup_database_with_file('Kiriri_women.json')
            st.rerun()
        return

    # Tabs for the different sections
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Overview & Explorer", 
        "🌍 Geospatial Map", 
        "👥 Demographics Profiling",
        "📥 Export"
    ])

    with tab1:
        st.subheader("Key Database Metrics")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Extracted", len(df))
        col2.metric("Known Locations", len(df[df['location'] != 'Unknown']))
        col3.metric("Known Ages", len(df.dropna(subset=['age'])))
        col4.metric("Unique Programs", df[df['program'] != 'Unknown']['program'].nunique())
        
        st.divider()
        st.subheader("Data Explorer (AgGrid Enterprise Table)")
        st.markdown("Drag column headers to group them, or use the menu on each column to filter.")
        
        # AgGrid Implementation
        gbcls = df[['name', 'phones', 'dob', 'age', 'religion', 'program', 'location', 'sponsor']]
        gb = GridOptionsBuilder.from_dataframe(gbcls)
        gb.configure_pagination(paginationAutoPageSize=True) # Add pagination
        gb.configure_side_bar() # Add a sidebar
        gb.configure_selection('multiple', use_checkbox=True, groupSelectsChildren="Group checkbox select children")
        gridOptions = gb.build()

        AgGrid(
            gbcls,
            gridOptions=gridOptions,
            enable_enterprise_modules=True,
            columns_auto_size_mode=ColumnsAutoSizeMode.FIT_CONTENTS,
            theme='balham', # 'streamlit', 'alpine', 'balham', 'material'
            height=600
        )
        
    with tab2:
        st.subheader("🌍 Geospatial Distribution of Candidates")
        st.markdown("Where are the candidates coming from? Mapped based on Extracted Locations.")
        
        geo_df = df.dropna(subset=['lat', 'lon'])
        geo_df = geo_df[geo_df['location'] != 'Unknown']
        
        if not geo_df.empty:
            location_counts = geo_df['location'].value_counts().reset_index()
            location_counts.columns = ['location', 'count']
            
            geo_merged = geo_df[['location', 'lat', 'lon']].drop_duplicates()
            map_data = pd.merge(location_counts, geo_merged, on='location')
            
            m = folium.Map(location=[0.0236, 37.9062], zoom_start=6)
            
            for idx, row in map_data.iterrows():
                folium.CircleMarker(
                    location=(row['lat'], row['lon']),
                    radius=row['count'] * 1.5,
                    popup=f"{row['location']}: {row['count']} candidates",
                    color="#00C4B5", # Modern cyan
                    fill=True,
                    fill_color="#00C4B5"
                ).add_to(m)
                
            folium_static(m, width=1000, height=600)
        else:
            st.info("No geospatial data was successfully mapped.")
            
    with tab3:
        st.subheader("👥 Age & Demographics Profiling")
        st.markdown("**Click on a bar in the Age Distribution chart** to filter the dataframe underneath!")
        
        valid_age_df = df[df['age_group'] != 'Unknown']
        
        if not valid_age_df.empty:
            col_a, col_b = st.columns(2)
            with col_a:
                age_counts = valid_age_df['age_group'].value_counts().sort_index().reset_index()
                age_counts.columns = ['Age Group', 'Count']
                
                fig = px.bar(age_counts, x='Age Group', y='Count', color='Age Group', text_auto=True, title="Age Distribution (Click to Filter)")
                # Interactive Plotly Events!
                selected_points = plotly_events(fig, click_event=True, hover_event=False)
                
            with col_b:
                prog_age = valid_age_df[valid_age_df['program'] != 'Unknown'].groupby(['age_group', 'program']).size().reset_index(name='count')
                top_progs = valid_age_df['program'].value_counts().head(5).index
                prog_age_top = prog_age[prog_age['program'].isin(top_progs)]
                
                fig2 = px.bar(prog_age_top, x="age_group", y="count", color="program", barmode="group", title="Program choices by Age Group")
                st.plotly_chart(fig2, use_container_width=True)
                
            st.divider()
            
            # Response to click events
            if selected_points:
                clicked_age_group = age_counts.iloc[selected_points[0]['pointIndex']]['Age Group']
                st.markdown(f"**Filtered Data specifically for Age Group: {clicked_age_group}**")
                filtered_by_click = valid_age_df[valid_age_df['age_group'] == clicked_age_group]
                st.dataframe(filtered_by_click[['name', 'age', 'location', 'program']], width="stretch")
            else:
                st.markdown("**Deep Dives (Interactive)**")
                pivot_col = st.selectbox("Compare Age Bucket against:", ['marital_status', 'religion', 'study_mode'])
                
                valid_pivot = valid_age_df[valid_age_df[pivot_col] != 'Unknown']
                pivot_data = valid_pivot.groupby(['age_group', pivot_col]).size().reset_index(name='count')
                
                fig3 = px.sunburst(pivot_data, path=['age_group', pivot_col], values='count', 
                                   title=f"Age distribution split by {pivot_col.replace('_', ' ').title()}")
                st.plotly_chart(fig3, use_container_width=True)

        else:
            st.info("Not enough valid DOB data to generate Demographic Profiles.")

    with tab4:
        st.subheader("📥 Export Reports")
        st.markdown("""
        **Note on PDF Generation:**
        Creating PDFs with embedded Plotly/JavaScript interactive charts directly inside Streamlit requires heavy system dependencies (`kaleido`, `wkhtmltopdf`). 
        
        The standard data-engineering practice for the web is to **export the CSV** above, and connect it to a tool like Tableau or Excel to generate a print-ready static PDF. Alternatively, you can use your browser's Print feature `(Ctrl+P)` and select "Save as PDF" directly on this dashboard to capture the active charts!
        """)
        
        csv_data = df.to_csv(index=False).encode('utf-8')
        
        st.download_button(
            label="📄 Download Clean CSV Dataset",
            data=csv_data,
            file_name='extracted_intelligence_data.csv',
            mime='text/csv',
            icon="📊"
        )
        
    # Floating Chatbot Interface
    # We use a container and inject it into the fixed div using markdown trickery, 
    # but the cleanest Streamlit-native way in 1.34+ is to just use st.popover 
    # and target its parent container with CSS.
    
    # Inject CSS specifically targeting the last element we render which will be the popover
    st.markdown("""
    <style>
        div[data-testid="stPopover"]:last-of-type {
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            width: 60px;
            height: 60px;
            z-index: 999999;
        }
        div[data-testid="stPopover"]:last-of-type > button {
            background-color: #00C4B5 !important;
            color: white !important;
            border-radius: 50% !important;
            width: 60px !important;
            height: 60px !important;
            padding: 0 !important;
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3) !important;
            border: none !important;
        }
        div[data-testid="stPopover"]:last-of-type > button:hover {
            background-color: #00a498 !important;
            transform: scale(1.05) !important;
            color: white !important;
        }
    </style>
    """, unsafe_allow_html=True)

    with st.popover("💬", use_container_width=False):
        st.subheader("🤖 Ask your Data Chat")
        st.markdown("Query the database using natural language.")
        
        # Initialize chat history
        if "messages" not in st.session_state:
            st.session_state.messages = []

        # We need a container of fixed height for the chat inside the popover
        chat_container = st.container(height=400)
        
        # React to user input using a form because st.chat_input cannot be placed in a popover
        with st.form("chat_form", clear_on_submit=True):
            col1, col2 = st.columns([4, 1])
            with col1:
                prompt = st.text_input("Ask about the dataset...", label_visibility="collapsed")
            with col2:
                submitted = st.form_submit_button("Send")
            
            if submitted and prompt:
                st.session_state.messages.append({"role": "user", "content": prompt})
                response = handle_chat_query(prompt, df)
                st.session_state.messages.append({"role": "assistant", "content": response})

        # Display chat messages from history on app rerun
        with chat_container:
            for message in st.session_state.messages:
                with st.chat_message(message["role"]):
                    st.markdown(message["content"])
            
if __name__ == "__main__":
    main()
