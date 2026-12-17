import os, re, io, sqlite3, hashlib
from datetime import datetime
import pandas as pd
import streamlit as st
import fitz
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT=os.path.dirname(os.path.abspath(__file__))
DATA=os.path.join(ROOT,"data")
UPLOADS=os.path.join(DATA,"resumes")
DB=os.path.join(DATA,"resume_screening.db")
os.makedirs(UPLOADS,exist_ok=True)
st.set_page_config(page_title="ResumeAI",page_icon="🧠",layout="wide")

SKILLS=["python","java","c++","javascript","html","css","react","flask","django","streamlit","sql","mysql","mongodb","git","github","rest api","machine learning","deep learning","nlp","pandas","numpy","scikit-learn","tensorflow","pytorch","data science","data analysis","power bi","tableau","excel","statistics","aws","azure","cloud computing","linux","docker","communication","problem solving","teamwork","agile","oop"]
DEFAULT=[
("Associate Software Engineer","Example Tech","Entry-level","Python Java SQL Git software development problem solving OOP"),
("Python Developer Intern","Example Software","Internship","Python Flask Django REST API SQL Git debugging"),
("Data Analyst","Example Analytics","Entry-level","Python SQL Excel statistics data analysis Power BI Tableau pandas"),
("Machine Learning Intern","Example AI","Internship","Python machine learning NLP pandas numpy scikit-learn statistics"),
("Frontend Developer","Example Web","Entry-level","HTML CSS JavaScript React responsive web development UI Git"),
("Cloud Support Associate","Example Cloud","Entry-level","Linux AWS Azure cloud computing networking troubleshooting")
]

