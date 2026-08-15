# 💼 AI Interview Preparation Assistant

A web-based AI-powered mock interview application designed to help job seekers practice technical interviews and receive instant evaluation and feedback powered by **Google Gemini AI** and **Streamlit**.

---

## 📌 Problem Statement

Preparing for technical interviews can be challenging without personalized feedback. Job seekers often lack access to realistic mock interviews that simulate actual role-specific questions and provide detailed feedback on their answers, strengths, and areas for improvement.

The **AI Interview Preparation Assistant** solves this problem by conducting automated 5-question mock interviews tailored to specific roles, evaluating responses in real-time, and generating comprehensive performance summaries.

---

## ✨ Features

- 🎯 **Role-Specific Mock Interviews**: Customized questions for roles including Python Developer, Java Developer, AI Engineer, Data Analyst, and Cloud/DevOps Engineer.
- 🤖 **Gemini AI Question Generation**: Generates conceptual, practical, and scenario-based questions dynamically.
- ⚡ **Instant Answer Evaluation**: Scores answers out of 10 and provides actionable strengths, weaknesses, and ideal answers.
- 📊 **5-Question Interview Flow**: Seamless session progress tracking using Streamlit `session_state`.
- 🏆 **Comprehensive Performance Summary**: Generates overall candidate analysis, strong areas, weak areas, and recommended topics to study.
- 📜 **Interview History Tracking**: Saves all completed interviews to JSON for long-term tracking and review.
- 🔐 **Secure API Key Handling**: Built with Streamlit secrets management to ensure API keys are never exposed.

---

## 🛠️ Technology Stack

- **Language**: Python 3.9+
- **Frontend / UI**: Streamlit
- **LLM / Generative AI**: Google Gemini API (`google-genai` SDK)
- **Data Persistence**: JSON (`data/interview_history.json`)
- **Version Control & Deployment**: Git, GitHub, Streamlit Community Cloud

---

## 📂 Project Structure

```
AI_Interview_Assistant/
│
├── app.py                      # Main Streamlit UI & Application Entry Point
│
├── ai/                         # AI & Gemini API Core Logic
│   ├── __init__.py
│   ├── question_generator.py   # Dynamic role-based question generation
│   └── answer_evaluator.py     # Real-time answer scoring & summary generation
│
├── utils/                      # Helper Functions & Storage Logic
│   ├── __init__.py
│   ├── storage.py              # JSON history load/save utilities
│   └── helpers.py              # Session state init, scoring, API key retrieval
│
├── data/
│   └── interview_history.json  # Local JSON storage for past attempts
│
├── .streamlit/
│   └── secrets.toml.example    # Template for API key configuration
│
├── requirements.txt            # Python package dependencies
├── .gitignore                  # Excluded files (secrets, cache)
└── README.md                   # Project documentation
```

---

## 🚀 Local Installation & Setup

### 1. Prerequisites
- Python 3.9 or higher installed on your system.
- Git installed.

### 2. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/AI_Interview_Assistant.git
cd AI_Interview_Assistant
```

### 3. Create a Virtual Environment (Optional but recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## 🔑 Gemini API Key Configuration

1. Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/).
2. Create a secrets configuration file locally:
   ```bash
   mkdir -p .streamlit
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
3. Open `.streamlit/secrets.toml` and add your API key:
   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key_here"
   ```

*(Note: `.streamlit/secrets.toml` is listed in `.gitignore` and will never be committed to Git.)*

---

## 🏃 Running the Application Locally

Run the following command in your project directory:

```bash
streamlit run app.py
```

The application will automatically open in your default browser at `http://localhost:8501`.

---

## 🌐 GitHub Setup & Push

1. Initialize Git repository (if not already initialized):
   ```bash
   git init
   git add .
   git commit -m "Initial commit: AI Interview Preparation Assistant"
   ```

2. Create a new repository on [GitHub](https://github.com/new).

3. Link and push to GitHub:
   ```bash
   git remote add origin https://github.com/YOUR_USERNAME/AI_Interview_Assistant.git
   git branch -M main
   git push -u origin main
   ```

---

## ☁️ Streamlit Community Cloud Deployment

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/).
2. Click **New App** and select your GitHub repository (`AI_Interview_Assistant`).
3. Set the Main file path to `app.py`.
4. Click **Advanced settings...** -> **Secrets**.
5. Paste your API key in the secrets text area:
   ```toml
   GEMINI_API_KEY = "your_actual_gemini_api_key_here"
   ```
6. Click **Save** and then **Deploy!**

---

## 🔮 Future Enhancements

- ⏱️ **Timed Mode**: Add optional response timers for speed practice.
- 📊 **Analytics Dashboard**: Graphical trends of candidate score progression over time.
- 📄 **PDF Report Export**: Export final performance reports as downloadable PDF files.
- 🏢 **Company-Specific Profiles**: Filter questions by target company (e.g., FAANG, Startups).
