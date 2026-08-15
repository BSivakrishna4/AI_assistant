import json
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

ZERO_KNOWLEDGE_PHRASES = [
    r"i don'?t know",
    r"i dont know",
    r"don'?t know",
    r"no idea",
    r"not sure",
    r"i have no idea",
    r"no clue",
    r"idk",
    r"dunno",
    r"cant answer",
    r"can'?t answer",
    r"no answer",
    r"haven'?t studied",
    r"not familiar",
    r"dont understand",
    r"don'?t understand",
    r"no concept",
    r"\bnone\b",
    r"\bna\b",
    r"\bn/a\b",
    r"\bnothing\b",
    r"\bhlo\b",
    r"\bhi\b",
    r"\bhello\b",
    r"\bhey\b",
    r"\btest\b",
    r"\btesting\b",
    r"\basdf\b",
    r"\babc\b",
    r"\bxyz\b"
]

def is_zero_knowledge_answer(answer: str) -> bool:
    """Check if the candidate answer indicates lack of knowledge, gibberish, or is empty."""
    clean_ans = answer.strip().lower()
    if not clean_ans:
        return True
    
    # Check for zero-knowledge or single greeting/gibberish phrase patterns
    for pattern in ZERO_KNOWLEDGE_PHRASES:
        if re.search(pattern, clean_ans):
            return True

    # If answer is very short (under 10 chars or single short word), treat as invalid non-answer
    if len(clean_ans) < 10 and len(clean_ans.split()) <= 2:
        return True

    return False

def evaluate_answer(question: str, answer: str, role: str, api_key: str = "") -> dict:
    """
    Evaluates candidate's answer for a given question and role using Gemini.
    Returns structured feedback: score, result, correct_answer, topic_to_learn.
    """
    # Guard against empty or whitespace-only answers
    if not answer or not answer.strip():
        return {
            "score": 0,
            "result": "Incorrect",
            "correct_answer": "Please enter an answer before submitting.",
            "topic_to_learn": f"{role} Core Concepts"
        }

    # Immediate check if API key is missing
    if not api_key or not api_key.strip():
        return {
            "score": 0,
            "result": "Incorrect",
            "correct_answer": "Gemini API key is not configured. Please configure your API key to use AI interview features.",
            "topic_to_learn": f"{role} Fundamentals"
        }

    try:
        client = genai.Client(api_key=api_key)
        
        prompt = f"""
You are an expert technical interviewer evaluating a candidate for the role of **{role}**.

Question:
"{question}"

Candidate's Answer:
"{answer}"

Evaluate the candidate's answer fairly and objectively according to the following SCORING RULES:

- 9-10/10: Excellent answer. The candidate explains the core concept and technical logic accurately. Award full/high marks generously if the core explanation is correct, even if minor secondary requests (like specific lists of examples) are omitted.
- 7-8/10: Good answer. Conceptually correct with minor omissions or brief explanations.
- 5-6/10: Partially correct. Demonstrates partial understanding, but contains noticeable conceptual gaps or partial errors.
- 3-4/10: Weak answer. Major missing information or inaccurate understanding.
- 1-2/10: Very weak or almost entirely incorrect.
- 0/10: Completely wrong, factually incorrect, empty, gibberish, or indicates lack of knowledge (e.g., "I don't know", "no idea", "not sure", "hi", "asdf").

CRITICAL SCORING MANDATES:
1. FAIR & GENEROUS SCORING: If the candidate's answer correctly captures the core technical concept or definition, award high/full marks (8-10). Do NOT heavily penalize or downgrade to 6/10 just because secondary sub-questions (e.g. asking for 2 specific examples) were omitted if the core concept is well-explained.
2. ZERO-KNOWLEDGE ZERO SCORE: If the candidate states "I don't know", "no idea", "not sure", or submits gibberish, score MUST be 0.
3. FACTUAL ACCURACY: If the answer is completely factually incorrect, score MUST be 0.
4. Score MUST be an integer from 0 to 10.

RESULT MAPPING:
- Score 8-10: "Correct"
- Score 6-7: "Partially Correct"
- Score 0-5: "Incorrect"

REQUIRED OUTPUT FIELDS:
- `score`: An integer from 0 to 10.
- `result`: "Correct", "Partially Correct", or "Incorrect".
- `correct_answer`: A SIMPLE, CONCISE, and CLEAR reference answer (2-4 short bullet points or sentences maximum). Avoid lengthy, verbose, multi-paragraph essays. Keep it easy and quick to read.
- `topic_to_learn`: Short, specific technical topic title related to the question (e.g. "Python Data Types and Memory Management", "SQL JOIN Operations", "Docker Containers").

Return a valid JSON object matching EXACTLY this structure:
{{
  "score": <integer between 0 and 10>,
  "result": "<Correct | Partially Correct | Incorrect>",
  "correct_answer": "<Concise, simple reference answer (2-4 bullet points or sentences max)>",
  "topic_to_learn": "<Short technical topic name>"
}}

IMPORTANT: Return ONLY raw valid JSON without markdown code block syntax (like ```json).
"""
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
                        return {
                            "score": 0,
                            "result": "Incorrect",
                            "correct_answer": "AI usage limit reached for today. Please try again later.",
                            "topic_to_learn": f"{role} Fundamentals"
                        }
                    else:
                        return {
                            "score": 0,
                            "result": "Incorrect",
                            "correct_answer": "Unable to complete AI evaluation. Please verify your Gemini API key and connection.",
                            "topic_to_learn": f"{role} Fundamentals"
                        }
            else:
                print(f"Gemini API Answer Evaluation Non-Quota Exception: {inner_e}")
                return {
                    "score": 0,
                    "result": "Incorrect",
                    "correct_answer": "Unable to complete AI evaluation. Please verify your Gemini API key and connection.",
                    "topic_to_learn": f"{role} Fundamentals"
                }

        raw_text = response.text.strip() if response and response.text else ""
        
        # Clean JSON formatting wrappers if present
        if raw_text.startswith("```"):
            lines = raw_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            raw_text = "\n".join(lines).strip()

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as json_err:
            print(f"Gemini API returned invalid JSON response: {json_err}. Raw text: '{raw_text}'")
            return {
                "score": 0,
                "result": "Incorrect",
                "correct_answer": f"Unable to parse AI evaluation response for '{question}'. Reference answer covers foundational concepts and implementation details.",
                "topic_to_learn": f"{role} Core Concepts"
            }
        
        raw_score = parsed.get("score", 0)
        try:
            score_int = int(round(float(raw_score)))
        except (ValueError, TypeError):
            score_int = 0

        # Strict override for zero knowledge or empty inputs
        if is_zero_knowledge_answer(answer):
            score_int = 0

        score_int = min(10, max(0, score_int))

        if score_int >= 8:
            result_str = "Correct"
        elif score_int >= 6:
            result_str = "Partially Correct"
        else:
            result_str = "Incorrect"

        correct_ans = str(parsed.get("correct_answer", "")).strip()
        if not correct_ans:
            correct_ans = f"A complete answer for '{question}' should cover core definitions, syntax, and practical examples."

        topic = str(parsed.get("topic_to_learn", "")).strip()
        if not topic:
            topic = f"{role} Core Concepts"

        return {
            "score": score_int,
            "result": result_str,
            "correct_answer": correct_ans,
            "topic_to_learn": topic
        }
    except Exception as e:
        err_str = str(e)
        print(f"Gemini API Answer Evaluation Exception: {err_str}")
        if is_quota_error(e):
            return {
                "score": 0,
                "result": "Incorrect",
                "correct_answer": "AI usage limit reached for today. Please try again later.",
                "topic_to_learn": f"{role} Fundamentals"
            }
        return {
            "score": 0,
            "result": "Incorrect",
            "correct_answer": f"Unable to complete AI evaluation. Please verify your Gemini API key and connection.",
            "topic_to_learn": f"{role} Fundamentals"
        }



