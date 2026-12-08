"""Main Streamlit application for the AI-Based Question Paper Generator."""

import html
from typing import Any, Optional

import streamlit as st

from ai_generator import (
    MAX_QUESTIONS,
    MIN_QUESTIONS,
    QuestionGenerationError,
    generate_question_paper,
)
from pdf_reader import PDFExtractionError, PDFExtractionResult, extract_text_from_pdf
from prompt import (
    QUESTION_TYPE_LONG,
    QUESTION_TYPE_MCQ,
    QUESTION_TYPE_SHORT,
    VALID_DIFFICULTIES,
)

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Question Paper Generator",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# ---------------------------------------------------------------------------
# Custom Educational SaaS Styling
# ---------------------------------------------------------------------------
def _inject_custom_css() -> None:
    """Apply clean, responsive educational SaaS styles with blue & purple accents."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --primary-blue: #2563EB;
            --primary-purple: #7C3AED;
            --surface-bg: #F8FAFC;
            --card-bg: #FFFFFF;
            --border-color: #E2E8F0;
            --text-main: #0F172A;
            --text-muted: #475569;
        }

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            color: var(--text-main);
        }

        .stApp {
            background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 35%, #F8FAFC 100%);
            color: #0F172A;
        }

        /* Force crisp dark typography & light inputs across OS dark/light modes */
        [data-testid="stAppViewContainer"] h1:not(.hero-title),
        [data-testid="stAppViewContainer"] h2:not(.paper-title):not(.section-heading),
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4,
        [data-testid="stHeadingWithActionElements"] {
            color: #0F172A !important;
        }

        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li {
            color: #1E293B;
        }

        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stRadio"] label,
        [data-testid="stRadio"] label p,
        [data-testid="stCheckbox"] label,
        [data-testid="stCheckbox"] label p {
            color: #1E293B !important;
            font-weight: 500;
        }

        [data-baseweb="input"],
        [data-baseweb="base-input"],
        [data-baseweb="textarea"] {
            background-color: #FFFFFF !important;
            border-color: #CBD5E1 !important;
            border-radius: 10px !important;
        }

        [data-baseweb="input"] input,
        [data-baseweb="textarea"] textarea,
        input[type="text"],
        input[type="number"],
        textarea {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
            caret-color: #2563EB !important;
        }

        input::placeholder,
        textarea::placeholder {
            color: #64748B !important;
            -webkit-text-fill-color: #64748B !important;
            opacity: 1 !important;
        }

        [data-testid="stNumberInput"] button {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
            border-color: #CBD5E1 !important;
        }

        [data-testid="stNumberInput"] button svg {
            fill: #0F172A !important;
        }

        [data-testid="stExpander"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 12px !important;
        }

        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span {
            color: #0F172A !important;
            font-weight: 600 !important;
        }

        [data-testid="stExpander"] summary svg {
            fill: #334155 !important;
        }

        [data-testid="stFileUploaderDropzone"] {
            background-color: #F8FAFC !important;
            border: 1.5px dashed #93C5FD !important;
            color: #0F172A !important;
        }

        [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] div {
            color: #334155 !important;
        }

        [data-testid="stMetricLabel"] p {
            color: #475569 !important;
            font-weight: 600 !important;
        }

        [data-testid="stMetricValue"] div {
            color: #0F172A !important;
        }

        [data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border-color: #E2E8F0 !important;
            border-radius: 16px !important;
        }

        .block-container {
            max-width: 1140px;
            padding-top: 1.25rem;
            padding-bottom: 3.5rem;
        }

        /* Top SaaS Navigation Bar */
        .top-navbar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem;
            background: rgba(255, 255, 255, 0.92);
            backdrop-filter: blur(10px);
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 0.75rem 1.25rem;
            margin-bottom: 1.35rem;
            box-shadow: 0 4px 18px -10px rgba(15, 23, 42, 0.12);
        }

        .nav-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
        }

        .nav-logo {
            width: 38px;
            height: 38px;
            border-radius: 11px;
            background: linear-gradient(135deg, #2563EB 0%, #7C3AED 100%);
            color: #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.2rem;
            box-shadow: 0 6px 14px -6px rgba(37, 99, 235, 0.55);
        }

        .nav-title {
            font-size: 1rem;
            font-weight: 800;
            color: #0F172A;
            line-height: 1.15;
        }

        .nav-tagline {
            font-size: 0.74rem;
            font-weight: 600;
            color: #64748B;
        }

        .nav-right {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.85rem;
        }

        .nav-link {
            font-size: 0.85rem;
            font-weight: 600;
            color: #475569 !important;
            text-decoration: none !important;
            padding: 0.25rem 0.5rem;
            border-radius: 8px;
            transition: color 0.15s ease, background 0.15s ease;
        }

        .nav-link:hover {
            color: #2563EB !important;
            background: #EFF6FF;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.76rem;
            font-weight: 700;
            color: #047857;
            background: #ECFDF5;
            border: 1px solid #A7F3D0;
            padding: 0.28rem 0.7rem;
            border-radius: 999px;
        }

        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #10B981;
            display: inline-block;
        }

        /* Hero Banner */
        .hero-card {
            background:
                radial-gradient(circle at top right, rgba(124, 58, 237, 0.11), transparent 48%),
                radial-gradient(circle at bottom left, rgba(37, 99, 235, 0.10), transparent 52%),
                linear-gradient(135deg, #F8FAFF 0%, #FFFFFF 60%, #F5F3FF 100%);
            border: 1px solid #DBEAFE;
            border-radius: 22px;
            padding: 2.2rem 2.1rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 18px 40px -20px rgba(37, 99, 235, 0.25);
        }

        .hero-grid {
            display: grid;
            grid-template-columns: 1.35fr 0.95fr;
            gap: 1.75rem;
            align-items: center;
        }

        .hero-badge {
            display: inline-block;
            background: linear-gradient(90deg, #2563EB, #7C3AED);
            color: #FFFFFF;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 0.34rem 0.85rem;
            border-radius: 999px;
            margin-bottom: 0.85rem;
            box-shadow: 0 4px 12px -4px rgba(37, 99, 235, 0.45);
        }

        .hero-title {
            font-size: clamp(1.95rem, 3.5vw, 2.75rem);
            font-weight: 800;
            line-height: 1.15;
            letter-spacing: -0.02em;
            margin: 0 0 0.65rem 0;
            background: linear-gradient(90deg, #1E3A8A 0%, #2563EB 45%, #7C3AED 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .hero-subtitle {
            font-size: 1.08rem;
            font-weight: 600;
            color: #1E293B;
            margin: 0 0 0.8rem 0;
            line-height: 1.45;
        }

        .hero-description {
            font-size: 0.93rem;
            color: #475569;
            line-height: 1.6;
            margin: 0 0 1.15rem 0;
        }

        .hero-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-bottom: 1.35rem;
        }

        .hero-chip {
            font-size: 0.79rem;
            font-weight: 600;
            color: #1E3A8A;
            background: #FFFFFF;
            border: 1px solid #DBEAFE;
            padding: 0.28rem 0.7rem;
            border-radius: 999px;
            box-shadow: 0 2px 6px -4px rgba(37, 99, 235, 0.2);
        }

        .hero-actions {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.85rem;
        }

        .cta-btn {
            display: inline-block;
            background: linear-gradient(90deg, #2563EB 0%, #7C3AED 100%);
            color: #FFFFFF !important;
            text-decoration: none !important;
            font-weight: 700;
            font-size: 0.95rem;
            padding: 0.78rem 1.55rem;
            border-radius: 12px;
            box-shadow: 0 10px 22px -8px rgba(37, 99, 235, 0.55);
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }

        .cta-btn:hover {
            transform: translateY(-1px);
            box-shadow: 0 14px 26px -8px rgba(124, 58, 237, 0.5);
        }

        .secondary-link {
            font-size: 0.88rem;
            font-weight: 600;
            color: #4F46E5 !important;
            text-decoration: none !important;
            padding: 0.5rem 0.4rem;
        }

        .secondary-link:hover {
            text-decoration: underline !important;
        }

        /* Hero Right Preview Mockup */
        .hero-preview-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 16px;
            padding: 1.15rem;
            box-shadow: 0 16px 32px -18px rgba(15, 23, 42, 0.22);
        }

        .preview-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-bottom: 0.65rem;
            margin-bottom: 0.75rem;
            border-bottom: 1px solid #F1F5F9;
        }

        .preview-label {
            font-size: 0.74rem;
            font-weight: 700;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        .preview-pill {
            font-size: 0.72rem;
            font-weight: 700;
            color: #2563EB;
            background: #EFF6FF;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
        }

        .preview-q {
            font-size: 0.86rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.65rem;
            line-height: 1.45;
        }

        .preview-opts {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.4rem;
            margin-bottom: 0.65rem;
        }

        .preview-opt {
            font-size: 0.76rem;
            color: #334155;
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 0.35rem 0.5rem;
        }

        .preview-opt-correct {
            background: #ECFDF5;
            border-color: #6EE7B7;
            color: #065F46;
            font-weight: 600;
        }

        .preview-footer {
            font-size: 0.75rem;
            font-weight: 600;
            color: #7C3AED;
            background: #F5F3FF;
            border-radius: 8px;
            padding: 0.4rem 0.6rem;
        }

        /* How it works bar */
        .how-it-works {
            background: #FFFFFF;
            border: 1px solid var(--border-color);
            border-radius: 18px;
            padding: 1.35rem 1.5rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 6px 20px -12px rgba(15, 23, 42, 0.1);
        }

        .how-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-bottom: 0.25rem;
        }

        .step-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1.1rem;
            margin-top: 0.85rem;
        }

        .step-item {
            display: flex;
            align-items: flex-start;
            gap: 0.8rem;
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.9rem;
        }

        .step-num {
            flex-shrink: 0;
            width: 32px;
            height: 32px;
            border-radius: 10px;
            background: linear-gradient(135deg, #2563EB, #7C3AED);
            color: #FFFFFF;
            font-weight: 800;
            font-size: 0.82rem;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 10px -4px rgba(37, 99, 235, 0.5);
        }

        .step-text strong {
            display: block;
            font-size: 0.93rem;
            color: #0F172A;
            margin-bottom: 0.18rem;
        }

        .step-text span {
            font-size: 0.83rem;
            color: #475569;
            line-height: 1.45;
        }

        /* Feature Cards */
        .feature-card {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 18px;
            padding: 1.45rem;
            height: 100%;
            box-shadow: 0 8px 24px -14px rgba(15, 23, 42, 0.14);
            transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
        }

        .feature-top-blue { border-top: 4px solid #2563EB; }
        .feature-top-purple { border-top: 4px solid #7C3AED; }
        .feature-top-indigo { border-top: 4px solid #4F46E5; }

        .feature-card:hover {
            border-color: #93C5FD;
            transform: translateY(-3px);
            box-shadow: 0 14px 28px -16px rgba(37, 99, 235, 0.22);
        }

        .feature-icon {
            width: 46px;
            height: 46px;
            border-radius: 13px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.4rem;
            margin-bottom: 0.9rem;
        }

        .icon-blue { background: #EFF6FF; color: #2563EB; border: 1px solid #BFDBFE; }
        .icon-purple { background: #F5F3FF; color: #7C3AED; border: 1px solid #DDD6FE; }
        .icon-indigo { background: #EEF2FF; color: #4F46E5; border: 1px solid #C7D2FE; }

        .feature-title {
            font-size: 1.06rem;
            font-weight: 700;
            color: #0F172A;
            margin-bottom: 0.45rem;
        }

        .feature-desc {
            font-size: 0.89rem;
            color: #475569;
            line-height: 1.55;
            margin: 0 0 0.85rem 0;
        }

        .feature-tag {
            display: inline-block;
            font-size: 0.74rem;
            font-weight: 700;
            color: #334155;
            background: #F1F5F9;
            padding: 0.22rem 0.6rem;
            border-radius: 999px;
        }

        /* Section Containers */
        .section-heading {
            font-size: 1.5rem;
            font-weight: 800;
            color: #0F172A;
            margin: 2rem 0 0.3rem 0;
            letter-spacing: -0.01em;
        }

        .section-caption {
            font-size: 0.94rem;
            color: #475569;
            margin-bottom: 1.15rem;
        }

        .step-pill {
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            color: #2563EB;
            background: #EFF6FF;
            border: 1px solid #BFDBFE;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            margin-bottom: 0.3rem;
        }

        /* Summary Strip & KPI Grid */
        .paper-header-card {
            background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFF 65%, #F5F3FF 100%);
            border: 1px solid #CBD5E1;
            border-left: 6px solid #2563EB;
            border-radius: 18px;
            padding: 1.4rem 1.6rem;
            margin: 1rem 0 1.1rem 0;
            box-shadow: 0 10px 26px -16px rgba(37, 99, 235, 0.22);
        }

        .paper-kicker {
            font-size: 0.73rem;
            font-weight: 800;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: #7C3AED;
            margin-bottom: 0.3rem;
        }

        .paper-title {
            font-size: 1.38rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0 0 0.35rem 0;
        }

        .paper-meta {
            font-size: 0.91rem;
            color: #475569;
            margin: 0;
        }

        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
            gap: 0.85rem;
            margin-bottom: 1.25rem;
        }

        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 0.9rem 1.1rem;
            box-shadow: 0 4px 14px -10px rgba(15, 23, 42, 0.14);
        }

        .kpi-label {
            font-size: 0.77rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.25rem;
        }

        .kpi-value {
            font-size: 1.35rem;
            font-weight: 800;
            color: #0F172A;
        }

        /* Question Cards */
        .question-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #2563EB;
            border-radius: 14px;
            padding: 1.2rem 1.35rem 1rem 1.35rem;
            margin-bottom: 0.6rem;
            box-shadow: 0 4px 16px -10px rgba(15, 23, 42, 0.14);
        }

        .q-card-mcq { border-left-color: #2563EB; }
        .q-card-short { border-left-color: #7C3AED; }
        .q-card-long { border-left-color: #4F46E5; }

        .q-top-row {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.5rem;
            margin-bottom: 0.7rem;
        }

        .q-num {
            font-weight: 800;
            font-size: 0.96rem;
            color: #1E3A8A;
        }

        .badge-group {
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
        }

        .badge {
            font-size: 0.76rem;
            font-weight: 700;
            padding: 0.22rem 0.68rem;
            border-radius: 999px;
            display: inline-block;
        }

        .badge-type {
            background: #EFF6FF;
            color: #1D4ED8;
            border: 1px solid #BFDBFE;
        }

        .badge-easy {
            background: #ECFDF5;
            color: #047857;
            border: 1px solid #A7F3D0;
        }

        .badge-medium {
            background: #FFFBEB;
            color: #B45309;
            border: 1px solid #FDE68A;
        }

        .badge-hard {
            background: #FEF2F2;
            color: #B91C1C;
            border: 1px solid #FECACA;
        }

        .badge-marks {
            background: #F5F3FF;
            color: #6D28D9;
            border: 1px solid #DDD6FE;
        }

        .q-text {
            font-size: 1.02rem;
            font-weight: 600;
            color: #0F172A;
            line-height: 1.58;
            margin-bottom: 0.75rem;
        }

        .mcq-options {
            list-style: none;
            padding: 0;
            margin: 0.4rem 0 0.15rem 0;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 0.55rem;
        }

        .mcq-option {
            display: flex;
            align-items: flex-start;
            gap: 0.6rem;
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.6rem 0.8rem;
            font-size: 0.91rem;
            line-height: 1.45;
            color: #1E293B;
            transition: border-color 0.15s ease, background 0.15s ease;
        }

        .mcq-option:hover {
            border-color: #93C5FD;
            background: #EFF6FF;
        }

        .mcq-letter {
            flex-shrink: 0;
            width: 24px;
            height: 24px;
            border-radius: 50%;
            background: #EFF6FF;
            border: 1px solid #BFDBFE;
            color: #1D4ED8;
            font-weight: 800;
            font-size: 0.78rem;
            display: inline-flex;
            align-items: center;
            justify-content: center;
        }

        .type-section-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.5rem;
            background: linear-gradient(90deg, #EFF6FF 0%, #F5F3FF 100%);
            border: 1px solid #DBEAFE;
            border-radius: 12px;
            padding: 0.7rem 1.05rem;
            margin: 1.4rem 0 0.9rem 0;
            font-weight: 800;
            font-size: 1.04rem;
            color: #1E293B;
        }

        .section-count-pill {
            font-size: 0.76rem;
            font-weight: 700;
            color: #4F46E5;
            background: #FFFFFF;
            border: 1px solid #DDD6FE;
            padding: 0.2rem 0.65rem;
            border-radius: 999px;
        }

        /* Footer */
        .app-footer {
            margin-top: 2.75rem;
            padding: 1.15rem 1rem;
            border-top: 1px solid #E2E8F0;
            text-align: center;
            font-size: 0.83rem;
            color: #64748B;
        }

        /* Streamlit primary button enhancement */
        div.stButton > button[kind="primary"],
        div.stButton > button[kind="primary"] p {
            background: linear-gradient(90deg, #2563EB 0%, #7C3AED 100%);
            border: none;
            border-radius: 10px;
            font-weight: 700;
            color: #FFFFFF !important;
        }

        div.stButton > button[kind="primary"] {
            padding: 0.62rem 1.25rem;
            box-shadow: 0 8px 18px -8px rgba(37, 99, 235, 0.55);
        }

        div.stButton > button[kind="secondary"] {
            background-color: #FFFFFF !important;
            color: #1E293B !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px;
            font-weight: 600;
        }

        div.stButton > button[kind="secondary"] p {
            color: #1E293B !important;
        }

        @media (max-width: 860px) {
            .hero-grid {
                grid-template-columns: 1fr;
            }
        }

        @media (max-width: 640px) {
            .hero-card {
                padding: 1.5rem 1.2rem;
            }
            .block-container {
                padding-top: 0.75rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_html(markup: str) -> None:
    """Render HTML cleanly in Streamlit without Markdown treating indentation as code blocks."""
    compact_html = "\n".join(line.lstrip() for line in markup.splitlines() if line.strip())
    st.markdown(compact_html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session State Management
# ---------------------------------------------------------------------------
def _init_session_state() -> None:
    """Initialize required session state keys safely."""
    defaults: dict[str, Any] = {
        "form_reset_counter": 0,
        "generated_paper": None,
        "pdf_cache_key": None,
        "pdf_extraction": None,
        "pdf_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _reset_application_state() -> None:
    """Clear all inputs, cached PDF content, and generated question papers."""
    st.session_state["form_reset_counter"] += 1
    st.session_state["generated_paper"] = None
    st.session_state["pdf_cache_key"] = None
    st.session_state["pdf_extraction"] = None
    st.session_state["pdf_error"] = None


# ---------------------------------------------------------------------------
# UI Sections
# ---------------------------------------------------------------------------
def _render_home_section() -> None:
    """Render the top navbar, split hero banner, workflow stepper, and feature cards."""
    _render_html(
        """
        <div class="top-navbar">
            <div class="nav-brand">
                <div class="nav-logo">🎓</div>
                <div>
                    <div class="nav-title">AI Question Paper Generator</div>
                    <div class="nav-tagline">Smart Academic Assessment Studio</div>
                </div>
            </div>
            <div class="nav-right">
                <a class="nav-link" href="#how-it-works">How It Works</a>
                <a class="nav-link" href="#key-features">Features</a>
                <a class="nav-link" href="#question-generator">Generator</a>
                <span class="status-pill"><span class="status-dot"></span>Gemini AI Ready</span>
            </div>
        </div>
        """
    )

    _render_html(
        """
        <div class="hero-card">
            <div class="hero-grid">
                <div>
                    <div class="hero-badge">Powered by Google Gemini AI</div>
                    <h1 class="hero-title">AI Question Paper Generator</h1>
                    <p class="hero-subtitle">
                        Generate smart, syllabus-based question papers in seconds using Generative AI.
                    </p>
                    <p class="hero-description">
                        Built for professors, educators, and students to create balanced assessments
                        effortlessly. Enter any subject and topic or upload a syllabus PDF to generate
                        structured MCQs, short-answer, and long-answer questions with answers and
                        explanations right on screen.
                    </p>
                    <div class="hero-chips">
                        <span class="hero-chip">⚡ Instant Generation</span>
                        <span class="hero-chip">📄 Syllabus PDF Grounded</span>
                        <span class="hero-chip">🎯 Easy / Medium / Hard</span>
                        <span class="hero-chip">✅ Verified Explanations</span>
                    </div>
                    <div class="hero-actions">
                        <a class="cta-btn" href="#question-generator">🚀 Generate Question Paper</a>
                        <a class="secondary-link" href="#how-it-works">See how it works →</a>
                    </div>
                </div>
                <div class="hero-preview-card">
                    <div class="preview-topbar">
                        <span class="preview-label">Sample Output Preview</span>
                        <span class="preview-pill">MCQ • Medium • 2 Marks</span>
                    </div>
                    <div class="preview-q">
                        Q1. Which normal form eliminates transitive functional dependencies in a relational schema?
                    </div>
                    <div class="preview-opts">
                        <div class="preview-opt"><strong>A.</strong> First Normal Form (1NF)</div>
                        <div class="preview-opt"><strong>B.</strong> Second Normal Form (2NF)</div>
                        <div class="preview-opt preview-opt-correct"><strong>C.</strong> Third Normal Form (3NF) ✓</div>
                        <div class="preview-opt"><strong>D.</strong> Unnormalized Form (UNF)</div>
                    </div>
                    <div class="preview-footer">
                        ▸ Expandable Answer &amp; Explanation attached inline
                    </div>
                </div>
            </div>
        </div>
        """
    )

    _render_html('<div id="how-it-works"></div>')
    _render_html(
        """
        <div class="how-it-works">
            <div class="how-header">
                <strong style="font-size: 1.02rem; color: #0F172A;">How It Works</strong>
                <span style="font-size: 0.82rem; color: #64748B; font-weight: 600;">3 Simple Steps to a Complete Question Paper</span>
            </div>
            <div class="step-grid">
                <div class="step-item">
                    <div class="step-num">01</div>
                    <div class="step-text">
                        <strong>Provide Source Material</strong>
                        <span>Enter a subject and topic manually or upload your course syllabus PDF.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">02</div>
                    <div class="step-text">
                        <strong>Configure Your Paper</strong>
                        <span>Pick difficulty level, question types, total count, and optional marks.</span>
                    </div>
                </div>
                <div class="step-item">
                    <div class="step-num">03</div>
                    <div class="step-text">
                        <strong>Review Instant Answers</strong>
                        <span>Inspect organized questions with expandable answers and explanations.</span>
                    </div>
                </div>
            </div>
        </div>
        """
    )

    _render_html('<div id="key-features"></div>')
    col1, col2, col3 = st.columns(3, gap="medium")

    with col1:
        _render_html(
            """
            <div class="feature-card feature-top-blue">
                <div class="feature-icon icon-blue">📝</div>
                <div class="feature-title">Generate from Topics</div>
                <p class="feature-desc">
                    Type any subject and chapter name—from Data Structures to Organic Chemistry—and
                    generate targeted exam or practice questions immediately.
                </p>
                <span class="feature-tag">Manual Topic Input</span>
            </div>
            """
        )

    with col2:
        _render_html(
            """
            <div class="feature-card feature-top-purple">
                <div class="feature-icon icon-purple">📄</div>
                <div class="feature-title">Upload Syllabus PDF</div>
                <p class="feature-desc">
                    Upload your official syllabus PDF, preview the extracted curriculum text, and
                    keep every generated question aligned with your course units.
                </p>
                <span class="feature-tag">PyPDF Text Extraction</span>
            </div>
            """
        )

    with col3:
        _render_html(
            """
            <div class="feature-card feature-top-indigo">
                <div class="feature-icon icon-indigo">🤖</div>
                <div class="feature-title">AI-Powered Questions</div>
                <p class="feature-desc">
                    Create MCQs, short-answer, and long-answer questions tailored to Easy, Medium,
                    or Hard difficulty—complete with answers and clear explanations.
                </p>
                <span class="feature-tag">MCQ • Short • Long</span>
            </div>
            """
        )


def _render_input_section(reset_idx: int) -> dict[str, Any]:
    """Render input method switcher (Manual Input vs Upload Syllabus PDF)."""
    _render_html('<div id="question-generator"></div>')
    _render_html('<h2 class="section-heading">📚 Question Paper Generator</h2>')
    _render_html(
        '<p class="section-caption">Choose how you would like to supply your study material and customize the paper settings below.</p>'
    )

    with st.container(border=True):
        _render_html('<span class="step-pill">Step 01</span>')
        st.subheader("Select Source Material")
        input_choice = st.radio(
            "Input Method",
            options=["Manual Input", "Upload Syllabus PDF"],
            horizontal=True,
            key=f"input_mode_{reset_idx}",
            label_visibility="collapsed",
        )

        input_mode = "manual" if input_choice == "Manual Input" else "pdf"
        subject = ""
        topic = ""
        syllabus_text = ""
        manual_instructions = ""

        if input_mode == "manual":
            col_sub, col_top = st.columns(2, gap="medium")
            with col_sub:
                subject = st.text_input(
                    "Subject Name *",
                    placeholder="e.g., Database Management Systems",
                    key=f"subject_input_{reset_idx}",
                )
            with col_top:
                topic = st.text_input(
                    "Topic or Chapter Name *",
                    placeholder="e.g., Normalization and Functional Dependencies",
                    key=f"topic_input_{reset_idx}",
                )

            manual_instructions = st.text_area(
                "Additional Instructions (Optional)",
                placeholder="e.g., Include practical SQL examples or focus on 3NF and BCNF.",
                height=80,
                key=f"manual_instructions_{reset_idx}",
            )
        else:
            subject = st.text_input(
                "Subject Name (Optional for PDF)",
                placeholder="e.g., Computer Networks (auto-detected from syllabus if left blank)",
                key=f"pdf_subject_input_{reset_idx}",
            )

            uploaded_file = st.file_uploader(
                "Upload Syllabus PDF *",
                type=["pdf"],
                help="Upload a text-based PDF up to 10 MB (max 50 pages).",
                key=f"pdf_uploader_{reset_idx}",
            )

            if uploaded_file is not None:
                cache_key = f"{uploaded_file.name}:{uploaded_file.size}:{reset_idx}"
                if st.session_state["pdf_cache_key"] != cache_key:
                    st.session_state["pdf_cache_key"] = cache_key
                    st.session_state["pdf_extraction"] = None
                    st.session_state["pdf_error"] = None
                    try:
                        with st.spinner("Extracting text from syllabus PDF..."):
                            extraction = extract_text_from_pdf(uploaded_file, uploaded_file.name)
                        st.session_state["pdf_extraction"] = extraction
                    except PDFExtractionError as exc:
                        st.session_state["pdf_error"] = str(exc)

                if st.session_state["pdf_error"]:
                    st.error(st.session_state["pdf_error"])
                else:
                    pdf_result = st.session_state.get("pdf_extraction")
                    if isinstance(pdf_result, PDFExtractionResult):
                        st.success(
                            f"Uploaded **{pdf_result.filename}** — extracted {pdf_result.char_count:,} "
                            f"characters from {pdf_result.pages_processed} of {pdf_result.total_pages} page(s)."
                        )
                        if pdf_result.was_truncated:
                            st.info(
                                "Note: Large syllabi are trimmed to stay within safe AI processing limits."
                            )

                        syllabus_text = pdf_result.text
                        with st.expander("Preview Extracted Syllabus Text", expanded=False):
                            st.text_area(
                                "Extracted Syllabus Content",
                                value=pdf_result.text,
                                height=220,
                                disabled=True,
                                label_visibility="collapsed",
                                key=f"pdf_preview_{cache_key}",
                            )
            else:
                st.session_state["pdf_cache_key"] = None
                st.session_state["pdf_extraction"] = None
                st.session_state["pdf_error"] = None

    return {
        "input_mode": input_mode,
        "subject": subject,
        "topic": topic,
        "syllabus_text": syllabus_text,
        "manual_instructions": manual_instructions,
        "pdf_has_error": bool(st.session_state.get("pdf_error")),
    }


def _render_configuration_section(reset_idx: int, input_mode: str) -> dict[str, Any]:
    """Render difficulty, question type, count, and optional settings controls."""
    with st.container(border=True):
        _render_html('<span class="step-pill">Step 02</span>')
        st.subheader("Configure Question Paper")

        cfg_col1, cfg_col2 = st.columns([1.2, 1], gap="large")

        with cfg_col1:
            difficulty = st.radio(
                "Difficulty Level *",
                options=list(VALID_DIFFICULTIES),
                index=1,
                horizontal=True,
                key=f"difficulty_{reset_idx}",
            )

        with cfg_col2:
            num_questions = int(
                st.number_input(
                    "Number of Questions *",
                    min_value=MIN_QUESTIONS,
                    max_value=MAX_QUESTIONS,
                    value=5,
                    step=1,
                    help=f"Choose between {MIN_QUESTIONS} and {MAX_QUESTIONS} questions.",
                    key=f"num_questions_{reset_idx}",
                )
            )

        st.markdown(
            '**Question Types** <span style="color:#DC2626; font-weight:700;">*</span> '
            '<span style="color:#64748B; font-size:0.88rem;">(select one or more)</span>',
            unsafe_allow_html=True,
        )
        type_col1, type_col2, type_col3 = st.columns(3)
        with type_col1:
            use_mcq = st.checkbox(
                "Multiple Choice (MCQ)",
                value=True,
                key=f"type_mcq_{reset_idx}",
            )
        with type_col2:
            use_short = st.checkbox(
                "Short Answer",
                value=True,
                key=f"type_short_{reset_idx}",
            )
        with type_col3:
            use_long = st.checkbox(
                "Long Answer",
                value=False,
                key=f"type_long_{reset_idx}",
            )

        selected_types: list[str] = []
        if use_mcq:
            selected_types.append(QUESTION_TYPE_MCQ)
        if use_short:
            selected_types.append(QUESTION_TYPE_SHORT)
        if use_long:
            selected_types.append(QUESTION_TYPE_LONG)

        marks_per_question: Optional[int] = None
        learning_objectives = ""
        extra_instructions = ""

        with st.expander("Optional Configuration (Marks, Learning Objectives, Extra Instructions)", expanded=False):
            opt_col1, opt_col2 = st.columns([1, 2], gap="medium")
            with opt_col1:
                enable_marks = st.checkbox(
                    "Assign marks per question",
                    value=False,
                    key=f"enable_marks_{reset_idx}",
                )
                if enable_marks:
                    marks_per_question = int(
                        st.number_input(
                            "Marks per Question",
                            min_value=1,
                            max_value=100,
                            value=2,
                            step=1,
                            key=f"marks_value_{reset_idx}",
                        )
                    )

            with opt_col2:
                learning_objectives = st.text_input(
                    "Learning Objectives or Topic Focus (Optional)",
                    placeholder="e.g., Bloom's taxonomy application level, real-world problem solving",
                    key=f"learning_obj_{reset_idx}",
                )

            if input_mode == "pdf":
                extra_instructions = st.text_area(
                    "Additional Instructions (Optional)",
                    placeholder="e.g., Focus mainly on Unit 2 and Unit 3 from the syllabus.",
                    height=80,
                    key=f"pdf_extra_instructions_{reset_idx}",
                )

    return {
        "difficulty": difficulty,
        "question_types": selected_types,
        "num_questions": num_questions,
        "marks_per_question": marks_per_question,
        "learning_objectives": learning_objectives,
        "extra_instructions": extra_instructions,
    }


def _validate_ui_inputs(input_data: dict[str, Any], config_data: dict[str, Any]) -> Optional[str]:
    """Perform immediate UI-level validation and return an error message if invalid."""
    if input_data["input_mode"] == "manual":
        if not input_data["subject"].strip():
            return "Please enter a **Subject Name** before generating the question paper."
        if not input_data["topic"].strip():
            return "Please enter a **Topic or Chapter Name** before generating the question paper."
    else:
        if input_data["pdf_has_error"]:
            return "Please resolve the PDF upload error by uploading a valid, readable syllabus PDF."
        if not input_data["syllabus_text"].strip():
            return "Please upload a syllabus PDF before generating the question paper."

    if not config_data["question_types"]:
        return "Please select at least one **Question Type** (MCQ, Short Answer, or Long Answer)."

    num_q = config_data["num_questions"]
    if num_q < MIN_QUESTIONS or num_q > MAX_QUESTIONS:
        return f"Number of questions must be between {MIN_QUESTIONS} and {MAX_QUESTIONS}."

    return None


def _difficulty_badge_class(difficulty: str) -> str:
    """Return CSS class matching the question difficulty badge."""
    return {
        "Easy": "badge-easy",
        "Medium": "badge-medium",
        "Hard": "badge-hard",
    }.get(difficulty, "badge-medium")


def _render_question_card(question: dict[str, Any]) -> None:
    """Render a single question card with its expandable answer and explanation."""
    q_num = question["question_number"]
    q_type = question["question_type"]
    q_diff = question["difficulty"]
    q_text = html.escape(question["question_text"]).replace("\n", "<br>")
    q_marks = question.get("marks", 0)

    marks_html = (
        f'<span class="badge badge-marks">{q_marks} Mark{"s" if q_marks != 1 else ""}</span>'
        if q_marks and q_marks > 0
        else ""
    )

    card_type_class = {
        QUESTION_TYPE_MCQ: "q-card-mcq",
        QUESTION_TYPE_SHORT: "q-card-short",
        QUESTION_TYPE_LONG: "q-card-long",
    }.get(q_type, "q-card-mcq")

    options_html = ""
    options: list[str] = question.get("options", [])
    if q_type == QUESTION_TYPE_MCQ and options:
        letters = ["A", "B", "C", "D"]
        items_html = []
        for idx, opt in enumerate(options[:4]):
            letter = letters[idx] if idx < len(letters) else str(idx + 1)
            safe_opt = html.escape(opt).replace("\n", "<br>")
            items_html.append(
                f'<li class="mcq-option"><span class="mcq-letter">{letter}</span><span>{safe_opt}</span></li>'
            )
        options_html = f'<ul class="mcq-options">{"".join(items_html)}</ul>'

    _render_html(
        f"""
        <div class="question-card {card_type_class}">
            <div class="q-top-row">
                <span class="q-num">Question {q_num}</span>
                <div class="badge-group">
                    <span class="badge badge-type">{html.escape(q_type)}</span>
                    <span class="badge {_difficulty_badge_class(q_diff)}">{html.escape(q_diff)}</span>
                    {marks_html}
                </div>
            </div>
            <div class="q-text">{q_text}</div>
            {options_html}
        </div>
        """
    )

    correct_answer = question.get("correct_answer", "")
    explanation = question.get("explanation", "")

    if q_type == QUESTION_TYPE_MCQ:
        # Identify option letter when possible for clearer answer display
        option_label = ""
        letters = ["A", "B", "C", "D"]
        for idx, opt in enumerate(options[:4]):
            if opt.strip().lower() == correct_answer.strip().lower():
                option_label = f"Option {letters[idx]}: "
                break

        with st.expander(f"View Answer & Explanation (Question {q_num})", expanded=False):
            st.markdown(f"**Correct Answer:** {option_label}{correct_answer}")
            st.markdown(f"**Explanation:** {explanation}")
    elif q_type == QUESTION_TYPE_SHORT:
        with st.expander(f"View Suggested Answer & Explanation (Question {q_num})", expanded=False):
            st.markdown(f"**Suggested Answer:**\n\n{correct_answer}")
            st.markdown(f"**Explanation:** {explanation}")
    else:
        with st.expander(f"View Model Answer & Key Points (Question {q_num})", expanded=False):
            st.markdown(f"**Model Answer:**\n\n{correct_answer}")
            st.markdown(f"**Explanation / Key Points Expected:**\n\n{explanation}")


def _render_generated_paper(paper: dict[str, Any]) -> None:
    """Render the complete generated question paper organized by question type."""
    st.markdown("---")
    st.success(
        f"Question paper generated successfully! {paper['total_questions']} question(s) "
        f"at **{paper['difficulty']}** difficulty level are ready below."
    )

    safe_title = html.escape(paper.get("paper_title", "AI-Generated Question Paper"))
    safe_subject = html.escape(paper.get("subject", "General Subject"))
    safe_topic = html.escape(paper.get("topic_summary", ""))

    _render_html(
        f"""
        <div class="paper-header-card">
            <div class="paper-kicker">AI-Generated Academic Assessment</div>
            <h2 class="paper-title">{safe_title}</h2>
            <p class="paper-meta">
                <strong>Subject:</strong> {safe_subject} &nbsp;|&nbsp;
                <strong>Topic / Scope:</strong> {safe_topic}
            </p>
        </div>
        """
    )

    types_present = len({q["question_type"] for q in paper["questions"]})
    marks_display = f"{paper['total_marks']}" if paper.get("total_marks", 0) > 0 else "Unweighted"
    _render_html(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Total Questions</div>
                <div class="kpi-value">{paper['total_questions']}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Difficulty Level</div>
                <div class="kpi-value">{html.escape(paper['difficulty'])}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Question Sections</div>
                <div class="kpi-value">{types_present}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Total Marks</div>
                <div class="kpi-value">{marks_display}</div>
            </div>
        </div>
        """
    )

    # Group questions by type in a clean academic paper order
    section_order = [
        (QUESTION_TYPE_MCQ, "Multiple Choice Questions (MCQ)"),
        (QUESTION_TYPE_SHORT, "Short Answer Questions"),
        (QUESTION_TYPE_LONG, "Long Answer Questions"),
    ]

    section_letters = ["A", "B", "C"]
    rendered_section_idx = 0

    for q_type, section_label in section_order:
        matching_questions = [q for q in paper["questions"] if q["question_type"] == q_type]
        if not matching_questions:
            continue

        sec_letter = section_letters[rendered_section_idx]
        rendered_section_idx += 1

        _render_html(
            f"""
            <div class="type-section-banner">
                <span>Section {sec_letter}: {html.escape(section_label)}</span>
                <span class="section-count-pill">{len(matching_questions)} Question{'s' if len(matching_questions) != 1 else ''}</span>
            </div>
            """
        )
        for question in matching_questions:
            _render_question_card(question)

    st.markdown("")
    action_col1, action_col2, _ = st.columns([1.4, 1.1, 2])
    with action_col1:
        if st.button("✨ Generate Another Question Paper", width="stretch", type="primary"):
            st.session_state["generated_paper"] = None
            st.rerun()
    with action_col2:
        if st.button("🔄 Reset Form & Clear All", width="stretch"):
            _reset_application_state()
            st.rerun()


