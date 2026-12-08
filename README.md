# AI Question Paper Generator

> **Generate smart, syllabus-based question papers in seconds using Generative AI.**

An educational SaaS-style web application built with **Python**, **Streamlit**, **PyPDF**, and **Google Gemini (`google-genai`)**. Designed for teachers, educators, and students to generate structured question papers—complete with verified answers and clear explanations—from either manual topics or uploaded syllabus PDFs.

---

## Features

- **Dual Input Modes:**
  - **Manual Input:** Enter any subject, topic/chapter, and optional instructions.
  - **Upload Syllabus PDF:** Upload a syllabus PDF (up to 10 MB), preview extracted curriculum text, and generate strictly syllabus-aligned questions.
- **Flexible Question Configuration:**
  - **Difficulty Levels:** Easy, Medium, Hard.
  - **Question Types:** Multiple Choice Questions (MCQ), Short Answer Questions, and Long Answer Questions (select any combination).
  - **Question Count:** Generate 1 to 30 questions per paper.
  - **Optional Settings:** Marks per question, learning objectives / topic focus, and additional instructions.
- **Structured On-Screen Display:**
  - Questions are organized cleanly by section (MCQ, Short Answer, Long Answer).
  - Every question includes an expandable section right alongside it for the correct/model answer and explanation.
- **Built-in Validation & Error Handling:**
  - Validates inputs, PDF files, extracted content, API key configuration, and Gemini JSON responses with clear, user-friendly messages.

---

## Technology Stack

- **Frontend:** Streamlit
- **Backend:** Python 3.10+
- **AI Model:** Google Gemini API (`gemini-3.5-flash`)
- **AI SDK:** `google-genai`
- **PDF Processing:** PyPDF (`pypdf`)
- **Configuration:** Python `dotenv` (`python-dotenv`)
- **Data Format:** Structured JSON via Gemini `response_schema`

---

## Project Structure

```text
ai-question-paper-generator/
│
├── app.py              # Main Streamlit UI and interactive workflow
├── ai_generator.py     # Gemini API integration and JSON response validation
├── prompt.py           # Prompt engineering and structured JSON schema
├── pdf_reader.py       # In-memory PDF validation and text extraction
├── requirements.txt    # Python package dependencies
├── .env                # Local environment file for your Gemini API key (ignored by Git)
├── .env.example        # Template showing required environment variables
├── .gitignore          # Excludes .env, virtual environments, and cache files
└── README.md           # Setup, usage, and troubleshooting documentation
```

---

## How to Obtain a Google Gemini API Key

1. Go to **Google AI Studio**: [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Sign in with your Google account.
3. Click **Create API key** (choose an existing Google Cloud project or create a new one).
4. Copy the generated API key and keep it private—never share it publicly or commit it to Git.

---

## Installation & Setup (Windows)

### 1. Open the Project Directory

Open **Command Prompt** or **PowerShell** and navigate to the project folder:

```powershell
cd path\to\ai-question-paper-generator
```

### 2. Create and Activate a Virtual Environment

```powershell
python -m venv .venv
```

Activate the virtual environment:

- **In PowerShell:**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
  *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` once, then activate again.)*

- **In Command Prompt (CMD):**
  ```cmd
  .venv\Scripts\activate.bat
  ```

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure Your Gemini API Key

Open the `.env` file (or copy `.env.example` to `.env`) and replace the placeholder with your actual Gemini API key:

```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

*(Optional)* You can also specify a different Gemini model in `.env` if needed:

```env
GEMINI_MODEL=gemini-3.5-flash
```

---

## Running the Application

Start the Streamlit development server:

```powershell
streamlit run app.py
```

Streamlit will open the application in your default web browser at `http://localhost:8501`.

---

## Testing Guide

### Test 1: Manual Input Mode
1. Click **Generate Question Paper** or scroll to the generator section.
2. Keep **Manual Input** selected.
3. Enter:
   - **Subject Name:** `Database Management Systems`
   - **Topic or Chapter Name:** `Normalization and Functional Dependencies`
   - **Additional Instructions (Optional):** `Include questions on 2NF, 3NF, and BCNF.`
4. Choose **Difficulty:** `Medium`, check **Multiple Choice (MCQ)** and **Short Answer**, and set **Number of Questions** to `6`.
5. Click **Generate Question Paper**.
6. Verify that 6 questions appear grouped by section, and click each **View Answer & Explanation** expander to inspect answers and explanations.

### Test 2: Upload Syllabus PDF Mode
1. Switch the input method to **Upload Syllabus PDF**.
2. Upload a text-based `.pdf` syllabus file (under 10 MB).
3. Confirm the filename and character/page count banner appears, and open **Preview Extracted Syllabus Text** to verify the syllabus text.
4. Select **Difficulty:** `Hard`, check **Long Answer** (and optionally **MCQ**), enable **Assign marks per question** (e.g., `5`), and set **Number of Questions** to `4`.
5. Click **Generate Question Paper** and verify that generated questions match the uploaded syllabus content and show `5 Marks` badges.

---

## Troubleshooting Common Errors

| Issue / Error Message | Cause | How to Fix |
| :--- | :--- | :--- |
| **"Gemini API key is missing or not configured."** | `.env` still has the placeholder or `GEMINI_API_KEY` is blank. | Open `.env`, paste your valid key from Google AI Studio without quotes/spaces, save, and click **Generate Question Paper** again. |
| **"Authentication with Google Gemini failed."** | The API key is invalid, revoked, or mistyped. | Generate a fresh API key in Google AI Studio and update `.env`. |
| **"Gemini API rate limit or quota has been reached."** | Too many requests in a short period or free-tier quota exhausted. | Wait 30–60 seconds before retrying, or reduce the number of questions per request. |
| **"No readable text was found in this PDF."** | The uploaded PDF is a scanned document or image-only PDF. | Export or convert the syllabus to a text-searchable PDF, or use **Manual Input**. |
| **"This PDF is password-protected."** | The uploaded PDF requires a password to open. | Remove the password restriction and re-upload an unlocked PDF. |
| **PowerShell `Activate.ps1 cannot be loaded` error** | Windows PowerShell default script execution policy. | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` in PowerShell, or activate using Command Prompt (`activate.bat`). |
| **`streamlit` command not recognized** | Virtual environment is not activated or dependencies weren't installed. | Activate `.venv` and run `pip install -r requirements.txt`, or run `python -m streamlit run app.py`. |
