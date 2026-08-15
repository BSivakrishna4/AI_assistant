import os
import streamlit as st

SUPPORTED_ROLES = [
    "Python Developer",
    "Java Developer",
    "AI Engineer",
    "Data Analyst",
    "Cloud/DevOps Engineer"
]

SUPPORTED_MODES = [
    "Practice Mode",
    "Mock Interview Mode"
]

def get_api_key() -> str:
    """
    Retrieve Gemini API key from streamlit secrets, environment variable, 
    or session state fallback.
    """
    # 1. Try Streamlit Secrets
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return st.secrets["GEMINI_API_KEY"].strip()
    except Exception:
        pass

    # 2. Try OS Environment variable
    env_key = os.environ.get("GEMINI_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()

    # 3. Try Session State (user manually entered in UI if not configured in secrets)
    if "custom_api_key" in st.session_state and st.session_state["custom_api_key"]:
        return st.session_state["custom_api_key"].strip()

    return ""

def init_session_state():
    """Initialize Streamlit session state variables for interview tracking."""
    defaults = {
        "candidate_name": "",
        "selected_role": SUPPORTED_ROLES[0],
        "interview_mode": SUPPORTED_MODES[0],
        "interview_started": False,
        "current_question_index": 0,
        "total_questions": 5,
        "questions": [],
        "answers": [],
        "evaluations": [],
        "topics": [],
        "interview_completed": False,
        "final_summary": None,
        "custom_api_key": ""
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val

def reset_interview_state():
    """Reset session state to start a fresh interview."""
    st.session_state["interview_started"] = False
    st.session_state["current_question_index"] = 0
    st.session_state["questions"] = []
    st.session_state["answers"] = []
    st.session_state["evaluations"] = []
    st.session_state["topics"] = []
    st.session_state["interview_completed"] = False
    st.session_state["final_summary"] = None

def calculate_average_score(scores: list) -> float:
    """Calculate the average score rounded to 1 decimal place."""
    valid_scores = [float(s) for s in scores if isinstance(s, (int, float))]
    if not valid_scores:
        return 0.0
    return round(sum(valid_scores) / len(valid_scores), 1)
