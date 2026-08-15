import os
import json
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
HISTORY_FILE = os.path.join(DATA_DIR, "interview_history.json")

def _ensure_data_file_exists():
    """Ensure data directory and history JSON file exist and are non-empty."""
    try:
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR, exist_ok=True)
        if not os.path.exists(HISTORY_FILE) or os.path.getsize(HISTORY_FILE) == 0:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump([], f)
    except Exception as e:
        print(f"Storage Initialization Error: {e}")

def load_history() -> list:
    """Load interview history safely from JSON file."""
    try:
        _ensure_data_file_exists()
        if not os.path.exists(HISTORY_FILE):
            return []
        
        if os.path.getsize(HISTORY_FILE) == 0:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump([], f)
            return []

        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except json.JSONDecodeError as e:
        print(f"Warning: Corrupted interview history JSON detected: {e}")
        # Create a backup of the corrupted file before recovering safely
        try:
            bak_file = f"{HISTORY_FILE}.bak"
            if os.path.exists(HISTORY_FILE):
                os.replace(HISTORY_FILE, bak_file)
                print(f"Corrupted history backed up to {bak_file}")
            _ensure_data_file_exists()
        except Exception as bak_err:
            print(f"Error creating backup file: {bak_err}")
        return []
    except Exception as e:
        print(f"Error loading interview history: {e}")
        return []

def save_interview(record: dict) -> bool:
    """
    Save an interview record to JSON history.
    Adds a timestamp if not present.
    Returns True on success, False otherwise.
    """
    try:
        _ensure_data_file_exists()
        history = load_history()
        
        if "timestamp" not in record or not record["timestamp"]:
            record["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
        history.append(record)
        
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        return True
    except IOError as e:
        print(f"Error saving interview record: {e}")
        return False

def delete_interview(index: int) -> bool:
    """
    Delete an interview record at the specified index from JSON history.
    Returns True on success, False otherwise.
    """
    try:
        _ensure_data_file_exists()
        history = load_history()
        if 0 <= index < len(history):
            history.pop(index)
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2, ensure_ascii=False)
            return True
        return False
    except IOError as e:
        print(f"Error deleting interview record: {e}")
        return False

def clear_all_history() -> bool:
    """
    Clear all interview records from JSON history.
    Returns True on success, False otherwise.
    """
    try:
        _ensure_data_file_exists()
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2, ensure_ascii=False)
        return True
    except IOError as e:
        print(f"Error clearing interview history: {e}")
        return False