def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY,name TEXT,email TEXT,filename TEXT,path TEXT,text TEXT,skills TEXT,created TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY,title TEXT,company TEXT,kind TEXT,description TEXT,created TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS matches(id INTEGER PRIMARY KEY,candidate_id INTEGER,job_id INTEGER,score INTEGER,matched TEXT,missing TEXT,status TEXT DEFAULT 'Pending',UNIQUE(candidate_id,job_id))""")
        if c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]==0:
            now=datetime.now().isoformat(timespec="seconds")
            c.executemany("INSERT INTO jobs(title,company,kind,description,created) VALUES(?,?,?,?,?)",[(a,b,k,d,now) for a,b,k,d in DEFAULT])

def parse_file(f):
    raw=f.getvalue(); name=f.name.lower()
    if name.endswith(".pdf"):
        doc=fitz.open(stream=raw,filetype="pdf"); return "\n".join(x.get_text() for x in doc)
    if name.endswith(".docx"):
        doc=Document(io.BytesIO(raw)); return "\n".join(x.text for x in doc.paragraphs)
    if name.endswith(".txt"): return raw.decode("utf-8",errors="ignore")
    raise ValueError("Upload PDF, DOCX, or TXT files only.")

def skills(text):
    t=re.sub(r"\s+"," ",text.lower())
    return sorted(s for s in SKILLS if re.search(r"(?<![a-z0-9])"+re.escape(s)+r"(?![a-z0-9])",t))

def compare(resume,description):
    rs=set(skills(resume)); js=set(skills(description))
    matched=sorted(rs&js); missing=sorted(js-rs)
    coverage=100*len(matched)/len(js) if js else 0
    try:
        x=TfidfVectorizer(stop_words="english").fit_transform([resume,description])
        sim=float(cosine_similarity(x[0:1],x[1:2])[0][0])*100
    except Exception: sim=0
    return round(.75*coverage+.25*sim),matched,missing

def candidate(cid):
    with conn() as c: return c.execute("SELECT * FROM candidates WHERE id=?",(cid,)).fetchone()

def job(jid):
    with conn() as c: return c.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone()

def evaluate(cid,jid):
    ca=candidate(cid); jo=job(jid)
    if not ca or not jo:return
    score,m,n=compare(ca["text"],jo["description"])
    with conn() as c:
        c.execute("""INSERT INTO matches(candidate_id,job_id,score,matched,missing,status) VALUES(?,?,?,?,?,'Pending')
        ON CONFLICT(candidate_id,job_id) DO UPDATE SET score=excluded.score,matched=excluded.matched,missing=excluded.missing""",
        (cid,jid,score,", ".join(m),", ".join(n)))

def recalc():
    with conn() as c:
        pairs=[(x["id"],y["id"]) for x in c.execute("SELECT id FROM candidates") for y in c.execute("SELECT id FROM jobs")]
    for cid,jid in pairs:evaluate(cid,jid)

init()
with st.sidebar:
    st.title("🧠 ResumeAI")
    page=st.radio("Menu",["Dashboard","Upload Resume","Candidates","Job Management","Match & Shortlist","About"])
    st.caption("Streamlit • SQLite • NLP • ML")

if page=="Dashboard":
    st.title("AI-Powered Resume Screening")
    st.write("Resume parsing, skill extraction, candidate ranking and job recommendations.")
    with conn() as c:
        nc=c.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
        nj=c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        nm=c.execute("SELECT COUNT(*) FROM matches").fetchone()[0]
        av=c.execute("SELECT AVG(score) FROM matches").fetchone()[0]
        rows=c.execute("""SELECT ca.name,j.title,m.score,m.status FROM matches m JOIN candidates ca ON ca.id=m.candidate_id JOIN jobs j ON j.id=m.job_id ORDER BY m.score DESC LIMIT 10""").fetchall()
    a,b,d,e=st.columns(4); a.metric("Candidates",nc); b.metric("Jobs",nj); d.metric("Evaluations",nm); e.metric("Average match",f"{av:.1f}%" if av is not None else "—")
    st.subheader("Top matching results")
    if rows: st.dataframe(pd.DataFrame([dict(x) for x in rows]),use_container_width=True,hide_index=True)
    else: st.info("Upload a resume to begin.")

elif page=="Upload Resume":
    st.title("Upload and Analyze Resume")
    f=st.file_uploader("Choose a resume",type=["pdf","docx","txt"])
    consent=st.checkbox("I have permission to process and store this resume.")
    if st.button("Analyze resume",type="primary",disabled=not(f and consent)):
        try:
            text=parse_file(f)
            if not text.strip(): raise ValueError("No readable text. Scanned image-only PDFs are not supported.")
            sk=skills(text); digest=hashlib.sha256(f.getvalue()).hexdigest()[:12]
            safe=re.sub(r"[^A-Za-z0-9._-]","_",f.name); path=os.path.join(UPLOADS,digest+"_"+safe)
            with open(path,"wb") as out:out.write(f.getvalue())
            lines=[x.strip() for x in text.splitlines() if x.strip()]
            name=lines[0][:100] if lines else "Candidate"
            em=re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",text,re.I)
            with conn() as c:
                cur=c.execute("INSERT INTO candidates(name,email,filename,path,text,skills,created) VALUES(?,?,?,?,?,?,?)",
                (name,em.group(0) if em else "",f.name,path,text,", ".join(sk),datetime.now().isoformat(timespec="seconds")))
                cid=cur.lastrowid
                jids=[x["id"] for x in c.execute("SELECT id FROM jobs")]
            for jid in jids:evaluate(cid,jid)
            st.success("Resume uploaded and analyzed.")
            st.write("**Detected name:**",name," | **Email:**",em.group(0) if em else "Not found")
            st.write("**Skills:**",", ".join(sk) if sk else "No known skills detected")
            st.info("Open Candidates or Match & Shortlist to see job recommendations.")
        except Exception as ex: st.error(str(ex))

elif page=="Candidates":
    st.title("Candidate Profiles")
    with conn() as c: rows=c.execute("SELECT id,name,email,filename,skills,created FROM candidates ORDER BY id DESC").fetchall()
    if not rows: st.info("No resumes uploaded yet.")
    else:
        st.dataframe(pd.DataFrame([dict(x) for x in rows]),use_container_width=True,hide_index=True)
        opts={f'{x["name"]} — {x["filename"]} (#{x["id"]})':x["id"] for x in rows}
        label=st.selectbox("Select candidate",list(opts)); cid=opts[label]; ca=candidate(cid)
        st.subheader(ca["name"]); st.write("Email:",ca["email"] or "Not detected"); st.write("Skills:",ca["skills"] or "None detected")
        with st.expander("Extracted resume text"): st.text(ca["text"][:20000])
        with conn() as c: m=c.execute("SELECT j.title,j.company,m.score,m.matched,m.missing FROM matches m JOIN jobs j ON j.id=m.job_id WHERE m.candidate_id=? ORDER BY m.score DESC",(cid,)).fetchall()
        st.subheader("Recommended jobs")
        if m: st.dataframe(pd.DataFrame([dict(x) for x in m]),use_container_width=True,hide_index=True)
        if st.button("Delete candidate and stored resume"):
            path=ca["path"]
            with conn() as c:
                c.execute("DELETE FROM matches WHERE candidate_id=?",(cid,)); c.execute("DELETE FROM candidates WHERE id=?",(cid,))
            if path and os.path.exists(path):os.remove(path)
            st.success("Candidate deleted."); st.rerun()

elif page=="Job Management":
    st.title("Job Management")
    with st.form("jobform"):
        title=st.text_input("Job title"); company=st.text_input("Company")
        kind=st.selectbox("Job type",["Entry-level","Internship","Full-time","Part-time","Remote"])
        desc=st.text_area("Job description and required skills",height=130)
        submit=st.form_submit_button("Add job")
    if submit:
        if not(title.strip() and company.strip() and desc.strip()):st.error("Complete all fields.")
        else:
            with conn() as c:c.execute("INSERT INTO jobs(title,company,kind,description,created) VALUES(?,?,?,?,?)",(title,company,kind,desc,datetime.now().isoformat(timespec="seconds")))
            recalc(); st.success("Job added; existing candidates re-matched."); st.rerun()
    with conn() as c: jobs=c.execute("SELECT * FROM jobs ORDER BY id").fetchall()
    for j in jobs:
        with st.expander(f'{j["title"]} — {j["company"]}'):
            st.caption(j["kind"]); st.write(j["description"])
            if st.button("Delete job",key=f'del_{j["id"]}'):
                with conn() as c:c.execute("DELETE FROM matches WHERE job_id=?",(j["id"],)); c.execute("DELETE FROM jobs WHERE id=?",(j["id"],))
                st.rerun()

elif page=="Match & Shortlist":
    st.title("Matching and Shortlisting")
    with conn() as c:
        cs=c.execute("SELECT id,name,filename FROM candidates").fetchall()
        js=c.execute("SELECT id,title,company FROM jobs").fetchall()
    if not cs or not js:st.info("Add at least one resume and one job.")
    else:
        cm={f'{x["name"]} — {x["filename"]}':x["id"] for x in cs}
        jm={f'{x["title"]} — {x["company"]}':x["id"] for x in js}
        x,y=st.columns(2)
        with x:cl=st.selectbox("Candidate",list(cm))
        with y:jl=st.selectbox("Job",list(jm))
        if st.button("Run matching",type="primary"):evaluate(cm[cl],jm[jl]);st.success("Matching completed.")
        threshold=st.slider("Shortlist review threshold",0,100,60)
        with conn() as c:
            rows=c.execute("""SELECT ca.name,ca.filename,j.title,j.company,m.score,m.matched,m.missing,m.status
            FROM matches m JOIN candidates ca ON ca.id=m.candidate_id JOIN jobs j ON j.id=m.job_id ORDER BY m.score DESC""").fetchall()
        if rows:
            df=pd.DataFrame([dict(x) for x in rows]); df["Review suggestion"]=df.score.apply(lambda s:"Review for shortlist" if s>=threshold else "Further review")
            st.dataframe(df,use_container_width=True,hide_index=True)
            st.download_button("Download CSV report",df.to_csv(index=False).encode("utf-8"),"resume_screening_report.csv","text/csv")
        if st.button("Recalculate all matches"):recalc();st.success("All matches recalculated.");st.rerun()
        st.caption("Threshold is a review aid only. Do not automatically reject applicants based on this score.")

else:
    st.title("About this project")
    st.markdown("""
**Project:** AI-Powered Resume Screening and Job Recommendation System

**Modules:** Resume upload and parsing, skill extraction, job management, TF-IDF text similarity, candidate-job matching, recommendation dashboard, shortlist review and CSV export.

**Technology:** Python, Streamlit, SQLite, PyMuPDF, python-docx, scikit-learn and pandas.

**Run locally**
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

**Deployment:** Put `streamlit_app.py`, `requirements.txt`, and the `data` folder at the root of your GitHub repository. Select branch `main` and main file path `streamlit_app.py`.

**Limitations:** Scanned PDFs are not OCR processed. Scores are educational heuristics, not validated predictions of job performance. A human must review candidates. Obtain consent, secure personal data, and do not use protected or sensitive traits in ranking. Public demos should not collect real candidate data without authentication and appropriate safeguards.
""")
