"""Google Gemini API integration and structured response validation."""

import json
import os
from pathlib import Path
import re
from typing import Any, Optional

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from prompt import (
    QUESTION_PAPER_SCHEMA,
    QUESTION_TYPE_LONG,
    QUESTION_TYPE_MCQ,
    QUESTION_TYPE_SHORT,
    SYSTEM_INSTRUCTION,
    VALID_DIFFICULTIES,
    VALID_QUESTION_TYPES,
    build_question_paper_prompt,
)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
FALLBACK_GEMINI_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
)
MIN_QUESTIONS = 1
MAX_QUESTIONS = 30

_PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key_here",
    "your_api_key_here",
    "paste_your_api_key_here",
    "none",
    "null",
}


class QuestionGenerationError(Exception):
    """User-friendly error raised during validation or AI question generation."""


def _load_gemini_api_key() -> str:
    """Load and validate the Gemini API key from environment variables or .env."""
    env_path = Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        # Reload .env when shell does not already provide a non-placeholder key
        current_val = os.getenv("GEMINI_API_KEY", "").strip()
        load_dotenv(dotenv_path=env_path, override=(current_val.lower() in _PLACEHOLDER_KEYS))
    else:
        load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key.lower() in _PLACEHOLDER_KEYS:
        raise QuestionGenerationError(
            "Gemini API key is missing or not configured. Please add your valid "
            "GEMINI_API_KEY in the .env file and restart or try again."
        )
    return api_key


def _validate_generation_inputs(
    *,
    input_mode: str,
    subject: str,
    topic: str,
    syllabus_text: str,
    difficulty: str,
    question_types: list[str],
    num_questions: int,
    marks_per_question: Optional[int],
) -> None:
    """Validate all user inputs before invoking the Gemini API."""
    if input_mode not in ("manual", "pdf"):
        raise QuestionGenerationError("Invalid input mode selected.")

    if input_mode == "manual":
        if not subject.strip():
            raise QuestionGenerationError("Please enter a subject name.")
        if not topic.strip():
            raise QuestionGenerationError("Please enter a topic or chapter name.")
    else:
        if not syllabus_text.strip():
            raise QuestionGenerationError(
                "Please upload a valid syllabus PDF with readable text before generating."
            )

    if difficulty not in VALID_DIFFICULTIES:
        raise QuestionGenerationError("Please select a valid difficulty level (Easy, Medium, or Hard).")

    if not question_types or not all(q_type in VALID_QUESTION_TYPES for q_type in question_types):
        raise QuestionGenerationError("Please select at least one valid question type.")

    if not isinstance(num_questions, int) or not (MIN_QUESTIONS <= num_questions <= MAX_QUESTIONS):
        raise QuestionGenerationError(
            f"Number of questions must be between {MIN_QUESTIONS} and {MAX_QUESTIONS}."
        )

    if marks_per_question is not None and (marks_per_question < 1 or marks_per_question > 100):
        raise QuestionGenerationError("Marks per question must be between 1 and 100.")


def _normalize_question_type(raw_type: Any) -> Optional[str]:
    """Normalize AI-returned question type labels into canonical values."""
    if not isinstance(raw_type, str):
        return None
    normalized = raw_type.strip().lower()
    if normalized in ("mcq", "multiple choice", "multiple choice question", "multiple choice questions"):
        return QUESTION_TYPE_MCQ
    if normalized in ("short", "short answer", "short-answer", "short answer question", "short answer questions"):
        return QUESTION_TYPE_SHORT
    if normalized in ("long", "long answer", "long-answer", "long answer question", "long answer questions"):
        return QUESTION_TYPE_LONG
    return None


