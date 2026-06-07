"""
Resume Screener AI
Features: Upload resume, extract skills, match with job description, show match percentage
"""

import os
import io
import json
import streamlit as st
from groq import Groq

# PDF reading
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

# Word document reading
try:
    from docx import Document
except ImportError:
    Document = None

# ── Page Config ────────────────────────────────────────────────
st.set_page_config(
    page_title="Resume Screener AI",
    page_icon="📄",
    layout="wide"
)

# ── Custom CSS ─────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=DM+Sans:wght@300;400;500&display=swap');

* { font-family: 'DM Sans', sans-serif; }
h1, h2, h3 { font-family: 'Syne', sans-serif !important; }

.stApp { background: #0a0a0f; color: #e8e8f0; }

.header {
    background: linear-gradient(135deg, #6c63ff15, #00d4aa15);
    border: 1px solid #2a2a3d;
    border-radius: 20px;
    padding: 2rem;
    margin-bottom: 2rem;
}

.skill-matched {
    display: inline-block;
    background: #00d4aa20;
    border: 1px solid #00d4aa50;
    color: #00d4aa;
    padding: 4px 12px;
    border-radius: 20px;
    margin: 4px;
    font-size: 0.85rem;
}

.skill-missing {
    display: inline-block;
    background: #ff658420;
    border: 1px solid #ff658450;
    color: #ff6584;
    padding: 4px 12px;
    border-radius: 20px;
    margin: 4px;
    font-size: 0.85rem;
}

.score-box {
    background: #13131a;
    border: 1px solid #2a2a3d;
    border-radius: 16px;
    padding: 1.5rem;
    text-align: center;
}

.score-number {
    font-family: 'Syne', sans-serif;
    font-size: 3.5rem;
    font-weight: 800;
    color: #6c63ff;
}

.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: #13131a !important;
    border: 1px solid #2a2a3d !important;
    color: #e8e8f0 !important;
    border-radius: 10px !important;
}

.stButton > button {
    background: linear-gradient(135deg, #6c63ff, #8b5cf6) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.6rem 2rem !important;
    font-weight: 600 !important;
    width: 100% !important;
}

[data-testid="stSidebar"] {
    background: #13131a !important;
    border-right: 1px solid #2a2a3d !important;
}
</style>
""", unsafe_allow_html=True)


# ── Helper Functions ───────────────────────────────────────────

def extract_text_from_pdf(file):
    """Extract text from PDF file"""
    if PyPDF2 is None:
        return "PyPDF2 not installed"
    try:
        reader = PyPDF2.PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text
    except Exception as e:
        return f"Error reading PDF: {e}"


def extract_text_from_docx(file):
    """Extract text from Word document"""
    if Document is None:
        return "python-docx not installed"
    try:
        doc = Document(file)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text
    except Exception as e:
        return f"Error reading DOCX: {e}"


def extract_skills_with_ai(text, source, client):
    """Use Groq AI to extract skills from text"""
    prompt = f"""Extract all technical and professional skills from this {source}.
Return ONLY a JSON array of skill strings. No explanation, no markdown.
Example: ["Python", "Machine Learning", "SQL", "Communication"]

{source.upper()}:
{text[:3000]}

Return only the JSON array:"""

    try:
        response = client.chat.completions.create(
            model="llama3-8b-8192",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.1
        )
        result = response.choices[0].message.content.strip()
        # Clean up response
        result = result.replace("```json", "").replace("```", "").strip()
        skills = json.loads(result)
        return [s.lower().strip() for s in skills if s]
    except Exception as e:
        return []


def compute_match(resume_skills, job_skills):
    """Calculate match percentage between resume and job skills"""
    if not job_skills:
        return 0, [], []

    matched = []
    missing = []

    for skill in job_skills:
        skill_lower = skill.lower()
        found = any(skill_lower in rs or rs in skill_lower
                   for rs in resume_skills)
        if found:
            matched.append(skill)
        else:
            missing.append(skill)

    percentage = (len(matched) / len(job_skills)) * 100 if job_skills else 0
    return round(percentage, 1), matched, missing


# ── Sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding: 1rem 0;'>
        <div style='font-size: 2rem;'>📄</div>
        <div style='font-family: Syne, sans-serif; font-size: 1.3rem; font-weight: 800; color: #6c63ff;'>
            Resume Screener
        </div>
        <div style='color: #6b6b8a; font-size: 0.8rem;'>AI-Powered Skill Matcher</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 🔑 Groq API Key")
    api_key_input = st.text_input(
        "Enter Groq API Key",
        type="password",
        placeholder="gsk_...",
        label_visibility="collapsed"
    )
    st.markdown("---")
    st.markdown("#### 📋 How to use:")
    st.markdown("1. Enter Groq API Key")
    st.markdown("2. Upload your resume")
    st.markdown("3. Paste job description")
    st.markdown("4. Click **Analyze**")


# ── Main Content ───────────────────────────────────────────────
st.markdown("""
<div class='header'>
    <h1 style='margin:0; font-size: 2.2rem;'>📄 Resume Screener AI</h1>
    <p style='color: #6b6b8a; margin: 0.5rem 0 0;'>Upload your resume and match it with any job description instantly</p>
</div>
""", unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    st.markdown("#### 📤 Upload Resume")
    uploaded_file = st.file_uploader(
        "Upload PDF or DOCX",
        type=["pdf", "docx"],
        label_visibility="collapsed"
    )
    if uploaded_file:
        st.success(f"✅ {uploaded_file.name} uploaded!")

with col2:
    st.markdown("#### 💼 Job Description")
    job_description = st.text_area(
        "Paste job description here",
        height=200,
        placeholder="Paste the job description here...",
        label_visibility="collapsed"
    )

# ── Analyze Button ─────────────────────────────────────────────
analyze_btn = st.button("🔍 Analyze Resume", use_container_width=True)

if analyze_btn:
    # Get API key
    api_key = api_key_input or os.environ.get("GROQ_API_KEY", "")

    if not api_key:
        st.error("❌ Please enter your Groq API key in the sidebar!")
    elif not uploaded_file:
        st.error("❌ Please upload a resume!")
    elif not job_description.strip():
        st.error("❌ Please paste a job description!")
    else:
        client = Groq(api_key=api_key)

        # Extract text from resume
        with st.spinner("📖 Reading resume..."):
            if uploaded_file.name.endswith(".pdf"):
                resume_text = extract_text_from_pdf(uploaded_file)
            else:
                resume_text = extract_text_from_docx(uploaded_file)

        if not resume_text or len(resume_text) < 50:
            st.error("❌ Could not extract text from resume. Try a different file.")
        else:
            # Extract skills
            with st.spinner("🧠 Extracting skills from resume..."):
                resume_skills = extract_skills_with_ai(resume_text, "resume", client)

            with st.spinner("🧠 Extracting skills from job description..."):
                job_skills = extract_skills_with_ai(job_description, "job description", client)

            if not resume_skills and not job_skills:
                st.error("❌ Could not extract skills. Check your API key.")
            else:
                # Compute match
                match_pct, matched, missing = compute_match(resume_skills, job_skills)

                st.markdown("---")
                st.markdown("### 📊 Results")

                # Score display
                r1, r2, r3 = st.columns(3)
                with r1:
                    st.markdown(f"""
                    <div class='score-box'>
                        <div class='score-number'>{match_pct}%</div>
                        <div style='color: #6b6b8a;'>Match Score</div>
                    </div>
                    """, unsafe_allow_html=True)
                with r2:
                    st.markdown(f"""
                    <div class='score-box'>
                        <div class='score-number' style='color:#00d4aa'>{len(matched)}</div>
                        <div style='color: #6b6b8a;'>Matched Skills</div>
                    </div>
                    """, unsafe_allow_html=True)
                with r3:
                    st.markdown(f"""
                    <div class='score-box'>
                        <div class='score-number' style='color:#ff6584'>{len(missing)}</div>
                        <div style='color: #6b6b8a;'>Missing Skills</div>
                    </div>
                    """, unsafe_allow_html=True)

                # Progress bar
                st.markdown("#### Match Progress")
                st.progress(int(match_pct) / 100)

                # Skills display
                c1, c2 = st.columns(2)

                with c1:
                    st.markdown("#### ✅ Matched Skills")
                    if matched:
                        skills_html = "".join([f'<span class="skill-matched">{s}</span>' for s in matched])
                        st.markdown(skills_html, unsafe_allow_html=True)
                    else:
                        st.info("No matched skills found")

                with c2:
                    st.markdown("#### ❌ Missing Skills")
                    if missing:
                        skills_html = "".join([f'<span class="skill-missing">{s}</span>' for s in missing])
                        st.markdown(skills_html, unsafe_allow_html=True)
                    else:
                        st.success("🎉 All skills matched!")

                # Raw data
                with st.expander("🗂️ View extracted skills"):
                    st.json({
                        "resume_skills": resume_skills,
                        "job_skills": job_skills
                    })
