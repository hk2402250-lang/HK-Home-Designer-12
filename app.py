import io
import os
import re

import streamlit as st
from docx import Document
from groq import APIConnectionError, APIStatusError, AuthenticationError, Groq, RateLimitError
from pypdf import PdfReader

st.set_page_config(page_title="AI Resume Assistant", page_icon="📄", layout="wide")

# Input limits keep each request small enough for Groq's free tier
MAX_RESUME, MAX_JD = 10000, 4000

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&display=swap');
h1, h2, h3, .hero-title { font-family: 'Bricolage Grotesque', sans-serif !important; }
.hero { background: linear-gradient(120deg, #1b1650, #3b2bb5 65%, #6a3df0); border-radius: 24px;
        padding: 2.4rem; margin-bottom: 1.5rem; color: #fff; }
.hero-title { font-size: clamp(2rem, 5vw, 3.4rem); font-weight: 800; line-height: 1.15; }
.hero-title span { background: #e8ff59; color: #1b1650; padding: 0 .35rem; border-radius: 6px; }
.hero p { margin: .9rem 0 0; font-size: 1.1rem; opacity: .9; }
button[kind="primary"], [data-testid="stBaseButton-primary"] {
        background: #e8ff59 !important; color: #1b1650 !important; border: 0 !important;
        border-radius: 12px !important; font-weight: 700 !important; min-height: 3rem; }
[data-testid="stFileUploaderDropzone"] { border: 2px dashed #6a3df0; border-radius: 16px; }
.score { display: flex; align-items: center; gap: 1.2rem; background: #1b1650; color: #fff;
         padding: 1.2rem; border-radius: 20px; margin-bottom: 1rem; }
.ring { width: 110px; height: 110px; border-radius: 50%; display: grid; place-items: center; flex: none; }
.ring div { width: 84px; height: 84px; border-radius: 50%; background: #1b1650; display: grid;
            place-items: center; font-size: 1.9rem; font-weight: 800; }
</style>
""", unsafe_allow_html=True)

TASKS = {
    "Review": "Review this resume. The first line must be exactly 'SCORE: <0-100>' (ATS readiness). "
              "Then give: Strengths, Problems, and the top 5 fixes with before and after examples.",
    "Job match": "Compare the resume with the job description. The first line must be exactly "
                 "'SCORE: <0-100>' (match level). Then give: matching skills, missing keywords, "
                 "and specific edits to improve the match.",
    "Rewrite": "Rewrite the resume in a clean, ATS-friendly format with strong action verbs. "
               "Tailor it to the job description if one is given.",
    "Cover letter": "Write a concise cover letter (under 300 words) for this candidate and job.",
    "Interview prep": "List 8 likely interview questions, each with a short answer outline "
                      "based on the candidate's real experience.",
}

SYSTEM = ("You are an expert recruiter and resume coach. Use Markdown. Never invent jobs, skills, "
          "degrees or numbers. Where a detail is missing, write a [placeholder].")


def get_secret_key():
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY", "")


@st.cache_data(show_spinner=False)
def read_file(name, data):
    name = name.lower()
    if name.endswith(".pdf"):
        return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        lines = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                lines.append(" | ".join(dict.fromkeys(cell.text for cell in row.cells)))
        return "\n".join(lines)
    return data.decode("utf-8", errors="ignore")


def ask_groq(api_key, model, task, resume, jd):
    prompt = f"{TASKS[task]}\n\n<resume>\n{resume}\n</resume>"
    if jd:
        prompt += f"\n\n<job_description>\n{jd}\n</job_description>"
    response = Groq(api_key=api_key).chat.completions.create(
        model=model,
        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
        temperature=0.4,
        max_completion_tokens=3000,
        reasoning_effort="low",
    )
    choice = response.choices[0]
    text = choice.message.content or ""
    if choice.finish_reason == "length":
        text += "\n\n*The answer reached the length limit and was cut off.*"
    return text


def show_result(task, text):
    match = re.search(r"SCORE:\W*(\d{1,3})", text)
    if task in ("Review", "Job match") and match:
        score = min(int(match.group(1)), 100)
        color = "#e8ff59" if score >= 75 else "#ffb547" if score >= 50 else "#ff6b81"
        label = "Strong" if score >= 75 else "Getting there" if score >= 50 else "Needs work"
        st.markdown(
            f'<div class="score"><div class="ring" style="background:conic-gradient({color} {score}%,#453c8f 0)">'
            f'<div>{score}</div></div><div><h3 style="color:#fff">{label}</h3>'
            f'AI estimate out of 100</div></div>',
            unsafe_allow_html=True,
        )
        text = re.sub(r"^.*SCORE:.*$", "", text, count=1, flags=re.MULTILINE)
    st.markdown(text)


with st.sidebar:
    st.header("Settings")
    api_key = get_secret_key()
    if api_key:
        st.success("Groq API key loaded")
    else:
        api_key = st.text_input("Groq API key", type="password", help="Get one at console.groq.com/keys")
    model = st.selectbox("Model", ["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
                         help="120b gives better quality. 20b is faster.")
    st.caption("Your resume text is sent to Groq for analysis.")

st.markdown(
    '<div class="hero"><div class="hero-title">AI Resume Assistant<br><span>Get shortlisted.</span></div>'
    '<p>Score your resume, match it to a job, rewrite it and prepare for the interview.</p></div>',
    unsafe_allow_html=True,
)

left, right = st.columns([2, 3], gap="large")

with left:
    st.subheader("Your resume")
    upload = st.file_uploader("Upload PDF, DOCX or TXT", type=["pdf", "docx", "txt"])
    resume = ""
    if upload:
        try:
            resume = read_file(upload.name, upload.getvalue()).strip()
            if not resume:
                st.warning("No text found. This may be a scanned file, so paste the text below.")
        except Exception:
            st.error("This file could not be read. Paste the text below.")
    if not resume:
        resume = st.text_area("Or paste your resume", height=200).strip()
    jd = st.text_area("Job description (needed for job match and cover letter)", height=160).strip()
    if len(resume) > MAX_RESUME or len(jd) > MAX_JD:
        st.info("Long text will be shortened to fit the request limit.")
    resume, jd = resume[:MAX_RESUME], jd[:MAX_JD]

with right:
    st.subheader("What do you need?")
    task = st.segmented_control("Task", list(TASKS), default="Review",
                                label_visibility="collapsed") or "Review"
    results = st.session_state.setdefault("results", {})
    signature = (resume, jd, model)

    if st.button(f"Run {task.lower()}", type="primary", use_container_width=True):
        if not api_key:
            st.error("Add your Groq API key in the sidebar.")
        elif not resume:
            st.error("Upload or paste your resume first.")
        elif task in ("Job match", "Cover letter") and not jd:
            st.error("Paste the job description first.")
        else:
            try:
                with st.spinner("Reading your resume..."):
                    results[task] = (signature, ask_groq(api_key, model, task, resume, jd))
            except AuthenticationError:
                st.error("Groq rejected the API key. Check it and try again.")
            except RateLimitError:
                st.error("Groq rate limit reached. Wait a minute and try again.")
            except APIConnectionError:
                st.error("Could not connect to Groq. Check your internet connection.")
            except APIStatusError as e:
                st.error(f"Groq returned error {e.status_code}: {e.message}")

    saved = results.get(task)
    if saved and saved[0] == signature:
        show_result(task, saved[1])
        st.download_button("Download result", saved[1], f"{task.lower().replace(' ', '_')}.md")
    else:
        st.info("Add your resume, choose a task and run it. The result appears here.")
