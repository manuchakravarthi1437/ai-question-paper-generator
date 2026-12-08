"""Prompt templates and structured JSON schema for Gemini question paper generation."""

from typing import Any, Optional

QUESTION_TYPE_MCQ = "MCQ"
QUESTION_TYPE_SHORT = "Short Answer"
QUESTION_TYPE_LONG = "Long Answer"

VALID_QUESTION_TYPES = (
    QUESTION_TYPE_MCQ,
    QUESTION_TYPE_SHORT,
    QUESTION_TYPE_LONG,
)

VALID_DIFFICULTIES = ("Easy", "Medium", "Hard")

SYSTEM_INSTRUCTION = (
    "You are an experienced academic question-paper setter. Generate educationally "
    "appropriate questions strictly based on the supplied subject, topic, or syllabus. "
    "Follow the selected difficulty level and question types. For every question, "
    "provide the correct answer and a clear explanation. Avoid duplicate questions "
    "and return the result in valid structured JSON."
)

# OpenAPI/JSON schema passed to Gemini's structured output configuration
QUESTION_PAPER_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "paper_title": {"type": "STRING"},
        "subject": {"type": "STRING"},
        "topic_summary": {"type": "STRING"},
        "difficulty": {"type": "STRING"},
        "questions": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "question_number": {"type": "INTEGER"},
                    "question_type": {
                        "type": "STRING",
                        "enum": list(VALID_QUESTION_TYPES),
                    },
                    "difficulty": {
                        "type": "STRING",
                        "enum": list(VALID_DIFFICULTIES),
                    },
                    "question_text": {"type": "STRING"},
                    "options": {
                        "type": "ARRAY",
                        "items": {"type": "STRING"},
                    },
                    "correct_answer": {"type": "STRING"},
                    "explanation": {"type": "STRING"},
                    "marks": {"type": "INTEGER"},
                },
                "required": [
                    "question_number",
                    "question_type",
                    "difficulty",
                    "question_text",
                    "options",
                    "correct_answer",
                    "explanation",
                ],
            },
        },
    },
    "required": ["paper_title", "subject", "topic_summary", "difficulty", "questions"],
}


def compute_type_distribution(
    question_types: list[str],
    total_questions: int,
) -> dict[str, int]:
    """Distribute total_questions as evenly as possible across selected question types."""
    if not question_types or total_questions <= 0:
        return {}

    base_count, remainder = divmod(total_questions, len(question_types))
    distribution: dict[str, int] = {}
    for index, q_type in enumerate(question_types):
        count = base_count + (1 if index < remainder else 0)
        if count > 0:
            distribution[q_type] = count
    return distribution


def build_question_paper_prompt(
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
) -> str:
    """Build a detailed prompt instructing Gemini to generate a structured question paper.

    Args:
        input_mode: Either "manual" or "pdf".
        difficulty: Selected difficulty ("Easy", "Medium", or "Hard").
        question_types: Non-empty list of selected types from VALID_QUESTION_TYPES.
        num_questions: Total number of questions to generate.
        subject: Subject name (used in manual mode, optional hint in pdf mode).
        topic: Topic or chapter name (used in manual mode).
        syllabus_text: Extracted syllabus text (used in pdf mode).
        marks_per_question: Optional marks assigned per question.
        additional_instructions: Optional extra constraints from the user.
        learning_objectives: Optional learning objectives or topic focus.

    Returns:
        Formatted prompt string for Gemini.
    """
    distribution = compute_type_distribution(question_types, num_questions)
    distribution_lines = "\n".join(
        f"- {q_type}: exactly {count} question(s)"
        for q_type, count in distribution.items()
    )

    if input_mode == "pdf":
        source_section = (
            "### Source Material: Uploaded Syllabus PDF\n"
            f"Subject (if specified): {subject.strip() or 'Infer from syllabus'}\n"
            "Use ONLY the syllabus content below to create questions:\n"
            "--- BEGIN SYLLABUS ---\n"
            f"{syllabus_text.strip()}\n"
            "--- END SYLLABUS ---"
        )
    else:
        source_section = (
            "### Source Material: Manual Subject & Topic\n"
            f"- Subject: {subject.strip()}\n"
            f"- Topic / Chapter: {topic.strip()}"
        )

    optional_sections: list[str] = []
    if marks_per_question is not None and marks_per_question > 0:
        optional_sections.append(
            f"- Marks per question: Assign {marks_per_question} mark(s) to every question "
            f"and set `marks` to {marks_per_question}."
        )
    else:
        optional_sections.append(
            "- Marks per question: Not configured (set `marks` to 0)."
        )

    if learning_objectives.strip():
        optional_sections.append(
            f"- Learning Objectives / Topic Focus: {learning_objectives.strip()}"
        )

    if additional_instructions.strip():
        optional_sections.append(
            f"- Additional Instructions: {additional_instructions.strip()}"
        )

    optional_block = "\n".join(optional_sections)

    difficulty_guidance = {
        "Easy": (
            "Focus on foundational recall, core definitions, direct concepts, and "
            "straightforward comprehension."
        ),
        "Medium": (
            "Focus on conceptual understanding, application of principles, comparisons, "
            "and multi-step reasoning."
        ),
        "Hard": (
            "Focus on deep analysis, synthesis, edge cases, problem-solving, critical "
            "evaluation, and complex scenarios."
        ),
    }.get(difficulty, "")

    return f"""Generate a complete academic question paper based strictly on the details below.

{source_section}

### Question Paper Configuration
- Difficulty Level: {difficulty} ({difficulty_guidance})
- Total Number of Questions: {num_questions}
- Required Question Breakdown (must total {num_questions}):
{distribution_lines}

### Optional Preferences
{optional_block}

### Question Type & Formatting Rules
1. **MCQ (`question_type`: "MCQ")**:
   - Provide **exactly 4** plausible, distinct answer choices in `options`.
   - Do NOT add prefixes like "A.", "B.", "1)", or "(a)" to the option strings; provide only the clean option text.
   - Set `correct_answer` to the **exact string** of the correct option from `options`.
   - Set `explanation` to a clear, concise explanation of why that answer is correct.
2. **Short Answer (`question_type`: "Short Answer")**:
   - Set `options` to an empty list `[]`.
   - Set `correct_answer` to a concise, accurate suggested answer (2 to 4 sentences).
   - Set `explanation` to a brief explanation highlighting the core concept or reasoning.
3. **Long Answer (`question_type`: "Long Answer")**:
   - Set `options` to an empty list `[]`.
   - Set `correct_answer` to a well-structured, detailed model answer covering all major points.
   - Set `explanation` to the key points / marking rubric expected in a full-credit student answer.

### Quality Requirements
- Number questions sequentially starting from 1 (`question_number`: 1..{num_questions}).
- Ensure zero duplicate or near-duplicate questions.
- Every question must match the selected difficulty level (`{difficulty}`).
- Return ONLY valid JSON matching the required schema with no markdown code fences or extra commentary.
"""
