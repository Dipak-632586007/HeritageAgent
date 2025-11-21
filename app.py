import streamlit as st
import google.generativeai as genai
from PIL import Image
import os
import io
from dotenv import load_dotenv
import wikipediaapi
import requests
import json
from datetime import datetime
import time # Import kept, but calls are removed/commented

# -------------------------------------------------
# CONFIGURATION
# -------------------------------------------------
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Check if API key is available and configure
if GEMINI_API_KEY:
    try:
        # Configuration uses the environment variable
        genai.configure(api_key=GEMINI_API_KEY)
        GEMINI_AVAILABLE = True
    except Exception as e:
        # In a real app, you might want to log this error
        # st.error(f"Failed to configure Gemini API: {e}") 
        GEMINI_AVAILABLE = False
else:
    GEMINI_AVAILABLE = False
    
# Set page config
st.set_page_config(page_title="Heritage AI Explorer", layout="wide", page_icon="🏛️")

# Wikipedia Setup
wiki = wikipediaapi.Wikipedia(
    language="en",
    user_agent="heritage-ai-app/1.0"
)

# -------------------------------------------------
# SESSION STATE
# -------------------------------------------------
for key in ["uploaded_file_data", "camera_image_bytes", "camera_enabled", "analysis_history", "current_analysis"]:
    if key not in st.session_state:
        if key == "analysis_history":
            st.session_state[key] = []
        elif key == "current_analysis":
            st.session_state[key] = None
        else:
            st.session_state[key] = None if key != "camera_enabled" else False

def clear_inputs():
    st.session_state.uploaded_file_data = None
    st.session_state.camera_image_bytes = None
    st.session_state.camera_enabled = False
    st.session_state.current_analysis = None
    st.rerun()

def save_to_history(place_name, analysis_data):
    """Save analysis to history"""
    history_item = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "place_name": place_name,
        "data": analysis_data
    }
    st.session_state.analysis_history.append(history_item)
    # Keep only last 10 analyses
    if len(st.session_state.analysis_history) > 10:
        st.session_state.analysis_history = st.session_state.analysis_history[-10:]