# ---------------------------------------------------------------------------
# Main App Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    """Run the Streamlit AI Question Paper Generator application."""
    _inject_custom_css()
    _init_session_state()

    reset_idx = st.session_state["form_reset_counter"]

    _render_home_section()

    input_data = _render_input_section(reset_idx)
    config_data = _render_configuration_section(reset_idx, input_data["input_mode"])

    # Primary Generate & Reset Controls
    btn_col1, btn_col2, _ = st.columns([1.4, 0.9, 2.2])
    with btn_col1:
        generate_clicked = st.button(
            "🚀 Generate Question Paper",
            type="primary",
            width="stretch",
        )
    with btn_col2:
        reset_clicked = st.button(
            "🔄 Reset Form",
            type="secondary",
            width="stretch",
        )

    if reset_clicked:
        _reset_application_state()
        st.rerun()

    if generate_clicked:
        validation_error = _validate_ui_inputs(input_data, config_data)
        if validation_error:
            st.error(validation_error)
        else:
            combined_instructions = (
                input_data["manual_instructions"]
                if input_data["input_mode"] == "manual"
                else config_data["extra_instructions"]
            )
            try:
                with st.spinner("Generating your syllabus-based question paper with Google Gemini AI..."):
                    paper = generate_question_paper(
                        input_mode=input_data["input_mode"],
                        difficulty=config_data["difficulty"],
                        question_types=config_data["question_types"],
                        num_questions=config_data["num_questions"],
                        subject=input_data["subject"],
                        topic=input_data["topic"],
                        syllabus_text=input_data["syllabus_text"],
                        marks_per_question=config_data["marks_per_question"],
                        additional_instructions=combined_instructions,
                        learning_objectives=config_data["learning_objectives"],
                    )
                st.session_state["generated_paper"] = paper
            except QuestionGenerationError as exc:
                st.error(str(exc))

    if st.session_state.get("generated_paper"):
        _render_generated_paper(st.session_state["generated_paper"])

    _render_html(
        """
        <div class="app-footer">
            <strong>AI Question Paper Generator</strong> &bull; Built with Python, Streamlit, PyPDF &amp; Google Gemini AI
        </div>
        """
    )


if __name__ == "__main__":
    main()
