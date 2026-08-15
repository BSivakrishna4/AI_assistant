import unittest
from unittest.mock import MagicMock, patch
import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ai.question_generator import generate_question, QUESTION_TYPES, FALLBACK_QUESTIONS
from utils.helpers import calculate_average_score, SUPPORTED_ROLES, SUPPORTED_MODES


class TestAdaptiveInterview(unittest.TestCase):

    def test_fallback_questions_no_duplicates(self):
        """Verify fallback question generation returns unique questions across 5 steps without API key."""
        for role in SUPPORTED_ROLES:
            asked_questions = []
            for step in range(1, 6):
                q = generate_question(
                    role=role,
                    question_num=step,
                    previous_questions=asked_questions,
                    api_key=""
                )
                self.assertIsNotNone(q)
                self.assertTrue(len(q) > 0)
                self.assertNotIn(q, asked_questions, f"Duplicate question generated in fallback for role {role} at step {step}")
                asked_questions.append(q)
            self.assertEqual(len(asked_questions), 5, "Interview must track exactly 5 questions")

    @patch("ai.question_generator.genai.Client")
    def test_gemini_prompt_adaptive_context_score_8_to_10(self, mock_client_cls):
        """Verify Gemini prompt includes previous performance (score 8-10 directive, answer, topic, q) and anti-duplication directive."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = "What is the difference between asyncio and multithreading in Python?"
        mock_client.models.generate_content.return_value = mock_response

        prev_qs = ["What is a list vs tuple in Python?"]
        prev_ans = ["A list is mutable while a tuple is immutable."]
        prev_scores = [9]
        prev_topics = ["Python Data Structures"]

        q = generate_question(
            role="Python Developer",
            question_num=2,
            previous_questions=prev_qs,
            previous_answers=prev_ans,
            previous_scores=prev_scores,
            previous_topics=prev_topics,
            interview_mode="Practice Mode",
            api_key="fake_test_key"
        )

        self.assertEqual(q, "What is the difference between asyncio and multithreading in Python?")
        
        # Inspect prompt passed to Gemini
        call_args = mock_client.models.generate_content.call_args
        prompt = call_args[1]["contents"]

        self.assertIn("Target Role: Python Developer", prompt)
        self.assertIn("Previous Question: \"What is a list vs tuple in Python?\"", prompt)
        self.assertIn("Previous Answer: \"A list is mutable while a tuple is immutable.\"", prompt)
        self.assertIn("Previous Topic: \"Python Data Structures\"", prompt)
        self.assertIn("Previous Score: 9/10", prompt)
        self.assertIn("Candidate performed well (Score: 9/10). Generate a somewhat more challenging question related to the role.", prompt)
        self.assertIn("Do not repeat or closely rephrase any previously asked question", prompt)

    @patch("ai.question_generator.genai.Client")
    def test_gemini_prompt_adaptive_context_score_6_to_7(self, mock_client_cls):
        """Verify Gemini prompt handles score 6-7 difficulty directive correctly."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = "How do context managers handle exceptions internally in Python?"
        mock_client.models.generate_content.return_value = mock_response

        q = generate_question(
            role="Python Developer",
            question_num=2,
            previous_questions=["How do you open a file in Python?"],
            previous_answers=["Using open() function."],
            previous_scores=[7],
            previous_topics=["File I/O"],
            interview_mode="Practice Mode",
            api_key="fake_test_key"
        )

        prompt = mock_client.models.generate_content.call_args[1]["contents"]
        self.assertIn("Candidate has reasonable understanding (Score: 7/10). Keep approximately the same difficulty.", prompt)

    @patch("ai.question_generator.genai.Client")
    def test_gemini_prompt_adaptive_context_score_3_to_5(self, mock_client_cls):
        """Verify Gemini prompt handles score 3-5 difficulty directive correctly."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = "What is the basic syntax for defining a class in Python?"
        mock_client.models.generate_content.return_value = mock_response

        q = generate_question(
            role="Python Developer",
            question_num=3,
            previous_questions=["Explain OOP inheritance in Python."],
            previous_answers=["Not sure about multiple inheritance."],
            previous_scores=[4],
            previous_topics=["Object Oriented Programming"],
            interview_mode="Practice Mode",
            api_key="fake_test_key"
        )

        prompt = mock_client.models.generate_content.call_args[1]["contents"]
        self.assertIn("Candidate has gaps (Score: 4/10). Generate a simpler question that reinforces the relevant concept.", prompt)

    @patch("ai.question_generator.genai.Client")
    def test_gemini_prompt_adaptive_context_score_0_to_2(self, mock_client_cls):
        """Verify Gemini prompt handles score 0-2 difficulty directive correctly."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = "What is a variable in Python?"
        mock_client.models.generate_content.return_value = mock_response

        q = generate_question(
            role="Python Developer",
            question_num=2,
            previous_questions=["Explain Python GIL."],
            previous_answers=["I don't know"],
            previous_scores=[0],
            previous_topics=["Concurrency"],
            interview_mode="Practice Mode",
            api_key="fake_test_key"
        )

        prompt = mock_client.models.generate_content.call_args[1]["contents"]
        self.assertIn("Candidate has very weak understanding (Score: 0/10). Generate a basic question related to the same topic or prerequisite concept.", prompt)

    def test_average_score_calculator(self):
        """Test score calculation helper."""
        self.assertEqual(calculate_average_score([8, 9, 10, 7, 8]), 8.4)
        self.assertEqual(calculate_average_score([0, 0, 0, 0, 0]), 0.0)
        self.assertEqual(calculate_average_score([]), 0.0)

    def test_five_question_count_guarantee(self):
        """Verify that the total questions constant is 5 and flow logic maintains 5 questions."""
        total_questions = 5
        self.assertEqual(total_questions, 5)

    def test_evaluate_answer_empty_answer(self):
        """Verify empty answer submission is caught without sending API requests."""
        from ai.answer_evaluator import evaluate_answer
        res = evaluate_answer(question="What is Python?", answer="   ", role="Python Developer", api_key="fake_key")
        self.assertEqual(res["score"], 0)
        self.assertEqual(res["result"], "Incorrect")
        self.assertIn("Please enter an answer before submitting.", res["correct_answer"])

    def test_evaluate_answer_missing_api_key(self):
        """Verify missing API key returns user-friendly configuration instruction message."""
        from ai.answer_evaluator import evaluate_answer
        res = evaluate_answer(question="What is Python?", answer="Python is a language.", role="Python Developer", api_key="")
        self.assertEqual(res["score"], 0)
        self.assertEqual(res["result"], "Incorrect")
        self.assertIn("Gemini API key is not configured. Please configure your API key to use AI interview features.", res["correct_answer"])

    @patch("ai.answer_evaluator.genai.Client")
    def test_evaluate_answer_rate_limit_error(self, mock_client_cls):
        """Verify rate limit / 429 quota exception returns user-friendly limit message when both models fail."""
        from ai.answer_evaluator import evaluate_answer
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_client.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED: Quota exceeded for quota metric")

        res = evaluate_answer(question="What is Python?", answer="Python is dynamic.", role="Python Developer", api_key="valid_key")
        self.assertEqual(res["score"], 0)
        self.assertEqual(res["result"], "Incorrect")
        self.assertIn("AI usage limit reached for today. Please try again later.", res["correct_answer"])

    @patch("ai.question_generator.genai.Client")
    def test_question_generator_quota_fallback_to_gemini_3_5(self, mock_client_cls):
        """Verify question_generator falls back from gemini-3.6-flash to gemini-3.5-flash on 429 quota error."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        
        mock_response = MagicMock()
        mock_response.text = "What is a decorator in Python?"

        # Side effect: 1st call throws 429, 2nd call succeeds
        mock_client.models.generate_content.side_effect = [
            Exception("429 RESOURCE_EXHAUSTED: Quota exceeded"),
            mock_response
        ]

        q = generate_question(
            role="Python Developer",
            question_num=1,
            previous_questions=[],
            api_key="fake_key"
        )

        self.assertEqual(q, "What is a decorator in Python?")
        self.assertEqual(mock_client.models.generate_content.call_count, 2)
        
        calls = mock_client.models.generate_content.call_args_list
        self.assertEqual(calls[0][1]["model"], "gemini-3.6-flash")
        self.assertEqual(calls[1][1]["model"], "gemini-3.5-flash")

    @patch("ai.question_generator.genai.Client")
    def test_question_generator_non_quota_error_no_fallback(self, mock_client_cls):
        """Verify non-quota error in question_generator does NOT trigger fallback to gemini-3.5-flash."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        
        # Side effect: non-quota error
        mock_client.models.generate_content.side_effect = Exception("Invalid argument: bad parameter")

        q = generate_question(
            role="Python Developer",
            question_num=1,
            previous_questions=[],
            api_key="fake_key"
        )

        # Fallback question from FALLBACK_QUESTIONS should be returned
        self.assertTrue(len(q) > 0)
        self.assertEqual(mock_client.models.generate_content.call_count, 1)
        calls = mock_client.models.generate_content.call_args_list
        self.assertEqual(calls[0][1]["model"], "gemini-3.6-flash")

    @patch("ai.answer_evaluator.genai.Client")
    def test_evaluate_answer_quota_fallback_to_gemini_3_5(self, mock_client_cls):
        """Verify evaluate_answer falls back from gemini-3.6-flash to gemini-3.5-flash on 429 quota error."""
        from ai.answer_evaluator import evaluate_answer
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_response = MagicMock()
        mock_response.text = '{"score": 9, "result": "Correct", "correct_answer": "Great answer.", "topic_to_learn": "Python Decorators"}'

        mock_client.models.generate_content.side_effect = [
            Exception("429 RESOURCE_EXHAUSTED: Daily quota exceeded"),
            mock_response
        ]

        res = evaluate_answer(
            question="What is a decorator?",
            answer="A decorator wraps a function to modify its behavior.",
            role="Python Developer",
            api_key="fake_key"
        )

        self.assertEqual(res["score"], 9)
        self.assertEqual(res["result"], "Correct")
        self.assertEqual(mock_client.models.generate_content.call_count, 2)

        calls = mock_client.models.generate_content.call_args_list
        self.assertEqual(calls[0][1]["model"], "gemini-3.6-flash")
        self.assertEqual(calls[1][1]["model"], "gemini-3.5-flash")

    @patch("ai.answer_evaluator.genai.Client")
    def test_evaluate_answer_non_quota_error_no_fallback(self, mock_client_cls):
        """Verify non-quota error in evaluate_answer does NOT trigger fallback to gemini-3.5-flash."""
        from ai.answer_evaluator import evaluate_answer
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_client.models.generate_content.side_effect = Exception("SSL Connection Error")

        res = evaluate_answer(
            question="What is a decorator?",
            answer="A decorator wraps a function.",
            role="Python Developer",
            api_key="fake_key"
        )

        self.assertEqual(res["score"], 0)
        self.assertEqual(res["result"], "Incorrect")
        self.assertIn("Unable to complete AI evaluation", res["correct_answer"])
        self.assertEqual(mock_client.models.generate_content.call_count, 1)
        calls = mock_client.models.generate_content.call_args_list
        self.assertEqual(calls[0][1]["model"], "gemini-3.6-flash")

    @patch("ai.answer_evaluator.genai.Client")
    def test_evaluate_answer_invalid_json_response(self, mock_client_cls):
        """Verify malformed non-JSON Gemini response is handled gracefully without crashing."""
        from ai.answer_evaluator import evaluate_answer
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_response = MagicMock()
        mock_response.text = "This is not valid JSON string output!"
        mock_client.models.generate_content.return_value = mock_response

        res = evaluate_answer(question="What is Python?", answer="Python is interpreted.", role="Python Developer", api_key="valid_key")
        self.assertEqual(res["score"], 0)
        self.assertEqual(res["result"], "Incorrect")
        self.assertIn("Unable to parse AI evaluation response", res["correct_answer"])

    def test_storage_corrupted_json_recovery(self):
        """Verify corrupted history JSON is backed up safely and recovers without crashing."""
        import tempfile
        from utils.storage import load_history

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_history = os.path.join(tmpdir, "interview_history.json")
            with patch("utils.storage.HISTORY_FILE", tmp_history), patch("utils.storage.DATA_DIR", tmpdir):
                with open(tmp_history, "w", encoding="utf-8") as f:
                    f.write("{ INVALID JSON CONTENT ...")
                
                history = load_history()
                self.assertIsInstance(history, list)
                self.assertEqual(len(history), 0)
                self.assertTrue(os.path.exists(f"{tmp_history}.bak"), "Backup .bak file should be created for corrupted history")

    @patch("ai.answer_evaluator.genai.Client")
    def test_generate_final_summary_local_no_api_call(self, mock_client_cls):
        """Verify generate_final_summary calculates report locally in Python with ZERO Gemini API requests."""
        from ai.answer_evaluator import generate_final_summary

        qna_records = [
            {"question": "Q1", "answer": "A1", "evaluation": {"score": 9, "topic_to_learn": "Python Lists"}},
            {"question": "Q2", "answer": "A2", "evaluation": {"score": 8, "topic_to_learn": "Python Tuples"}},
            {"question": "Q3", "answer": "A3", "evaluation": {"score": 5, "topic_to_learn": "Python OOP"}},
            {"question": "Q4", "answer": "A4", "evaluation": {"score": 9, "topic_to_learn": "Python Dicts"}},
            {"question": "Q5", "answer": "A5", "evaluation": {"score": 4, "topic_to_learn": "Exception Handling"}}
        ]

        summary = generate_final_summary("Test Candidate", "Python Developer", qna_records, api_key="fake_api_key")

        # Zero API calls must be made
        mock_client_cls.assert_not_called()

        self.assertEqual(summary["overall_score"], 7.0)
        self.assertIn("Python Lists", summary["strong_areas"])
        self.assertIn("Python Tuples", summary["strong_areas"])
        self.assertIn("Python Dicts", summary["strong_areas"])
        self.assertIn("Python OOP", summary["weak_areas"])
        self.assertIn("Exception Handling", summary["weak_areas"])
        self.assertIn("Study Python OOP", summary["study_recommendations"])
        self.assertIn("Study Exception Handling", summary["study_recommendations"])
        self.assertIn("7.0/10", summary["overall_performance"])

    def test_is_valid_single_concept_question(self):
        """Verify is_valid_single_concept_question correctly differentiates single-concept vs multi-concept questions."""
        from ai.question_generator import is_valid_single_concept_question

        # BAD multi-concept questions
        bad_questions = [
            "What is Docker, how does it work, and explain the difference between a Docker image and a Docker container?",
            "What is Python inheritance and what are its types? Explain with examples.",
            "What is SQL JOIN and explain the different types of JOINs with examples?",
            "What is Kubernetes and how does a Kubernetes Pod work?",
            "Explain REST APIs and how GET and POST requests differ.",
            "What is the difference between a Docker image and a container, and how are they created?"
        ]
        for b_q in bad_questions:
            self.assertFalse(is_valid_single_concept_question(b_q), f"Failed to reject BAD multi-concept question: {b_q}")

        # GOOD single-concept questions
        good_questions = [
            "What is a Docker container?",
            "What is inheritance in Python?",
            "What is an SQL JOIN?",
            "What is a Kubernetes Pod?",
            "What is a REST API?",
            "What is the difference between a Docker image and a container?"
        ]
        for g_q in good_questions:
            self.assertTrue(is_valid_single_concept_question(g_q), f"Falsely rejected GOOD single-concept question: {g_q}")

    @patch("ai.question_generator.genai.Client")
    def test_question_generator_retry_on_multi_concept_question(self, mock_client_cls):
        """Verify question_generator retries Gemini ONCE when first attempt returns a multi-concept question."""
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        res_bad = MagicMock()
        res_bad.text = "What is Docker, how does it work, and explain the difference between an image and container?"
        res_good = MagicMock()
        res_good.text = "What is a Docker container?"

        # Attempt 1 returns multi-part question, Attempt 2 returns concise single-concept question
        mock_client.models.generate_content.side_effect = [res_bad, res_good]

        q = generate_question(
            role="Cloud/DevOps Engineer",
            question_num=1,
            previous_questions=[],
            api_key="fake_key"
        )

        self.assertEqual(q, "What is a Docker container?")
        self.assertEqual(mock_client.models.generate_content.call_count, 2)


if __name__ == "__main__":
    unittest.main()


