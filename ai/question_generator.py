import random
import re
from google import genai
from google.genai import types

PRIMARY_MODEL = "gemini-3.6-flash"
FALLBACK_MODEL = "gemini-3.5-flash"

def is_quota_error(e: Exception) -> bool:
    """Check if exception indicates quota, rate-limit, 429, or RESOURCE_EXHAUSTED error."""
    err_str = str(e).lower()
    quota_indicators = [
        "429",
        "resource_exhausted",
        "quota",
        "quota exceeded",
        "daily quota exceeded",
        "rate limit",
        "rate limit exceeded"
    ]
    return any(indicator in err_str for indicator in quota_indicators)

def is_valid_single_concept_question(q_text: str) -> bool:
    """
    Validates if a question is concise and tests a single concept.
    Rejects questions that contain multiple independent sub-questions or are excessively long.
    """
    if not q_text or not isinstance(q_text, str):
        return False

    text = q_text.strip()
    
    # 1. Reject if multiple question marks exist
    if text.count('?') > 1:
        return False
        
    # 2. Reject if excessively long (e.g. > 35 words)
    words = text.split()
    if len(words) > 35:
        return False

    # 3. Check for multi-question trigger patterns
    text_lower = text.lower()
    multi_patterns = [
        r"\band\s+explain\b",
        r"\balso\s+explain\b",
        r"\band\s+what\b",
        r"\band\s+how\b",
        r"\band\s+give\b",
        r"\band\s+provide\b",
        r"\bexplain\s+with\s+examples\b",
        r"\bwhat\s+is\s+.*?\s+and\s+how\b",
        r"\bdefine\s+.*?\s+and\b"
    ]
    for pattern in multi_patterns:
        if re.search(pattern, text_lower):
            return False

    return True

QUESTION_TYPES = {
    1: "Basic conceptual question focusing on foundational core terms, definitions, and syntax",
    2: "Practical/application question focusing on real coding usage, functions, or hands-on implementation details",
    3: "Problem-solving question focusing on debugging, optimization, algorithmic logic, or trade-offs",
    4: "Real-world scenario-based question focusing on architecture, edge cases, system design, or operational situations",
    5: "Deeper role-specific question focusing on advanced principles, best practices, and internal workings"
}

# Curated 5-question fallback sequence per role (matching Q1-Q5 types)
FALLBACK_QUESTIONS = {
    "Python Developer": [
        "What is the difference between a list and a tuple in Python?",
        "How do you open a file using a context manager in Python?",
        "How would you optimize a slow search through a large Python list?",
        "How do you investigate a MemoryError in a Python application?",
        "What is the Global Interpreter Lock (GIL) in Python?"
    ],
    "Java Developer": [
        "What is the difference between method overloading and overriding in Java?",
        "How do you handle exceptions using try-catch blocks in Java?",
        "How do you prevent memory leaks from unclosed database connections in Java?",
        "How would you troubleshoot high Garbage Collection pauses in Java?",
        "How does a HashMap work internally in Java?"
    ],
    "AI Engineer": [
        "What is the difference between Supervised and Unsupervised Learning?",
        "How do you handle missing values before training a machine learning model?",
        "How do you prevent overfitting in a Neural Network?",
        "What is a Vector Database in a RAG pipeline?",
        "What is the Attention mechanism in Transformer models?"
    ],
    "Data Analyst": [
        "What is the difference between INNER JOIN and LEFT JOIN in SQL?",
        "How do you find the top 5 highest values in SQL using ORDER BY and LIMIT?",
        "How do you handle outliers in a dataset before statistical analysis?",
        "How do you audit data discrepancies between two conflicting reports?",
        "What is the difference between ROW_NUMBER() and RANK() in SQL?"
    ],
    "Cloud/DevOps Engineer": [
        "What is the difference between Infrastructure as Code and manual setup?",
        "What is a multi-stage build in Docker?",
        "How do you configure an automated rollback in a CI/CD pipeline?",
        "How do you analyze logs when a Kubernetes pod crashes?",
        "What is a Multi-Region High Availability deployment?"
    ]
}

DEFAULT_GENERIC_FALLBACK = [
    "What is the core purpose of {role}?",
    "How do you use essential tools as a {role}?",
    "How do you debug a performance issue as a {role}?",
    "What is a key architectural decision for a {role}?",
    "What is a security best practice for a {role}?"
]