def generate_final_summary(candidate_name: str, role: str, qna_records: list, api_key: str = "") -> dict:
    """
    Generates overall interview summary, skill analysis, strong/weak areas, and study recommendations
    locally in Python based on actual question scores and topics.
    Does NOT make any Gemini API call to reduce API usage.
    """
    scores = []
    skill_analysis = {}

    for item in qna_records:
        ev = item.get("evaluation", {})
        topic = ev.get("topic_to_learn") or f"{role} Core Concepts"
        raw_score = ev.get("score", 0)
        try:
            score = float(raw_score)
        except (ValueError, TypeError):
            score = 0.0
        scores.append(score)

        if topic not in skill_analysis:
            skill_analysis[topic] = []
        skill_analysis[topic].append(score)

    # Calculate average score per topic
    avg_skill_analysis = {}
    strong_areas = []
    weak_areas = []

    for topic, sc_list in skill_analysis.items():
        avg_s = round(sum(sc_list) / len(sc_list), 1)
        avg_skill_analysis[topic] = avg_s
        if avg_s >= 8.0:
            strong_areas.append(topic)
        elif avg_s <= 5.0:
            weak_areas.append(topic)

    overall_score = round(sum(scores) / len(scores), 1) if scores else 0.0

    # Recommended preparation based on actual weak topics
    if weak_areas:
        study_recommendations = [f"Study {topic}" for topic in weak_areas]
    else:
        study_recommendations = ["No major weak areas identified. Continue practicing advanced role-specific concepts."]

    # Overall performance summary sentence
    if overall_score >= 8.0:
        perf_summary = f"{candidate_name} completed the interview for {role} with an overall score of {overall_score}/10. Excellent performance demonstrating strong readiness across evaluated topics."
    elif overall_score >= 6.0:
        perf_summary = f"{candidate_name} completed the interview for {role} with an overall score of {overall_score}/10. Performance was generally good, with some areas requiring additional preparation."
    else:
        perf_summary = f"{candidate_name} completed the interview for {role} with an overall score of {overall_score}/10. Performance indicates several key topics requiring fundamental study and practice."

    return {
        "overall_score": overall_score,
        "overall_performance": perf_summary,
        "skill_analysis": avg_skill_analysis,
        "strong_areas": strong_areas,
        "weak_areas": weak_areas,
        "study_recommendations": study_recommendations
    }



