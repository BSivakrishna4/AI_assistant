import streamlit as st
from datetime import datetime
import importlib

import utils.helpers
import utils.storage
import ai.question_generator
import ai.answer_evaluator

importlib.reload(utils.helpers)
importlib.reload(utils.storage)
importlib.reload(ai.question_generator)
importlib.reload(ai.answer_evaluator)

from utils.helpers import (
    SUPPORTED_ROLES,
    SUPPORTED_MODES,
    get_api_key,
    init_session_state,
    reset_interview_state,
    calculate_average_score,
)
from utils.storage import load_history, save_interview, delete_interview, clear_all_history
from ai.question_generator import generate_question
from ai.answer_evaluator import evaluate_answer, generate_final_summary

# Page configuration
st.set_page_config(
    page_title="AI Adaptive Interview Platform",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session State
init_session_state()

# ----------------------------------------------------
# SIDEBAR NAVIGATION & API KEY MANAGEMENT
# ----------------------------------------------------
st.sidebar.title("💼 AI Interview Prep")
st.sidebar.markdown("---")

navigation = st.sidebar.radio(
    "Navigation",
    ["Take Mock Interview", "Interview History"],
    index=0
)

st.sidebar.markdown("---")

# API Key status check
api_key = get_api_key()

if not api_key:
    st.sidebar.warning("⚠️ Gemini API Key not detected.")
    st.sidebar.markdown(
        """
        **How to configure:**
        1. Add `GEMINI_API_KEY` to `.streamlit/secrets.toml`
        2. Or enter your key below for this session:
        """
    )
    user_key = st.sidebar.text_input(
        "Enter Gemini API Key:",
        type="password",
        key="temp_key_input"
    )
    if user_key:
        st.session_state["custom_api_key"] = user_key
        api_key = user_key
        st.sidebar.success("API Key applied for current session!")
else:
    st.sidebar.success("✅ Gemini API Connected")

st.sidebar.markdown("---")
st.sidebar.caption("Built with Python, Streamlit & Gemini AI")

# ----------------------------------------------------
# PAGE 1: TAKE MOCK INTERVIEW
# ----------------------------------------------------
if navigation == "Take Mock Interview":
    st.title("🎯 AI Interview Preparation Assistant")
    st.markdown("This application conducts AI-powered adaptive interviews tailored to your target technical role.")

    # 1. SETUP / HOME SCREEN
    if not st.session_state["interview_started"]:
        st.markdown("---")
        st.subheader("📋 Candidate & Interview Setup")
        
        # Display Mode Explanations
        st.markdown("### Interview Modes")
        col_m1, col_m2 = st.columns(2)
        with col_m1:
            st.info("🎯 **Practice Mode**\n\nLearn while practicing with immediate AI feedback.")
        with col_m2:
            st.success("⏱️ **Mock Interview Mode**\n\nSimulate a real interview with evaluation at the end.")

        st.markdown("---")

        with st.form("start_interview_form"):
            candidate_name = st.text_input(
                "Candidate Name:",
                value=st.session_state["candidate_name"],
                placeholder="e.g., Alex Johnson"
            )
            
            selected_role = st.selectbox(
                "Select Interview Role:",
                SUPPORTED_ROLES,
                index=SUPPORTED_ROLES.index(st.session_state["selected_role"]) if st.session_state["selected_role"] in SUPPORTED_ROLES else 0
            )

            selected_mode = st.selectbox(
                "Select Interview Mode:",
                SUPPORTED_MODES,
                index=SUPPORTED_MODES.index(st.session_state["interview_mode"]) if st.session_state["interview_mode"] in SUPPORTED_MODES else 0
            )

            submitted = st.form_submit_button("🚀 Start Interview", use_container_width=True)
            
            if submitted:
                if not candidate_name.strip():
                    st.error("Please enter candidate name before starting the interview.")
                else:
                    st.session_state["candidate_name"] = candidate_name.strip()
                    st.session_state["selected_role"] = selected_role
                    st.session_state["interview_mode"] = selected_mode
                    reset_interview_state()
                    st.session_state["candidate_name"] = candidate_name.strip()
                    st.session_state["selected_role"] = selected_role
                    st.session_state["interview_mode"] = selected_mode
                    st.session_state["interview_started"] = True
                    st.rerun()

    # 2. ACTIVE INTERVIEW FLOW (Questions 1 to 5)
    elif st.session_state["interview_started"] and not st.session_state["interview_completed"]:
        q_index = st.session_state["current_question_index"]
        total_q = st.session_state["total_questions"]
        current_mode = st.session_state["interview_mode"]
        
        # Check if 5 questions have been completed
        if q_index >= total_q:
            st.session_state["interview_completed"] = True
            st.rerun()

        if not api_key:
            st.warning("⚠️ Gemini API key is not configured. Please configure your API key to use AI interview features.")

        # Progress bar & step info
        progress_val = (q_index) / float(total_q)
        st.progress(progress_val)
        st.caption(f"Question {q_index + 1} of {total_q}  |  Mode: {current_mode}")
        
        # Header info
        col_info1, col_info2, col_info3 = st.columns(3)
        with col_info1:
            st.markdown(f"**Candidate:** {st.session_state['candidate_name']}")
        with col_info2:
            st.markdown(f"**Role:** {st.session_state['selected_role']}")
        with col_info3:
            st.markdown(f"**Mode:** {current_mode}")

        st.markdown("---")

        # Generate question adaptively if needed for current step
        if len(st.session_state["questions"]) <= q_index:
            with st.spinner(f"Generating Question {q_index + 1} with Gemini AI..."):
                current_q = generate_question(
                    role=st.session_state["selected_role"],
                    question_num=q_index + 1,
                    previous_questions=st.session_state["questions"],
                    previous_answers=st.session_state["answers"],
                    previous_scores=[e.get("score", 0) for e in st.session_state["evaluations"]],
                    previous_topics=st.session_state["topics"],
                    interview_mode=current_mode,
                    api_key=api_key
                )
                st.session_state["questions"].append(current_q)
        else:
            current_q = st.session_state["questions"][q_index]

        # Display current question
        st.subheader(f"Question {q_index + 1} of {total_q}")
        st.info(f"❓ **{current_q}**")

        # Answer Submission Section
        has_evaluated = len(st.session_state["evaluations"]) > q_index

        if not has_evaluated:
            answer_input = st.text_area(
                "Your Answer:",
                height=150,
                key=f"answer_input_{q_index}",
                placeholder="Type your response here... Be detailed and include technical specifics where applicable."
            )
            
            if st.button("Submit Answer", type="primary", use_container_width=True):
                if not answer_input.strip():
                    st.warning("Please enter your answer before submitting.")
                else:
                    with st.spinner("Gemini AI is evaluating your response..."):
                        evaluation = evaluate_answer(
                            question=current_q,
                            answer=answer_input.strip(),
                            role=st.session_state["selected_role"],
                            api_key=api_key
                        )
                        st.session_state["answers"].append(answer_input.strip())
                        st.session_state["evaluations"].append(evaluation)
                        st.session_state["topics"].append(evaluation.get("topic_to_learn", f"{st.session_state['selected_role']} Core Concepts"))

                        # In Mock Interview Mode, do not display immediate evaluation — auto advance to next question
                        if current_mode == "Mock Interview Mode":
                            st.session_state["current_question_index"] += 1
                            if st.session_state["current_question_index"] >= total_q:
                                st.session_state["interview_completed"] = True
                            st.rerun()
                        else:
                            # In Practice Mode, refresh to display immediate evaluation
                            st.rerun()
        else:
            # Display immediate answer & evaluation results (Practice Mode)
            submitted_answer = st.session_state["answers"][q_index]
            eval_data = st.session_state["evaluations"][q_index]
            score_val = eval_data.get("score", 0)

            st.markdown("**Your Answer:**")
            st.write(submitted_answer)

            st.markdown("---")
            st.subheader("AI Evaluation")

            col_eval1, col_eval2 = st.columns(2)
            with col_eval1:
                st.markdown("**Score:**")
                st.subheader(f"{score_val} / 10")

            with col_eval2:
                st.markdown("**Result:**")
                if score_val >= 8:
                    st.subheader("✅ Correct")
                elif score_val >= 6:
                    st.subheader("🟡 Partially Correct")
                else:
                    st.subheader("❌ Incorrect")

            st.markdown("---")
            st.subheader("Correct Answer")
            correct_ans = eval_data.get("correct_answer") or eval_data.get("ideal_answer", "")
            st.info(correct_ans)

            st.markdown("---")
            st.subheader("Topic to Learn")
            topic = eval_data.get("topic_to_learn", f"{st.session_state['selected_role']} Core Concepts")
            st.success(f"📖 **{topic}**")

            st.markdown("---")
            btn_label = "Next Question ➡️" if q_index + 1 < total_q else "Finish & View Performance Report 🏆"
            if st.button(btn_label, type="primary", use_container_width=True):
                st.session_state["current_question_index"] += 1
                st.rerun()

    # 3. FINAL PERFORMANCE REPORT
    elif st.session_state["interview_completed"]:
        st.balloons()
        st.success("🎉 **Interview Completed!**")
        
        cand_name = st.session_state["candidate_name"]
        role = st.session_state["selected_role"]
        mode = st.session_state["interview_mode"]
        scores = [e.get("score", 0) for e in st.session_state["evaluations"]]
        avg_score = calculate_average_score(scores)

        # Generate Overall Summary & Skill Analysis if not present
        if st.session_state["final_summary"] is None:
            qna_records = []
            for q, a, e in zip(st.session_state["questions"], st.session_state["answers"], st.session_state["evaluations"]):
                qna_records.append({"question": q, "answer": a, "evaluation": e})
            
            with st.spinner("Generating final interview skill analysis report..."):
                summary = generate_final_summary(cand_name, role, qna_records, api_key=api_key)
                st.session_state["final_summary"] = summary

                # Save record to JSON history
                record = {
                    "candidate_name": cand_name,
                    "role": role,
                    "interview_mode": mode,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "average_score": avg_score,
                    "scores": scores,
                    "questions": st.session_state["questions"],
                    "answers": st.session_state["answers"],
                    "topics": st.session_state["topics"],
                    "evaluations": st.session_state["evaluations"],
                    "final_summary": summary,
                    "strong_areas": summary.get("strong_areas", []),
                    "weak_areas": summary.get("weak_areas", []),
                    "recommended_preparation": summary.get("study_recommendations", [])
                }
                save_interview(record)

        summary = st.session_state["final_summary"]

        # Clearly separated sections as requested
        st.subheader("📊 Overall Score")
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        with col_m1:
            st.metric("Candidate Name", cand_name)
        with col_m2:
            st.metric("Target Role", role)
        with col_m3:
            st.metric("Interview Mode", mode)
        with col_m4:
            st.metric("Overall Score", f"{avg_score} / 10")

        st.markdown("---")

        st.subheader("📈 Topics Covered")
        skill_matrix = summary.get("skill_analysis", {})
        if skill_matrix:
            cols = st.columns(min(4, len(skill_matrix)))
            for idx, (t_name, t_score) in enumerate(skill_matrix.items()):
                c_target = cols[idx % len(cols)]
                with c_target:
                    st.metric(t_name, f"{t_score} / 10")
        else:
            st.write("Topic breakdown compiled from evaluated questions.")

        st.markdown("---")

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("💪 Strong Areas")
            for item in summary.get("strong_areas", []):
                st.markdown(f"- {item}")
        with c2:
            st.subheader("🎯 Weak Areas")
            for item in summary.get("weak_areas", []):
                st.markdown(f"- {item}")

        st.markdown("---")

        st.subheader("📚 Recommended Preparation")
        for idx, topic in enumerate(summary.get("study_recommendations", []), 1):
            st.markdown(f"**{idx}.** 📖 {topic}")

        st.markdown("---")

        st.subheader("📝 Question-wise Results")
        for i in range(len(st.session_state["questions"])):
            q = st.session_state["questions"][i]
            a = st.session_state["answers"][i] if i < len(st.session_state["answers"]) else ""
            ev = st.session_state["evaluations"][i] if i < len(st.session_state["evaluations"]) else {}
            s = ev.get("score", 0)
            res = ev.get("result", "Incorrect")
            ans_ref = ev.get("correct_answer") or ev.get("ideal_answer", "")
            t_learn = ev.get("topic_to_learn", "Core Concepts")

            res_badge = "✅ Correct" if s >= 8 else ("🟡 Partially Correct" if s >= 6 else "❌ Incorrect")

            with st.expander(f"Question {i+1}: {q} — Score: {s}/10 ({res_badge})"):
                st.markdown(f"**Your Answer:**\n{a}")
                st.markdown(f"**Score:** {s}/10 | **Result:** {res_badge}")
                st.markdown(f"**Correct Answer:**\n{ans_ref}")
                st.markdown(f"**Topic to Learn:** 📖 **{t_learn}**")

        st.markdown("---")
        if st.button("🔄 Start New Interview", type="primary", use_container_width=True):
            reset_interview_state()
            st.session_state["interview_started"] = False
            st.rerun()

# ----------------------------------------------------
# PAGE 2: INTERVIEW HISTORY
# ----------------------------------------------------
elif navigation == "Interview History":
    st.title("📜 Interview History")
    st.markdown("Review past candidate attempts and performance reports.")

    # Show notification message if present
    if st.session_state.get("history_success_message"):
        st.success(st.session_state["history_success_message"])
        st.session_state["history_success_message"] = None

    history = load_history()

    if not history:
        st.info("No interview history available.")
    else:
        col_count, col_clear = st.columns([3, 1])
        with col_count:
            st.markdown(f"**Total Interviews Recorded:** {len(history)}")
        with col_clear:
            if st.button("🗑️ Clear All History", type="secondary", use_container_width=True):
                st.session_state["confirm_clear_all"] = True

        if st.session_state.get("confirm_clear_all", False):
            st.warning("Are you sure you want to delete all interview history?")
            col_yes, col_no, _ = st.columns([1, 1, 2])
            with col_yes:
                if st.button("Yes, Delete All", type="primary", use_container_width=True):
                    if clear_all_history():
                        st.session_state["history_success_message"] = "All interview history deleted successfully."
                    st.session_state["confirm_clear_all"] = False
                    st.rerun()
            with col_no:
                if st.button("Cancel", use_container_width=True):
                    st.session_state["confirm_clear_all"] = False
                    st.rerun()

        st.markdown("---")

        # Reverse order to show newest attempts first
        for actual_idx, rec in reversed(list(enumerate(history))):
            c_name = rec.get("candidate_name", "Unknown Candidate")
            role = rec.get("role", "General")
            mode = rec.get("interview_mode", "Practice Mode")
            t_stamp = rec.get("timestamp", "N/A")
            avg_s = rec.get("average_score", 0.0)

            expander_title = f"📅 {t_stamp}  |  👤 {c_name} — {role} ({mode})  |  ⭐ Avg Score: {avg_s}/10"

            with st.expander(expander_title):
                col_info, col_del = st.columns([4, 1])
                with col_info:
                    st.markdown(f"**Candidate Name:** {c_name}")
                    st.markdown(f"**Target Role:** {role}")
                    st.markdown(f"**Interview Mode:** {mode}")
                    st.markdown(f"**Date & Time:** {t_stamp}")
                    st.markdown(f"**Average Performance Score:** **{avg_s} / 10**")
                with col_del:
                    if st.button("Delete", key=f"delete_btn_{actual_idx}", type="secondary", use_container_width=True):
                        if delete_interview(actual_idx):
                            st.session_state["history_success_message"] = "Interview deleted successfully."
                            st.rerun()

                summary = rec.get("final_summary", {})
                if summary:
                    st.markdown("**Overall Assessment:**")
                    st.write(summary.get("overall_performance", "N/A"))

                    strongs = rec.get("strong_areas") or summary.get("strong_areas", [])
                    weaks = rec.get("weak_areas") or summary.get("weak_areas", [])
                    recs = rec.get("recommended_preparation") or summary.get("study_recommendations", [])

                    if strongs or weaks:
                        st.markdown("---")
                        c_s, c_w = st.columns(2)
                        with c_s:
                            st.markdown("**Strong Areas:**")
                            for s_item in strongs:
                                st.markdown(f"- {s_item}")
                        with c_w:
                            st.markdown("**Weak Areas:**")
                            for w_item in weaks:
                                st.markdown(f"- {w_item}")

                    if recs:
                        st.markdown("---")
                        st.markdown("**Recommended Preparation:**")
                        for r_item in recs:
                            st.markdown(f"- 📖 {r_item}")

                st.markdown("---")
                st.markdown("#### Detailed Question Breakdown:")
                
                questions = rec.get("questions", [])
                answers = rec.get("answers", [])
                evaluations = rec.get("evaluations", [])

                for q_idx in range(len(questions)):
                    q_text = questions[q_idx]
                    a_text = answers[q_idx] if q_idx < len(answers) else "N/A"
                    ev = evaluations[q_idx] if q_idx < len(evaluations) else {}
                    score_val = ev.get("score", 0)

                    if score_val >= 8:
                        res_badge = "✅ Correct"
                    elif score_val >= 6:
                        res_badge = "🟡 Partially Correct"
                    else:
                        res_badge = "❌ Incorrect"

                    st.markdown(f"**Q{q_idx+1}: {q_text}**")
                    st.markdown(f"*Answer:* {a_text}")
                    st.markdown(f"*Score:* **{score_val}/10** | *Result:* **{res_badge}**")
                    
                    correct_ans = ev.get("correct_answer") or ev.get("ideal_answer", "")
                    if correct_ans:
                        st.markdown(f"*Correct Answer:* {correct_ans}")

                    if ev.get("topic_to_learn"):
                        st.markdown(f"*Topic to Learn:* **{ev.get('topic_to_learn')}**")
                    st.markdown("---")