def generate_question(
    role: str,
    question_num: int = None,
    previous_questions: list = None,
    previous_answers: list = None,
    previous_scores: list = None,
    previous_topics: list = None,
    interview_mode: str = "Practice Mode",
    api_key: str = "",
    **kwargs
) -> str:
    """
    Generates a single adaptive interview question for the given role using Gemini API.
    Adapts question difficulty and focus based on candidate's previous score, answer, topic, and mode.
    Enforces question diversity across question_num (1 to 5) and prevents repeated questions.
    """
    # Flexible parameter handling for backwards compatibility
    if isinstance(question_num, (list, tuple)):
        if isinstance(previous_questions, str):
            api_key = previous_questions
        previous_questions = list(question_num)
        question_num = kwargs.get("question_num", len(previous_questions) + 1)
    
    previous_questions = kwargs.get("previous_questions", previous_questions)
    if previous_questions is None:
        previous_questions = []

    previous_answers = kwargs.get("previous_answers", previous_answers)
    if previous_answers is None:
        previous_answers = []

    previous_scores = kwargs.get("previous_scores", previous_scores)
    if previous_scores is None:
        previous_scores = []

    previous_topics = kwargs.get("previous_topics", previous_topics)
    if previous_topics is None:
        previous_topics = []

    interview_mode = kwargs.get("interview_mode", interview_mode) or "Practice Mode"

    if "api_key" in kwargs and kwargs["api_key"]:
        api_key = kwargs["api_key"]

    if question_num is None:
        question_num = len(previous_questions) + 1

    try:
        q_num = max(1, min(5, int(question_num)))
    except (ValueError, TypeError):
        q_num = 1

    q_type_desc = QUESTION_TYPES.get(q_num, QUESTION_TYPES[1])

    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            
            # Format list of previously asked questions
            prev_q_str = "\n".join([f"{idx+1}. {q}" for idx, q in enumerate(previous_questions)]) if previous_questions else "None"

            # Adaptive performance context from candidate's previous performance
            adaptive_context = ""
            if previous_scores and len(previous_scores) > 0:
                last_score = previous_scores[-1]
                last_q = previous_questions[-1] if len(previous_questions) >= len(previous_scores) else ""
                last_ans = previous_answers[-1] if len(previous_answers) >= len(previous_scores) else ""
                last_topic = previous_topics[-1] if len(previous_topics) >= len(previous_scores) else ""

                if last_score >= 8:
                    diff_instruction = f"Candidate performed well (Score: {last_score}/10). Generate a somewhat more challenging question related to the role."
                elif last_score >= 6:
                    diff_instruction = f"Candidate has reasonable understanding (Score: {last_score}/10). Keep approximately the same difficulty."
                elif last_score >= 3:
                    diff_instruction = f"Candidate has gaps (Score: {last_score}/10). Generate a simpler question that reinforces the relevant concept."
                else:
                    diff_instruction = f"Candidate has very weak understanding (Score: {last_score}/10). Generate a basic question related to the same topic or prerequisite concept."

                adaptive_context = f"""ADAPTIVE PERFORMANCE CONTEXT:
Previous Question: "{last_q}"
Previous Answer: "{last_ans}"
Previous Topic: "{last_topic}"
Previous Score: {last_score}/10
Adaptive Difficulty Directive: {diff_instruction}"""

            mode_guidance = f"INTERVIEW MODE: {interview_mode}."

            prompt = f"""
You are an expert technical interviewer conducting an adaptive mock interview for the role of **{role}**.

Target Role: {role}
Interview Mode: {interview_mode}
Current Question Number: Question {q_num} of 5
Default Question Type Step: {q_type_desc}

{mode_guidance}

{adaptive_context}

All previously asked questions in this interview session:
{prev_q_str}

CRITICAL SINGLE-CONCEPT & CONCISE FORMATTING RULES:
1. Generate EXACTLY ONE clear, short, realistic technical interview question suited for {role}.
2. Test EXACTLY ONE primary concept or skill.
3. Do NOT combine multiple independent sub-questions or request multiple things (e.g. AVOID "what is X and how does Y work", "explain X and give examples", "define X and what are its types").
4. Keep the question concise, preferably under 25 words (approximately 1 sentence).
5. Direct comparison questions (e.g., "What is the difference between X and Y?") are acceptable ONLY if comparison itself is the single concept being tested. Do not append extra requests to comparison questions.
6. Adapt difficulty dynamically based on candidate performance context above, keeping every question strictly focused on ONE concept.
7. Across the 5 steps, select appropriate question types (conceptual, practical, problem-solving, scenario-based, role-specific), ensuring each individual question tests ONE main task.
8. Do not repeat or closely rephrase any previously asked question listed above.
9. Return ONLY the plain text of the question. Do NOT include greetings, intro text, question numbers (e.g. "1."), or quotation marks.
"""
            for attempt in range(1, 3):
                try:
                    response = client.models.generate_content(
                        model=PRIMARY_MODEL,
                        contents=prompt
                    )
                except Exception as inner_e:
                    if is_quota_error(inner_e):
                        print(f"Gemini 3.6 Flash Quota/Rate Limit Reached: {inner_e}. Retrying ONCE with {FALLBACK_MODEL}...")
                        try:
                            response = client.models.generate_content(
                                model=FALLBACK_MODEL,
                                contents=prompt
                            )
                        except Exception as fallback_e:
                            print(f"Gemini 3.5 Flash Fallback Error: {fallback_e}")
                            if is_quota_error(fallback_e):
                                print("AI usage limit reached for today. Please try again later.")
                            response = None
                            break
                    else:
                        print(f"Gemini Question Generation Non-Quota Exception: {inner_e}")
                        response = None
                        break

                question_text = response.text.strip() if (response and hasattr(response, 'text') and response.text) else ""
                if question_text:
                    question_text = question_text.strip('"\'')
                    if is_valid_single_concept_question(question_text) or attempt == 2:
                        return question_text
        except Exception as e:
            print(f"Gemini API Question Generation Exception: {e}")

    # Fallback logic if API key is absent or call failed
    if role in FALLBACK_QUESTIONS:
        role_questions = FALLBACK_QUESTIONS[role]
        idx = q_num - 1
        if idx < len(role_questions) and role_questions[idx] not in previous_questions:
            return role_questions[idx]
        
        unused = [q for q in role_questions if q not in previous_questions]
        if unused:
            return unused[0]
        return role_questions[idx % len(role_questions)]
    else:
        idx = q_num - 1
        template = DEFAULT_GENERIC_FALLBACK[idx % len(DEFAULT_GENERIC_FALLBACK)]
        candidate_q = template.format(role=role)
        if candidate_q in previous_questions:
            candidate_q = f"Question {q_num} on {role}: {candidate_q}"
        return candidate_q