def _strip_json_fences(raw_text: str) -> str:
    """Remove accidental markdown code fences surrounding JSON output."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _resolve_mcq_correct_answer(options: list[str], raw_answer: str) -> str:
    """Ensure MCQ correct_answer matches one of the four options cleanly."""
    answer = raw_answer.strip()
    if answer in options:
        return answer

    # Case-insensitive exact match
    for opt in options:
        if opt.lower() == answer.lower():
            return opt

    # Handle single-letter answers like "A", "B)", "Option C"
    letter_match = re.match(r"^(?:option\s+)?([a-d])[\.\):]?$", answer, flags=re.IGNORECASE)
    if letter_match:
        idx = ord(letter_match.group(1).upper()) - ord("A")
        if 0 <= idx < len(options):
            return options[idx]

    return answer


def _parse_and_validate_response(
    raw_text: str,
    *,
    fallback_subject: str,
    fallback_topic: str,
    requested_difficulty: str,
    requested_marks: Optional[int],
) -> dict[str, Any]:
    """Parse Gemini JSON output and validate every question safely."""
    if not raw_text or not raw_text.strip():
        raise QuestionGenerationError(
            "The AI returned an empty response. Please try generating the question paper again."
        )

    cleaned_json = _strip_json_fences(raw_text)
    try:
        payload = json.loads(cleaned_json)
    except json.JSONDecodeError as exc:
        raise QuestionGenerationError(
            "The AI returned an invalid response format. Please click Generate again."
        ) from exc

    if not isinstance(payload, dict):
        raise QuestionGenerationError(
            "The AI response structure was unexpected. Please try generating again."
        )

    raw_questions = payload.get("questions")
    if not isinstance(raw_questions, list) or len(raw_questions) == 0:
        raise QuestionGenerationError(
            "No questions were generated by the AI. Please refine your topic or try again."
        )

    validated_questions: list[dict[str, Any]] = []

    for item in raw_questions:
        if not isinstance(item, dict):
            continue

        question_text = str(item.get("question_text", "")).strip()
        if not question_text:
            continue

        q_type = _normalize_question_type(item.get("question_type"))
        if q_type is None:
            # Infer type if options exist
            raw_opts = item.get("options")
            q_type = QUESTION_TYPE_MCQ if isinstance(raw_opts, list) and len(raw_opts) >= 2 else QUESTION_TYPE_SHORT

        q_difficulty = str(item.get("difficulty", "")).strip().title()
        if q_difficulty not in VALID_DIFFICULTIES:
            q_difficulty = requested_difficulty

        correct_answer = str(item.get("correct_answer", "")).strip()
        explanation = str(item.get("explanation", "")).strip() or "No additional explanation provided."

        options: list[str] = []
        if q_type == QUESTION_TYPE_MCQ:
            raw_options = item.get("options")
            if isinstance(raw_options, list):
                options = [str(opt).strip() for opt in raw_options if str(opt).strip()]
            # Require at least 2 valid options for an MCQ; ideally 4
            if len(options) < 2:
                continue
            options = options[:4]
            if not correct_answer:
                correct_answer = options[0]
            else:
                correct_answer = _resolve_mcq_correct_answer(options, correct_answer)
        else:
            if not correct_answer:
                correct_answer = "Answer could not be extracted from the AI response."

        if requested_marks is not None and requested_marks > 0:
            marks_value = requested_marks
        else:
            raw_marks = item.get("marks")
            marks_value = int(raw_marks) if isinstance(raw_marks, (int, float)) and raw_marks > 0 else 0

        validated_questions.append(
            {
                "question_number": len(validated_questions) + 1,
                "question_type": q_type,
                "difficulty": q_difficulty,
                "question_text": question_text,
                "options": options,
                "correct_answer": correct_answer,
                "explanation": explanation,
                "marks": marks_value,
            }
        )

    if not validated_questions:
        raise QuestionGenerationError(
            "The AI returned incomplete question data. Please try generating again."
        )

    total_marks = sum(q["marks"] for q in validated_questions if q["marks"] > 0)

    return {
        "paper_title": str(payload.get("paper_title", "")).strip() or "AI-Generated Question Paper",
        "subject": str(payload.get("subject", "")).strip() or fallback_subject or "General Subject",
        "topic_summary": str(payload.get("topic_summary", "")).strip() or fallback_topic or "Uploaded Syllabus",
        "difficulty": requested_difficulty,
        "total_questions": len(validated_questions),
        "total_marks": total_marks,
        "questions": validated_questions,
    }


def _handle_gemini_api_error(exc: genai_errors.APIError) -> QuestionGenerationError:
    """Convert low-level Gemini API errors into safe, user-friendly messages."""
    status_code = getattr(exc, "code", None)
    message = str(exc).lower()

    if status_code in (401, 403) or "api key" in message or "permission" in message or "unauthorized" in message:
        return QuestionGenerationError(
            "Authentication with Google Gemini failed. Please verify your GEMINI_API_KEY in the .env file."
        )
    if status_code == 429 or "quota" in message or "rate limit" in message or "resource_exhausted" in message:
        return QuestionGenerationError(
            "Gemini API rate limit or quota has been reached. Please wait a moment and try again."
        )
    if status_code == 404 or "not found" in message:
        return QuestionGenerationError(
            "The configured Gemini model could not be reached. Please check your configuration and try again."
        )
    if status_code is not None and status_code >= 500:
        return QuestionGenerationError(
            "Google Gemini service is temporarily unavailable. Please try again in a few moments."
        )
    return QuestionGenerationError(
        "Unable to generate questions due to an AI service error. Please verify your inputs and try again."
    )


def generate_question_paper(
    *,
    input_mode: str,
    difficulty: str,
    question_types: list[str],
    num_questions: int,
    subject: str = "",
    topic: str = "",
    syllabus_text: str = "",
    marks_per_question: Optional[int] = None,
    additional_instructions: str = "",
    learning_objectives: str = "",
) -> dict[str, Any]:
    """Generate a validated, structured question paper using Google Gemini.

    Args:
        input_mode: "manual" or "pdf".
        difficulty: "Easy", "Medium", or "Hard".
        question_types: List of selected types ("MCQ", "Short Answer", "Long Answer").
        num_questions: Number of questions to generate (1-30).
        subject: Subject name (required in manual mode).
        topic: Topic or chapter name (required in manual mode).
        syllabus_text: Extracted PDF text (required in pdf mode).
        marks_per_question: Optional marks per question.
        additional_instructions: Optional extra prompt instructions.
        learning_objectives: Optional learning objectives or topic focus.

    Returns:
        Validated dictionary representing the generated question paper.

    Raises:
        QuestionGenerationError: On invalid inputs, missing key, network/API failure,
            or malformed/incomplete JSON response.
    """
    _validate_generation_inputs(
        input_mode=input_mode,
        subject=subject,
        topic=topic,
        syllabus_text=syllabus_text,
        difficulty=difficulty,
        question_types=question_types,
        num_questions=num_questions,
        marks_per_question=marks_per_question,
    )

    api_key = _load_gemini_api_key()
    configured_model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    candidate_models = list(dict.fromkeys([configured_model, *FALLBACK_GEMINI_MODELS]))

    prompt = build_question_paper_prompt(
        input_mode=input_mode,
        difficulty=difficulty,
        question_types=question_types,
        num_questions=num_questions,
        subject=subject,
        topic=topic,
        syllabus_text=syllabus_text,
        marks_per_question=marks_per_question,
        additional_instructions=additional_instructions,
        learning_objectives=learning_objectives,
    )

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        response_mime_type="application/json",
        response_schema=QUESTION_PAPER_SCHEMA,
        temperature=0.4,
    )

    try:
        client = genai.Client(api_key=api_key)
    except Exception as exc:
        raise QuestionGenerationError(
            "Unable to initialize the Google Gemini client. Please verify your API key configuration."
        ) from exc

    response = None
    last_api_error: Optional[genai_errors.APIError] = None

    for model_name in candidate_models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=config,
            )
            break
        except genai_errors.APIError as exc:
            last_api_error = exc
            status_code = getattr(exc, "code", None)
            # Retry with a fallback model only on model availability or transient overload errors
            if status_code in (404, 503):
                continue
            raise _handle_gemini_api_error(exc) from exc
        except (ConnectionError, TimeoutError, OSError) as exc:
            raise QuestionGenerationError(
                "A network error occurred while connecting to Google Gemini. Please check your internet connection and try again."
            ) from exc
        except Exception as exc:
            raise QuestionGenerationError(
                "An unexpected error occurred while generating the question paper. Please try again."
            ) from exc

    if response is None:
        if last_api_error is not None:
            raise _handle_gemini_api_error(last_api_error) from last_api_error
        raise QuestionGenerationError(
            "Unable to generate questions right now. Please try again in a few moments."
        )

    raw_response_text = getattr(response, "text", "") or ""
    return _parse_and_validate_response(
        raw_response_text,
        fallback_subject=subject.strip(),
        fallback_topic=topic.strip(),
        requested_difficulty=difficulty,
        requested_marks=marks_per_question,
    )
