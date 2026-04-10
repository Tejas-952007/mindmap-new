"""
app.py – MindMap: Professional Student Psychological Health Assessment
Clean, modern UI with enhanced mobile responsiveness
"""
import streamlit as st
import os
import sys
import importlib

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from utils.translations import t, LANGUAGE_OPTIONS

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="MindMap – Student Psychological Health",
    page_icon="",
    layout="wide",
    initial_sidebar_state="collapsed",  # Better for mobile
    menu_items={
        "Get Help": None,
        "Report a bug": None,
        "About": "MindMap – Student Psychological Health Assessment | NMIET, Talegaon, Pune (PCET & NMVPM)"
    }
)

# ── Load CSS ──────────────────────────────────────────────────
def load_css():
    css_path = os.path.join(ROOT, "assets", "style.css")
    if os.path.exists(css_path):
        with open(css_path) as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css()

# ── Session state defaults ────────────────────────────────────
defaults = {
    "answers": {}, "scores": {}, "predictions": {}, "recs": {},
    "submitted": False, "current_section": 0, "nav_page": "Home",
    "teacher_df": None,
    "lang": "en",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

lang = st.session_state.lang

import base64

def get_base64_img(img_path):
    import base64
    if os.path.exists(img_path):
        with open(img_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    return ""

LOGO_B64 = get_base64_img(os.path.join(ROOT, "assets", "logo.jpg"))

# ── Mobile Header ─────────────────────────────────────────────
st.markdown(f"""
<div class="mobile-header">
    <div class="logo-container">
        <img src="data:image/jpeg;base64,{LOGO_B64}" class="logo-img">
        <span class="logo-text">MindMap</span>
    </div>
    <div class="mobile-menu-btn" onclick="toggleSidebar()">
        <span></span>
        <span></span>
        <span></span>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Sidebar (Desktop only) ────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div class="sidebar-brand">
        <img src="data:image/jpeg;base64,{LOGO_B64}" class="sidebar-logo-img">
        <h1>MindMap</h1>
        <p>Psychological Health Assessment</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Language Selector
    st.markdown('<div class="sidebar-section-title">🌐 Language</div>', unsafe_allow_html=True)
    lang_names = list(LANGUAGE_OPTIONS.keys())
    lang_codes = list(LANGUAGE_OPTIONS.values())
    current_idx = lang_codes.index(lang) if lang in lang_codes else 0
    
    def _on_sidebar_lang_change():
        new_code = LANGUAGE_OPTIONS[st.session_state.lang_selector]
        if new_code != st.session_state.lang:
            st.session_state.lang = new_code
    
    st.selectbox(
        "Select Language",
        options=lang_names,
        index=current_idx,
        key="lang_selector",
        label_visibility="collapsed",
        on_change=_on_sidebar_lang_change
    )
    
    st.markdown("---")
    
    # Navigation
    st.markdown('<div class="sidebar-section-title">📍 Navigation</div>', unsafe_allow_html=True)
    
    NAV_PAGES = [
        ("nav_home", "Home"),
        ("nav_global", "Insights"),
        ("nav_assessment", "Assessment"),
        ("nav_results", "Results"),
        ("nav_report", "Report"),
        ("nav_parent", "Parent"),
        ("nav_teacher", "Teacher"),
    ]
    
    for key_str, page_key in NAV_PAGES:
        is_active = st.session_state.nav_page == page_key
        label = f"{t(key_str, lang)}"
        btn_type = "primary" if is_active else "secondary"
        
        # Custom styling for nav buttons
        if st.button(label, key=f"nav_{page_key}", use_container_width=True, type=btn_type):
            st.session_state.nav_page = page_key
            st.rerun()
    
    st.markdown("---")
    
    # Status Card
    if st.session_state.submitted:
        name = st.session_state.answers.get("name", "Student")
        health = st.session_state.scores.get("overall_health", 0)
        color_class = "status-good" if health >= 70 else "status-warning" if health >= 45 else "status-danger"
        
        st.markdown(f"""
        <div class="status-card {color_class}">
            <div class="status-header">{name}</div>
            <div class="status-score">Score: {health}/100</div>
            <div class="status-bar">
                <div class="status-fill" style="width: {health}%"></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="status-card status-info">
            <div class="status-header">ℹ️ Assessment Pending</div>
            <p style="font-size: 0.8rem; margin: 0;">Take the assessment to see your results here</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="sidebar-footer">
        <small>⚠️ This tool is for screening purposes only and does not replace professional clinical diagnosis.</small>
    </div>
    """)

# ── Top Navigation (Modern Horizontal) ─────────────────────────
NAV_PAGES = [
    ("nav_home", "Home"),
    ("nav_global", "Insights"),
    ("nav_assessment", "Assessment"),
    ("nav_results", "Results"),
    ("nav_report", "Report"),
    ("nav_parent", "Parent"),
    ("nav_teacher", "Teacher"),
]

# Create top nav — logo + pages + language
cols = st.columns([1.6, 1, 1, 1, 1, 1, 1, 1, 1.2])  # logo | 7 pages | lang

# ── Logo column (always visible) ──────────────────────────────
with cols[0]:
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:10px;padding:4px 6px;">
        <img src="data:image/jpeg;base64,{LOGO_B64}"
             style="height:34px;width:34px;object-fit:cover;
                    border-radius:9px;
                    border:2px solid rgba(99,102,241,0.35);
                    box-shadow:0 0 14px rgba(79,70,229,0.25);">
        <span style="font-family:'Space Grotesk',sans-serif;
                     font-size:1.05rem;font-weight:700;
                     background:linear-gradient(135deg,#C7D2FE,#818CF8);
                     -webkit-background-clip:text;
                     -webkit-text-fill-color:transparent;
                     white-space:nowrap;">MindMap</span>
    </div>
    """, unsafe_allow_html=True)

# ── Page nav buttons ──────────────────────────────────────────
for col, (key_str, page_key) in zip(cols[1:-1], NAV_PAGES):
    with col:
        is_active = st.session_state.nav_page == page_key
        label = f"{t(key_str, lang)}"
        btn_type = "primary" if is_active else "secondary"
        if st.button(label, key=f"top_nav_{page_key}",
                     use_container_width=True, type=btn_type):
            st.session_state.nav_page = page_key
            st.rerun()

# Language selector in last column
with cols[-1]:
    lang_options = list(LANGUAGE_OPTIONS.keys())
    current_lang_idx = list(LANGUAGE_OPTIONS.values()).index(lang)
    
    def _on_top_lang_change():
        new_code = LANGUAGE_OPTIONS[st.session_state.top_lang]
        if new_code != st.session_state.lang:
            st.session_state.lang = new_code
    
    st.selectbox(
        "🌐",
        options=lang_options,
        index=current_lang_idx,
        key="top_lang",
        label_visibility="collapsed",
        on_change=_on_top_lang_change
    )

st.markdown("<hr class='nav-divider'>", unsafe_allow_html=True)

# ── Page loader ───────────────────────────────────────────────
def _load_page(module_name: str):
    full_name = f"page_modules.{module_name}"
    if full_name in sys.modules:
        mod = importlib.reload(sys.modules[full_name])
    else:
        mod = importlib.import_module(full_name)
    return mod

def _populate_demo_student_state():
    """Fill session state with high-quality sample data for dashboard preview."""
    st.session_state.answers = {
        "name": "Arjun Sharma",
        "gender": "Male",
        "age": 21,
        "academic_year": "Third Year",
        "course": "B.E. Computer Science",
        "pune_area": "Kothrud",
    }
    st.session_state.scores = {
        "stress_index": 0.58,
        "anxiety_level": 62,
        "motivation_score": 48,
        "overall_health": 54,
    }
    st.session_state.predictions = {
        "at_risk_flag": 0,
        "anxiety_risk": 1,
        "depression_risk": 0,
        "stress_alert": 1,
        "learning_mode_confidence": 88.5,
    }
    st.session_state.recs = {
        "learning_mode": "Hybrid",
        "learning_mode_icon": "",
        "learning_mode_desc": "Based on your balanced focus and social interaction levels, a Mix of Online & Offline (Hybrid) lectures is ideal for your current psychological state.",
        "archetype_name": "The High-Pressure Performer",
        "archetype_emoji": "",
        "archetype_color": "#F59E0B",
        "archetype_desc": "You have very high standards for yourself. While this drives your success, it also contributes to significant overwhelm during exam season.",
        "strengths": ["Leadership", "Analytical Thinking", "Public Speaking"],
        "areas_to_improve": ["Time Management", "Self-Compassion", "Sleep Schedule"],
        "daily_routine": "07:30 AM Wake up & Mindfulness | 09:00 AM Focused Deep Work (Study) | 12:30 PM Social Lunch | 03:00 PM Interactive Learning | 07:00 PM Gentle Exercise | 10:30 PM Digital Detox",
        "stress_tips": ["Try Box Breathing for 2 mins", "Practice Guided Visualization", "Take a walk in Saras Baug"],
        "books": ["Atomic Habits by James Clear", "Deep Work by Cal Newport"],
        "games": ["Sudoku", "Mental Chess"],
        "edtech": ["MasterClass", "Coursera"],
        "study_strategy": ["Use the Pomodoro Technique (50 min work / 10 min break)", "Active Recall using flashcards"],
        "roadmap": {
            "30_days": ["Establish 7-hour sleep cycle", "Join one peer-support group"],
            "60_days": ["Reduce daily screen time to 3 hours", "Complete one stress-management workshop"],
            "90_days": ["Achieve consistent 80+ health score", "Maintain improved SGPA momentum"]
        }
    }
    st.session_state.submitted = True
    st.rerun()

def _require_assessment():
    st.markdown("""
    <div class="require-card">
        <div class="require-icon">📋</div>
        <h2>Complete Assessment Required</h2>
        <p>Please take the psychological assessment to view your personalized results and recommendations.</p>
        <div class="require-buttons">
    """, unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🚀 Start Assessment", use_container_width=True, type="primary"):
            st.session_state.nav_page = "Assessment"
            st.rerun()
    with col2:
        if st.button("👁️ Preview Demo", use_container_width=True):
            _populate_demo_student_state()

# ── Routing ───────────────────────────────────────────────────
page = st.session_state.get("nav_page", "Home")

try:
    if page == "Home":
        _load_page("page_01_information").show(lang=lang)
    elif page == "Insights":
        _load_page("page_02_global_context").show(lang=lang)
    elif page == "Assessment":
        _load_page("page_03_assessment").show(lang=lang)
    elif page == "Results":
        if not st.session_state.submitted:
            _require_assessment()
        else:
            _load_page("page_04_results").show(lang=lang)
    elif page == "Report":
        if not st.session_state.submitted:
            _require_assessment()
        else:
            _load_page("page_05_report").show(lang=lang)
    elif page == "Parent":
        _load_page("page_06_parent_view").show(lang=lang)
    elif page == "Teacher":
        _load_page("page_07_teacher_view").show(lang=lang)
    else:
        st.error(f"Unknown page: {page}")
except Exception as e:
    st.error(f"Error loading page: {e}")
    st.info("Please ensure all page modules exist in the /page_modules/ directory")