# -------------------------------------------------
# ENHANCED UI DESIGN (CSS STYLES)
# -------------------------------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Inter:wght@300;400;500;600&display=swap');
    
    * {
        font-family: 'Inter', sans-serif;
    }
    
    .main-title {
        font-family: 'Playfair Display', serif;
        font-size: 3.5rem;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    
    .sub-title {
        text-align: center;
        color: #6c757d;
        font-size: 1.2rem;
        margin-bottom: 2rem;
        font-weight: 300;
    }
    
    .glass-card {
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
        border-radius: 20px;
        padding: 25px;
        border: 1px solid rgba(255, 255, 255, 0.3);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        margin-bottom: 20px;
    }
    
    .dark-card {
        background: linear-gradient(135deg, #2c3e50 0%, #3498db 100%);
        color: white;
        border-radius: 15px;
        padding: 20px;
        margin-bottom: 20px;
    }
    
    .metric-card {
        background: white;
        border-radius: 12px;
        padding: 15px;
        border-left: 4px solid #667eea;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .section-header {
        font-family: 'Playfair Display', serif;
        color: #2c3e50;
        font-size: 1.5rem;
        margin-bottom: 1rem;
        border-bottom: 2px solid #e9ecef;
        padding-bottom: 0.5rem;
    }
    
    .report { 
        line-height: 1.8; 
        font-size: 17px; 
        background: rgba(255, 255, 255, 0.9);
        padding: 25px;
        border-radius: 20px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.05);
    }
    
    .ask-card { 
        background: #0f172a; 
        color: white; 
        padding: 18px; 
        border-radius: 15px; 
    }
    
    /* Custom Streamlit adjustments for better look */
    .stButton > button {
        border-radius: 10px;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
    }
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='main-title'>🏛️ Heritage AI Explorer</div>", unsafe_allow_html=True)
st.markdown("<div class='sub-title'>Upload an image and explore detailed heritage knowledge</div>", unsafe_allow_html=True)

# -------------------------------------------------
# ENHANCED SIDEBAR
# -------------------------------------------------
with st.sidebar:
    st.markdown("<div class='dark-card'>", unsafe_allow_html=True)
    st.markdown("### ⚙️ Analysis Settings")
    
    if not GEMINI_AVAILABLE:
        st.error("API Key missing or invalid. Core analysis features disabled.")
        
    language = st.selectbox("Language", ["English", "Hindi", "Marathi", "Tamil", "Telugu", "French", "Spanish", "German", "Japanese"], disabled=not GEMINI_AVAILABLE)
    analysis_depth = st.select_slider("Analysis Depth", options=["Brief", "Standard", "Detailed", "Comprehensive"], value="Detailed", disabled=not GEMINI_AVAILABLE)
    max_tokens = st.slider("Response Length", 1000, 8000, 5000, 500, disabled=not GEMINI_AVAILABLE)
    
    # Additional settings
    include_timeline = st.checkbox("📅 Include Timeline", value=True, disabled=not GEMINI_AVAILABLE)
    include_architecture = st.checkbox("🏗️ Architectural Details", value=True, disabled=not GEMINI_AVAILABLE)
    include_cultural = st.checkbox("🎭 Cultural Context", value=True, disabled=not GEMINI_AVAILABLE)
    include_conservation = st.checkbox("🔧 Conservation Status", value=True, disabled=not GEMINI_AVAILABLE)
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Analysis History
    if st.session_state.analysis_history:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### 📚 Recent Analyses")
        for i, item in enumerate(reversed(st.session_state.analysis_history[-5:])):
            if st.button(f"{item['place_name']} - {item['timestamp']}", key=f"hist_{i}", use_container_width=True):
                # Load saved analysis into current view
                st.session_state.current_analysis = item
        st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------------------------
# ENHANCED INPUT AREA
# -------------------------------------------------
col1, col2 = st.columns([1,1])

with col1:
    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
    st.markdown("### 📷 Image Input")
    
    tab1, tab2 = st.tabs(["📁 Upload", "📸 Camera"])
    
    with tab1:
        uploaded_file = st.file_uploader("Choose heritage site image", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")
        if uploaded_file:
            st.session_state.uploaded_file_data = uploaded_file
            st.session_state.camera_image_bytes = None
    
    with tab2:
        cam_label = "📸 Open Camera" if not st.session_state.camera_enabled else "❌ Close Camera"
        if st.button(cam_label, use_container_width=True, disabled=not GEMINI_AVAILABLE):
            st.session_state.camera_enabled = not st.session_state.camera_enabled
            st.rerun()
        
        camera_capture = st.camera_input("Take a picture of heritage site", label_visibility="collapsed") if st.session_state.camera_enabled else None
        if camera_capture:
            st.session_state.camera_image_bytes = camera_capture.getvalue()
            st.session_state.uploaded_file_data = None
    
    col1a, col1b = st.columns(2)
    with col1a:
        if st.button("🧹 Clear All", use_container_width=True):
            clear_inputs()
    with col1b:
        if st.button("💾 Save Analysis", use_container_width=True, disabled=st.session_state.current_analysis is None):
            if st.session_state.current_analysis:
                save_to_history(
                    st.session_state.current_analysis.get('place_name', 'Unknown'),
                    st.session_state.current_analysis
                )
                st.success("Analysis saved to history!")
    st.markdown("</div>", unsafe_allow_html=True)

with col2:
    st.markdown("<div class='dark-card'>", unsafe_allow_html=True)
    st.markdown("### 💬 Heritage Inquiry")
    
    # Predefined questions for quick access
    quick_questions = st.selectbox(
        "Quick Questions:",
        [
            "Custom Question...",
            "Tell me about the architectural style",
            "What is the historical significance?",
            "Who built this and when?",
            "What cultural importance does it hold?",
            "Current conservation status and challenges",
            "Hidden secrets and lesser-known facts"
        ], disabled=not GEMINI_AVAILABLE
    )
    
    if quick_questions == "Custom Question...":
        user_question = st.text_area("Your question:", height=120, placeholder="Ask about architecture, history, cultural significance, restoration efforts, or any specific aspect...", disabled=not GEMINI_AVAILABLE)
    else:
        # Use the selected question as the initial value
        user_question = st.text_area("Your question:", value=quick_questions, height=120, disabled=not GEMINI_AVAILABLE)
    
    st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------------------------
# IMAGE PROCESSING
# -------------------------------------------------
image = None

if st.session_state.uploaded_file_data:
    # Use uploaded file data
    image = Image.open(st.session_state.uploaded_file_data)
elif st.session_state.camera_image_bytes:
    # Use camera capture bytes
    image = Image.open(io.BytesIO(st.session_state.camera_image_bytes))


# -------------------------------------------------
# ENHANCED AI LOGIC WITH MULTIPLE DATA SOURCES
# -------------------------------------------------
def get_wikidata_info(place_name):
    """Simulate structured data retrieval - REMOVED DELAY for quick response"""
    # time.sleep(0.1) # Removed/Commented
    return f"Structured data from Wikidata about the construction, founder, and official ID for {place_name}"

def get_geographic_context(place_name):
    """Simulate geographic data retrieval - REMOVED DELAY for quick response"""
    # time.sleep(0.1) # Removed/Commented
    return f"Precise geographic coordinates, local climate influence, and nearby significant sites for {place_name}"

def analyze_heritage_significance(place_name, model):
    """Simulate detailed significance analysis using the model on a simpler prompt"""
    significance_prompt = f"""
    Analyze the heritage significance of {place_name} considering:
    1. UNESCO World Heritage criteria applicability
    2. Cultural and historical importance
    3. Architectural uniqueness
    4. Current preservation status
    
    Provide a detailed assessment in concise bullet points.
    """
    try:
        # NOTE: Using the model passed from the main block
        response = model.generate_content(significance_prompt)
        return response.text
    except Exception as e:
        return f"Heritage significance analysis unavailable: {e}"


if image:
    # Display image with enhancements
    col_img1, col_img2 = st.columns([2, 1])
    
    with col_img1:
        st.image(image, use_container_width=True, caption="Heritage Site Image")
    
    with col_img2:
        st.markdown("<div class='metric-card'>", unsafe_allow_html=True)
        st.metric("Image Status", "✅ Ready for Analysis")
        st.metric("Analysis Mode", analysis_depth)
        st.metric("Output Language", language)
        st.markdown("</div>", unsafe_allow_html=True)

    if st.button("🔍 Launch Comprehensive Analysis", use_container_width=True, type="primary", disabled=not GEMINI_AVAILABLE):
        if not GEMINI_AVAILABLE:
            st.error("Cannot launch analysis: Gemini API is not configured.")
        else:
            status_placeholder = st.empty()
            progress_bar = st.progress(0)
            
            with status_placeholder.container():
                st.info("🕵️ Starting multi-source analysis...")
            
            try:
                # ------------------------------------------------
                # CORE FUNCTIONALITY: Use the high-quality model (gemini-2.5-pro)
                # ------------------------------------------------
                model = genai.GenerativeModel("gemini-2.5-pro") 

                # Step 1 — Advanced Place Identification (20%)
                progress_bar.progress(10)
                status_placeholder.info("1/5: 📸 Performing visual identification...")
                # time.sleep(0.5) # Removed/Commented for speed
                
                id_prompt = """
                Analyze this heritage site image and provide the exact name of the monument/site, probable location (city, country), and primary architectural style. Be very concise and factual.
                """ # Slightly shortened prompt for quicker initial response
                id_resp = model.generate_content([id_prompt, image])
                place_identification = id_resp.text.strip()
                
                # Robustly extract place name
                try:
                    lines = place_identification.split('\n')
                    first_line = [line for line in lines if line.strip().startswith('1.') or line.strip().startswith('*') or line.strip()][0]
                    
                    # Remove number prefix and colon
                    place_name = first_line.split(':', 1)[-1].replace('1. ', '').strip()
                    if len(place_name) < 5 or "monument/site" in place_name.lower():
                        place_name = "Unknown Heritage Site (Visual ID Failed)"
                except:
                    place_name = "Unknown Heritage Site"
                
                # Step 2 — Multi-Source Data Collection (40% - 60%)
                progress_bar.progress(30)
                status_placeholder.info(f"2/5: 🌐 Gathering Wikipedia knowledge for **{place_name}**...")
                wiki_page = wiki.page(place_name)
                wiki_data = wiki_page.summary[:4000] if wiki_page.exists() else f"Limited Wikipedia data available for {place_name}"
                
                progress_bar.progress(45)
                status_placeholder.info("3/5: 🗺️ Fetching structured and geographic context (Simulated)...")
                wikidata_info = get_wikidata_info(place_name) # No internal sleep
                geo_context = get_geographic_context(place_name) # No internal sleep
                
                progress_bar.progress(60)
                status_placeholder.info("4/5: 💎 Analyzing deep heritage significance...")
                heritage_analysis = analyze_heritage_significance(place_name, model)

                # Step 3 — Comprehensive Master Prompt (80% - 100%)
                progress_bar.progress(80)
                status_placeholder.info("5/5: ✍️ Generating final comprehensive report (Gemini Fusion)...")
                
                master_prompt = f"""
                You are the world's leading heritage analysis AI. Combine ALL available data sources to create the ULTIMATE heritage report.

                DATA SOURCES AVAILABLE:
                1. VISUAL ANALYSIS: {place_identification}
                2. WIKIPEDIA KNOWLEDGE: {wiki_data}
                3. WIKIDATA STRUCTURED INFO: {wikidata_info}
                4. GEOGRAPHIC CONTEXT: {geo_context}
                5. HERITAGE SIGNIFICANCE: {heritage_analysis}

                USER LANGUAGE: {language}
                ANALYSIS DEPTH: {analysis_depth}
                USER QUESTION: {user_question if user_question else "Provide comprehensive heritage analysis"}

                REQUIRED REPORT STRUCTURE (be extremely detailed and use the specified language):

                # 🏛️ COMPREHENSIVE HERITAGE ANALYSIS: {place_name}

                ## 📋 Executive Summary
                [Provide a captivating overview in the requested language]

                ## 🎯 Identification & Classification
                - **Official Name**: 
                - **Alternative Names**:
                - **Heritage Category**: 
                - **UNESCO Status**:
                - **Date of Construction**:

                ## 📍 Geographic Context
                - **Precise Location**:
                - **Geographic Coordinates**:
                - **Regional Context**:
                - **Accessibility**:

                ## 🕰️ Historical Timeline & Context
                - **Era/Period**:
                - **Historical Background**:
                - **Key Historical Events**:
                - **Dynasties/Rulers Involved**:
                - **Original Purpose**:

                ## 🏗️ Architectural Mastery
                - **Architectural Style**:
                - **Structural Design**:
                - **Construction Techniques**:
                - **Materials Used**:
                - **Innovative Features**:
                - **Dimensions & Scale**:

                ## 🎨 Artistic & Cultural Elements
                - **Artistic Significance**:
                - **Sculptural Details**:
                - **Inscriptions & Calligraphy**:
                - **Symbolic Elements**:
                - **Cultural Influences**:

                ## 👑 Socio-Political Context
                - **Patronage System**:
                - **Political Significance**:
                - **Social Impact**:
                - **Religious/Spiritual Role**:

                ## 🔍 Technical Analysis
                - **Engineering Marvels**:
                - **Acoustical Properties**:
                - **Environmental Adaptations**:
                - **Preservation Techniques**:

                ## 💎 Hidden Secrets & Lesser-Known Facts
                - **Mysteries & Legends**:
                - **Recent Discoveries**:
                - **Unexplained Phenomena**:
                - **Archaeological Findings**:

                ## 🛡️ Conservation Status
                - **Current Condition**:
                - **Restoration History**:
                - **Conservation Challenges**:
                - **Preservation Efforts**:
                - **Threats & Risks**:

                ## 🎯 Direct Answer to User Query
                [Comprehensive response to user's specific question]

                ## 📊 Comparative Analysis
                - **Similar Sites Worldwide**:
                - **Unique Differentiators**:
                - **Global Significance**:

                ## 🚀 Visitor Experience
                - **Best Time to Visit**:
                - **Guided Tour Insights**:
                - **Photography Tips**:
                - **Cultural Etiquette**:

                Format with rich emojis and ensure extreme detail in every section, using the requested language.
                """

                final_resp = model.generate_content(
                    master_prompt,
                    generation_config={
                        "max_output_tokens": max_tokens,
                        "temperature": 0.1,
                        "top_p": 0.8
                    }
                )

                progress_bar.progress(100)
                status_placeholder.success(f"🎉 Analysis Complete: {place_name}")

                # Store current analysis
                st.session_state.current_analysis = {
                    'place_name': place_name,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'analysis': final_resp.text,
                    'visual_analysis': place_identification,
                    'wiki_summary': wiki_data[:1000] + "..." if len(wiki_data) > 1000 else wiki_data
                }

                # Display results
                st.markdown("---")
                st.markdown(f"<div class='section-header'>🎉 Analysis Complete: {place_name}</div>", unsafe_allow_html=True)
                
                # Create tabs for different view modes
                tab1, tab2, tab3 = st.tabs(["📖 Full Report", "🔍 Key Insights", "📊 Summary"])

                with tab1:
                    st.markdown("<div class='report'>", unsafe_allow_html=True)
                    st.markdown(final_resp.text)
                    st.markdown("</div>", unsafe_allow_html=True)

                with tab2:
                    st.markdown("### 🗝️ Core Identification")
                    st.code(place_identification, language='markdown')
                    st.markdown("### 🌐 Data Snippets")
                    st.info(f"**Wikipedia Summary**: {st.session_state.current_analysis['wiki_summary']}")
                    st.info(f"**Geographic Context**: {geo_context}")
                    st.info(f"**Significance Analysis**: {heritage_analysis}")

                with tab3:
                    st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
                    st.markdown("### 📅 Historical Timeline (Simulated)")
                    st.markdown("""
                    - **Construction Period**: Based on architectural analysis
                    - **Major Renovations**: Historical restoration events
                    - **Heritage Recognition**: UNESCO or national listing
                    - **Recent Conservation**: Current preservation efforts
                    """)
                    st.markdown("</div>", unsafe_allow_html=True)

            except Exception as e:
                progress_bar.progress(100)
                status_placeholder.error(f"❌ Analysis failed: {str(e)}")
                st.info("Please ensure your GEMINI_API_KEY is correct and try again.")

else:
    # Enhanced landing page when no image is uploaded
    st.markdown("---")
    col_info1, col_info2, col_info3 = st.columns(3)
    
    with col_info1:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### 🌟 How It Works")
        st.markdown("""
        1. **Upload** a heritage site image or **use the camera**.
        2. **Ask** specific questions or select a **quick question**.
        3. **Launch** the comprehensive analysis.
        4. **Receive** a detailed report **powered by Gemini 2.5 Pro**.
        """)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col_info2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### 📚 Data Sources")
        st.markdown("""
        - **Gemini 2.5 Pro**: Core reasoning and visual analysis.
        - **Wikipedia**: Historical and general context.
        - **Wikidata**: Structured data (simulated).
        - **Geographic Info**: Location context (simulated).
        - Architectural & Conservation Records (inferred).
        """)
        st.markdown("</div>", unsafe_allow_html=True)
    
    with col_info3:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("### 🎯 Analysis Features")
        st.markdown("""
        - Multi-source data fusion.
        - **Detailed** Architectural analysis.
        - **Deep** Historical context.
        - Conservation status assessment.
        - Cultural significance.
        - Visitor guidance.
        """)
        st.markdown("</div>", unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("<div style='text-align: center; color: #6c757d;'>🔍 Heritage AI Explorer v2.1 | Powered by Gemini AI & Multiple Data Sources</div>", unsafe_allow_html=True)
