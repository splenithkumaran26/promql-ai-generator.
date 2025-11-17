import streamlit as st
import plotly.express as px
import pandas as pd
import requests
import time
import json
import nlp_engine
import datetime
from st_audiorec import st_audiorec

# --- CONFIG MUST BE FIRST ---
st.set_page_config(
    page_title="PromQL AI Assistant",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- GLOBAL CONFIG ---
PROMETHEUS_URL = "http://localhost:9090"
DEFAULT_HOURS = 1
try:
    LOCAL_TIMEZONE = datetime.datetime.now().astimezone().tzinfo
except Exception:
    LOCAL_TIMEZONE = datetime.timezone.utc

# --- SESSION STATE ---
if 'query_history' not in st.session_state:
    st.session_state.query_history = []

# ----------------------------------------------------------------------
# CSS STYLING (The dark-mode, glass-card UI)
# ----------------------------------------------------------------------
def load_css():
    """Injects custom CSS for a modern, glassmorphism, dark-mode UI."""
    st.markdown("""
        <style>
            /* --- Base & Scrollbar --- */
            :root {
                --color-bg: #0a0a18;
                --color-primary: #00aaff;
                --color-secondary: #2a2a4a;
                --color-text: #e0e0e0;
                --color-glass: rgba(42, 42, 74, 0.7);
                --color-border: rgba(0, 170, 255, 0.3);
                --color-shadow: rgba(0, 0, 0, 0.2);
            }
            html, body, [class*="st-"] {
                background-color: var(--color-bg);
                color: var(--color-text);
            }
            ::-webkit-scrollbar { width: 8px; }
            ::-webkit-scrollbar-track { background: var(--color-secondary); border-radius: 4px; }
            ::-webkit-scrollbar-thumb { background: var(--color-primary); border-radius: 4px; }
            ::-webkit-scrollbar-thumb:hover { background: #0077cc; }

            /* --- Main App Container --- */
            .main .block-container {
                padding-top: 2rem;
                padding-bottom: 2rem;
                padding-left: 5rem;
                padding-right: 5rem;
            }
            
            /* --- Sticky Sidebar --- */
            [data-testid="stSidebar"] {
                background: var(--color-bg);
                border-right: 1px solid var(--color-border);
            }
            /* Sidebar Headers (inside card) */
            [data-testid="stSidebar"] .glass-card h3 { 
                color: var(--color-primary);
                text-transform: uppercase;
                letter-spacing: 1px;
                font-size: 1.25rem;
                margin-bottom: 1rem;
                border-bottom: none; /* No border in sidebar headers */
                padding-bottom: 0;
            }
            [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
            [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] li {
                color: var(--color-text);
                margin-bottom: 0.5rem;
            }

            /* --- Title & Headers (inside card) --- */
            .glass-card h1 { 
                font-weight: 600; 
                letter-spacing: 1px; 
                margin: 0; 
                color: var(--color-text);
            }
            .glass-card h3 {
                color: var(--color-text);
                border-bottom: 1px solid var(--color-primary);
                padding-bottom: 5px;
                margin-top: 1rem;
            }
            .glass-card .stText { /* Subtitle text */
                color: var(--color-text);
                opacity: 0.8;
                margin-top: 8px; /* Added for spacing */
            }

            /* --- Glassmorphism Card Effect --- */
            @keyframes gradient-animation {
                0% { border-image-source: linear-gradient(45deg, #00aaff, #ff00aa, #00aaff); }
                50% { border-image-source: linear-gradient(45deg, #ff00aa, #00aaff, #ff00aa); }
                100% { border-image-source: linear-gradient(45deg, #00aaff, #ff00aa, #00aaff); }
            }
            /* --- Keyframe for button background --- */
            @keyframes gradient-bg-animation {
                0% { background-position: 0% 50%; }
                50% { background-position: 100% 50%; }
                100% { background-position: 0% 50%; }
            }
            .glass-card {
                background: var(--color-glass);
                backdrop-filter: blur(10px);
                -webkit-backdrop-filter: blur(10px);
                border-radius: 16px;
                padding: 1.5rem 2rem;
                margin-bottom: 1.5rem;
                box-shadow: 0 8px 32px 0 var(--color-shadow);
                border: 2px solid transparent;
                border-image-slice: 1;
                animation: gradient-animation 6s ease infinite;
            }
            /* Make interactive elements inside the card render correctly */
            .glass-card [data-testid="stTextInput"],
            .glass-card [data-testid="stButton"],
            .glass-card [data-testid="stDivider"],
            .glass-card .stAudioRecMic,
            .glass-card [data-testid="stAudio"],
            .glass-card [data-testid="stJson"],
            .glass-card [data-testid="stPlotlyChart"],
            .glass-card [data-testid="stExpander"],
            .glass-card [data-testid="stInfo"],
            .glass-card [data-testid="stSuccess"],
            .glass-card [data-testid="stWarning"],
            .glass-card [data-testid="stError"] {
                background-color: transparent; /* Ensure components don't have their own opaque bg */
            }

            [data-testid="stSidebar"] .glass-card {
                 background: rgba(42, 42, 74, 0.85);
                 backdrop-filter: blur(5px);
                 -webkit-backdrop-filter: blur(5px);
                 padding: 1.5rem;
                 margin-top: 1rem;
                 /* UPDATED: Apply same border/animation as main card */
                 border: 2px solid transparent;
                 border-image-slice: 1;
                 animation: gradient-animation 6s ease infinite;
            }

            /* --- Streamlit Component Styling --- */
            [data-testid="stTextInput"] > div > div > input {
                border-radius: 10px;
                border: 1px solid var(--color-border);
                background-color: var(--color-secondary);
                color: var(--color-text);
            }
            
            /* --- BUTTON STYLE: Animated Gradient --- */
            [data-testid="stButton"] > button {
                /* UPDATED: Use a linear gradient for the background */
                background: linear-gradient(45deg, #00aaff, #ff00aa, #00aaff);
                background-size: 300% 300%; /* Make gradient larger than button */
                color: var(--color-bg);                /* Dark text */
                font-weight: 600;
                transition: all 0.2s ease;
                width: 100%;
                border: none;
                border-radius: 10px;
                /* UPDATED: Apply new background animation */
                animation: gradient-bg-animation 6s ease infinite;
            }
            [data-testid="stButton"] > button:hover {
                /* UPDATED: Darken slightly on hover, keep shadow */
                background: linear-gradient(45deg, #0077cc, #cc0077, #0077cc);
                background-size: 300% 300%;
                animation: gradient-bg-animation 6s ease infinite;
                box-shadow: 0 0 15px var(--color-primary);
                transform: scale(1.02);
            }
            /* --- END BUTTON STYLE --- */

            [data-testid="stExpander"] {
                background: var(--color-secondary);
                border-radius: 10px;
                border: 1px solid var(--color-border);
                margin-top: 1rem;
            }
            
            /* --- Audio Recorder Styling --- */
            .stAudioRecMic {
                display: flex;
                justify-content: center;
                padding: 1rem;
            }
            audio { /* Make audio player dark-themed */
                filter: invert(1) sepia(0.5) saturate(5) hue-rotate(180deg);
                width: 100%; /* Ensure audio player fits card */
            }
        </style>
    """, unsafe_allow_html=True)

# ----------------------------------------------------------------------
# 1. DATA FETCHING FUNCTIONS (Your functional code)
# ----------------------------------------------------------------------
def fetch_range_data(query, duration_hours=1):
    
    RANGE_ENDPOINT = f"{PROMETHEUS_URL}/api/v1/query_range"
    end_time = int(time.time())
    start_time = int(time.time() - (duration_hours * 3600))

    if duration_hours <= 2:
        step = '30s'
    elif duration_hours <= 24:
        step = '5m'
    elif duration_hours <= 168: # 1 week
        step = '30m'
    else:
        step = '1h'
    
    params = {'query': query, 'start': start_time, 'end': end_time, 'step': step}
    
    try:
        response = requests.get(RANGE_ENDPOINT, params=params)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.RequestException as e:
        return None, f"Data Fetch Failed: {e}. Ensure Prometheus is running."

def fetch_instant_data(query):
    
    ENDPOINT = f"{PROMETHEUS_URL}/api/v1/query"
    params = {'query': query}
    
    try:
        response = requests.get(ENDPOINT, params=params)
        response.raise_for_status()
        return response.json(), None
    except requests.exceptions.RequestException as e:
        return None, f"Data Fetch Failed: {e}. Ensure Prometheus is running."

# ----------------------------------------------------------------------
# 2. DATA PROCESSING FUNCTION (Your functional code)
# ----------------------------------------------------------------------
def process_prometheus_data(data):
    
    if data.get('status') != 'success' or not data.get('data', {}).get('result'):
        print("No successful data received from Prometheus.")
        return pd.DataFrame()

    rows = []
    result_data = data['data'].get('result', [])
    if not result_data:
        return pd.DataFrame()

    is_matrix = data['data']['resultType'] == 'matrix'

    for result in result_data:
        metric_labels = result.get('metric', {})
        
        time_series_data = result.get('values' if is_matrix else 'value')
        
        if not is_matrix and time_series_data:
            time_series_data = [time_series_data]
        
        if not time_series_data:
            continue

        for point in time_series_data:
            if not point or len(point) != 2: continue
            timestamp, value_str = point
            try:
                utc_time = pd.to_datetime(timestamp, unit='s', utc=True)
                local_time = utc_time.tz_convert(LOCAL_TIMEZONE)
                
                row = {
                    'timestamp': local_time,
                    'value': float(value_str)
                }
                row.update(metric_labels)
                rows.append(row)
            except Exception as e:
                print(f"Error processing data point: {e}")
                
    return pd.DataFrame(rows)

# ----------------------------------------------------------------------
# 3. MAIN APPLICATION LOGIC (Your functional code)
# ----------------------------------------------------------------------
def run_query_pipeline(nl_query):
    
    if not nl_query:
        st.error("Please enter or record a query.")
        return

    # --- UI FIX: Use st.container to group all outputs ---
    # The 'glass-card' div is now *outside* the container
    
    output_container = st.container()

    try:
        output_container.info(f"Processing query: \"{nl_query}\"")
        
        if nl_query not in st.session_state.query_history:
            st.session_state.query_history.insert(0, nl_query)
            if len(st.session_state.query_history) > 10:
                st.session_state.query_history.pop()

        # 1. LLM Translation
        query_data = None
        with st.spinner("1. Calling AI Agent..."):
            query_data, error = nlp_engine.llm_generate_promql_structured(nl_query)
        
        if error:
            output_container.error(f"LLM Translation Failed: {error}")
            st.markdown('</div>', unsafe_allow_html=True) # Close the card on error
            return
        
        # --- UI FIX: Use markdown H3 for header ---
        output_container.markdown("<h3>Generated PromQL Query:</h3>", unsafe_allow_html=True)
        output_container.json(query_data)

        promql_query = query_data.get("query")
        is_valid = query_data.get("isValid", False)
        duration_hours = query_data.get("durationHours", DEFAULT_HOURS)

        if not is_valid or not promql_query or promql_query == "invalid_request":
            output_container.error("Invalid Query or Non-Metric Request. Please ask a question related to server monitoring.")
            st.markdown('</div>', unsafe_allow_html=True) # Close the card on error
            return

        # 2. Data Fetching
        data = None
        error = None
        chart_type = "bar"
        
        with st.spinner("2. Fetching data from Prometheus..."):
            is_range_query = "rate(" in promql_query or "_over_time" in promql_query
            
            if is_range_query:
                data, error = fetch_range_data(promql_query, duration_hours=duration_hours)
                chart_type = "line"
            else:
                data, error = fetch_instant_data(promql_query)
        
        if error:
            output_container.error(error)
            st.markdown('</div>', unsafe_allow_html=True) # Close the card on error
            return

        # 3. Processing and Visualization
        with st.spinner("3. Processing and visualizing data..."):
            df = process_prometheus_data(data)
            
            if not df.empty:
                # --- UI FIX: Use markdown H3 for header ---
                output_container.markdown(f"<h3>Visualization ({duration_hours}h)</h3>", unsafe_allow_html=True)
                
                fig = None
                if chart_type == "line":
                    color_key = 'instance'
                    if 'node_filesystem' in promql_query:
                        color_key = 'mountpoint'
                    elif 'node_network' in promql_query:
                        color_key = 'device'
                    if color_key not in df.columns:
                        color_key = 'instance'

                    fig = px.line(df, x='timestamp', y='value', color=color_key, title=f"Time Series: {nl_query}",
                                    hover_data={"timestamp": "|%Y-%m-%d %I:%M %p"})
                else: 
                    fig = px.bar(df, x='instance', y='value', color='job', title=f"Instant Metric: {nl_query}")
                
                # Apply dark theme to Plotly
                fig.update_layout(
                    template="plotly_dark",
                    plot_bgcolor="rgba(0, 0, 0, 0)",
                    paper_bgcolor="rgba(0, 0, 0, 0)",
                    font_color= "var(--color-text)"
                )
                fig.update_xaxes(tickformat="%Y-%m-%d\n%I:%M %p", gridcolor='rgba(255,255,255,0.2)')
                fig.update_yaxes(gridcolor='rgba(255,255,255,0.2)')
                
                output_container.plotly_chart(fig, use_container_width=True)

                with output_container.expander("Show Cleaned Data (DataFrame)"):
                    st.dataframe(df)
                with output_container.expander("Show Raw Prometheus Data (JSON)"):
                    st.code(json.dumps(data, indent=4), language="json")

            else:
                output_container.warning("Query successful, but no data was returned from Prometheus.")
        
        st.markdown('</div>', unsafe_allow_html=True) # Close the card on success

    except Exception as e:
        st.error(f"An error occurred during data processing: {e}")
        st.exception(e)
        st.markdown('</div>', unsafe_allow_html=True) # Close the card on exception

# ----------------------------------------------------------------------
# 4. STREAMLIT APPLICATION UI (Your layout, with styling applied)
# ----------------------------------------------------------------------

# --- Load CSS ---
load_css()

# --- Sidebar ---
with st.sidebar:
    st.markdown("""
    <div class="glass-card">
        🧠 Query Tips
    </div>
""", unsafe_allow_html=True)
    st.markdown("""
    - Ask about **CPU**, **memory**, **disk**, or **network**.
    - Include time ranges like "**last 6 hours**" or "**past 3 days**".
    - Try aggregations like "**average**", "**minimum**", or "**maximum**".
    ---
    *Example: "What's the average memory usage over the past day?"*
    """)
    

    st.markdown("""
    <div class="glass-card">
        Prometheus Status.
    </div>
""", unsafe_allow_html=True)
    try:
        health_check = requests.get(f"{PROMETHEUS_URL}/api/v1/status/runtimeinfo", timeout=2)
        if health_check.status_code == 200:
            st.success("✅ Prometheus is running")
        else:
            st.warning(f"⚠️ Prometheus returned status {health_check.status_code}")
    except Exception:
        st.error("❌ Prometheus connection failed")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="glass-card">
        📜 Query History
    </div>
""", unsafe_allow_html=True)
    for i, q in enumerate(st.session_state.query_history):
        st.markdown(f"**{i+1}.** {q}")
    st.markdown('</div>', unsafe_allow_html=True)

# --- Main Page ---
# --- UI FIX: Put title INSIDE a glass card using raw HTML ---
# This ensures the title and text are *inside* the div, not siblings to it.
st.markdown("""
    <div class="glass-card">
        <h1>Natural Language to PromQL Visualizer</h1>
        <p class="stText">Ask a question about server metrics. The AI will translate it to PromQL and visualize the result.</p>
    </div>
""", unsafe_allow_html=True)

# --- UI FIX: Wrap inputs in SEPARATE glass cards ---

# --- CARD 1: TEXT INPUT ---

with st.container():
    st.markdown("<h3>Option 1: Ask Your Monitoring Question in English:</h3>", unsafe_allow_html=True)
    
    nl_query_text = st.text_input(
        "", 
        "eg: Show me the average CPU utilization over the last 6 hours.",
        label_visibility="collapsed"
    )

    text_query_to_run = None
    if st.button("Translate and Visualize Text", use_container_width=True, type="primary"):
        text_query_to_run = nl_query_text
st.markdown('</div>', unsafe_allow_html=True) # Close glass card for Option 1

# --- EXECUTION BLOCK 1: TEXT OUTPUT ---
# Run the text pipeline *immediately* after its card
if text_query_to_run:
    run_query_pipeline(text_query_to_run)

# --- CARD 2: VOICE INPUT ---

with st.container():
    st.markdown("<h3>Option 2: Record Your Query</h3>", unsafe_allow_html=True)
    st.markdown('<div class="stAudioRecMic">', unsafe_allow_html=True) # Center the mic
    wav_audio_data = st_audiorec()
    st.markdown('</div>', unsafe_allow_html=True)

    audio_query_to_run = None
    if wav_audio_data is not None:
        st.audio(wav_audio_data, format='audio/wav')
        
        if st.button("Translate and Visualize Voice", use_container_width=True, type="primary"):
            audio_query_to_run = wav_audio_data
st.markdown('</div>', unsafe_allow_html=True) # Close glass card for Option 2

# --- EXECUTION BLOCK 2: VOICE OUTPUT ---
# Run the voice pipeline *after* its card
if audio_query_to_run:
    transcribed_text = None
    with st.spinner("Transcribing audio..."):
        transcribed_text, error = nlp_engine.transcribe_audio_to_text(audio_query_to_run)
    
    if error:
        # Create a card for the error
        
        st.error(f"Audio Transcription Failed: {error}")
        st.markdown('</div>', unsafe_allow_html=True)
    elif transcribed_text:
        
        st.success(f"Transcription: \"{transcribed_text}\"")
        st.markdown('</div>', unsafe_allow_html=True)
        # Run the pipeline with the transcribed text
        run_query_pipeline(transcribed_text)
    else:
        
        st.error("Transcription returned no text or empty audio.")
        st.markdown('</div>', unsafe_allow_html=True)