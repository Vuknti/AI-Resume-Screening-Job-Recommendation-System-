import os, re, io, sqlite3, hashlib, secrets, hmac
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
DB=os.path.join(DATA,"career_platform.db")
os.makedirs(UPLOADS,exist_ok=True)

st.set_page_config(page_title="TalentBridge AI | Career Intelligence", page_icon="✦", layout="wide", initial_sidebar_state="expanded")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--ink:#172033;--muted:#68758b;--line:#e8edf5;--purple:#7257ee;--cyan:#28b8c8}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.stApp{background:radial-gradient(ellipse at 8% 0%,rgba(114,87,238,.10),transparent 34%),radial-gradient(ellipse at 95% 10%,rgba(40,184,200,.10),transparent 30%),#f6f8fc;color:var(--ink)}
.block-container{padding-top:1.7rem;padding-bottom:3rem;max-width:1450px}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#171d36 0%,#25234a 55%,#172d48 100%)}
[data-testid="stSidebar"] *{color:#eef1ff!important}
[data-testid="stSidebar"] .stRadio label{padding:7px 10px;border-radius:10px}
.hero{padding:34px 36px;border-radius:24px;color:white;background:linear-gradient(115deg,#24234c 0%,#5845bb 55%,#168d9f 115%);box-shadow:0 18px 50px rgba(45,45,110,.18);margin-bottom:22px}
.hero h1{font-family:Manrope,sans-serif;font-size:36px;font-weight:800;letter-spacing:-1.3px;margin:0 0 8px}
.hero p{color:#e5e9ff;font-size:15px;margin:0;max-width:780px}
.eyebrow{font-size:11px;text-transform:uppercase;letter-spacing:2px;font-weight:800;color:#aeeaf0;margin-bottom:12px}
.metric{background:white;border:1px solid var(--line);border-radius:18px;padding:19px 20px;box-shadow:0 7px 24px rgba(29,48,80,.045);min-height:112px}
.metric .k{color:#78849a;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.7px}
.metric .v{font-family:Manrope,sans-serif;font-size:29px;font-weight:800;color:#202846;margin-top:6px}
.metric .s{font-size:12px;color:#8290a5;margin-top:2px}
.panel{background:white;border:1px solid var(--line);border-radius:18px;padding:22px 24px;box-shadow:0 7px 24px rgba(29,48,80,.04);margin-bottom:15px}
.job{background:white;border:1px solid var(--line);border-radius:17px;padding:20px;margin-bottom:13px;transition:.2s}
.job:hover{border-color:#b9b0fa;box-shadow:0 10px 28px rgba(70,65,150,.09);transform:translateY(-1px)}
.pill{display:inline-block;background:#f0efff;color:#6651d8;padding:5px 10px;border-radius:30px;font-size:11px;font-weight:700;margin:3px 4px 3px 0}
.muted{color:#77849a;font-size:13px}
.small-title{font-size:12px;color:#7b879b;font-weight:800;text-transform:uppercase;letter-spacing:1px}
.auth-wrap{max-width:900px;margin:30px auto}
.auth-card{background:white;border:1px solid #e8edf5;border-radius:24px;padding:30px;box-shadow:0 20px 60px rgba(30,40,80,.08)}
div.stButton>button{border-radius:11px;font-weight:700;border:0;padding:.55rem 1rem}
.stButton>button[kind="primary"]{background:linear-gradient(100deg,#7056ed,#258fae);color:white}
.stTextInput input,.stTextArea textarea,.stSelectbox div[data-baseweb="select"]{border-radius:10px}
hr{border-color:#e9edf5}
footer{visibility:hidden}
</style>
"""
st.markdown(CSS,unsafe_allow_html=True)

SKILLS=["python","java","c++","c#","javascript","typescript","html","css","react","angular","vue","node.js","flask","django","fastapi","streamlit","sql","mysql","postgresql","mongodb","firebase","git","github","rest api","machine learning","deep learning","nlp","pandas","numpy","scikit-learn","tensorflow","pytorch","data science","data analysis","power bi","tableau","excel","statistics","aws","azure","gcp","cloud computing","linux","docker","kubernetes","communication","problem solving","teamwork","agile","oop","figma","ui/ux","cybersecurity","networking","testing","selenium","spring boot","android","kotlin","swift","salesforce"," prompt engineering".strip()]
SEED_JOBS=[
("Python Developer Intern","CodeOrbit Labs","Internship","Hybrid","Chennai, India","0-1 years","₹10,000–₹18,000 / month","python, django, flask, sql, git, rest api","Build Python applications, develop REST APIs, write clean code, debug issues and collaborate with product engineers."),
("Junior Python Developer","NexaSoft Technologies","Full-time","On-site","Bengaluru, India","0-2 years","₹3.5–5.5 LPA","python, django, fastapi, sql, git, rest api","Develop backend services, integrate APIs, work with databases and participate in code reviews."),
("AI / ML Engineer Intern","AIVerse Innovations","Internship","Remote","Remote, India","0-1 years","₹12,000–₹22,000 / month","python, machine learning, pandas, numpy, scikit-learn, nlp","Prepare datasets, train baseline models, evaluate experiments and document machine learning workflows."),
("Data Analyst","InsightGrid Analytics","Full-time","Hybrid","Hyderabad, India","0-2 years","₹3–5 LPA","sql, python, excel, power bi, statistics, data analysis","Create dashboards, clean datasets, write SQL queries and communicate business insights."),
("Frontend Developer Intern","PixelSpring Studio","Internship","Remote","Remote, India","0-1 years","₹8,000–₹15,000 / month","html, css, javascript, react, git, ui/ux","Build responsive interfaces, connect frontend components to APIs and improve user experience."),
("Java Software Engineer","Vertex Systems","Full-time","On-site","Chennai, India","0-2 years","₹4–6 LPA","java, spring boot, sql, rest api, oop, git","Build Java services, write unit tests, work with relational databases and maintain application quality."),
("Cloud Support Associate","SkyStack Services","Full-time","Hybrid","Pune, India","0-1 years","₹3–4.5 LPA","aws, azure, linux, networking, troubleshooting","Support cloud infrastructure, monitor services, troubleshoot incidents and document resolutions."),
("Cybersecurity Analyst Trainee","SecureLayer","Full-time","On-site","Noida, India","0-1 years","₹3–4.2 LPA","cybersecurity, networking, linux, python","Assist with vulnerability assessments, security monitoring, incident documentation and awareness activities."),
("Full Stack Developer Intern","BuildMint","Internship","Remote","Remote, India","0-1 years","₹10,000–₹20,000 / month","html, css, javascript, react, node.js, mongodb, rest api","Create end-to-end web features, connect APIs and databases, and test responsive applications."),
("QA Automation Engineer","TestPilot Technologies","Full-time","Hybrid","Bengaluru, India","0-2 years","₹3.5–5 LPA","python, java, selenium, testing, git","Create automated test cases, report defects and work with developers to improve release quality."),
("SQL Developer Trainee","DataBridge","Full-time","On-site","Coimbatore, India","0-1 years","₹2.8–4 LPA","sql, mysql, postgresql, python, database","Write queries, optimize database operations, validate data and support reporting requirements."),
("React Developer","Northstar Digital","Full-time","Remote","Remote, India","1-3 years","₹5–8 LPA","javascript, typescript, react, html, css, rest api","Develop reusable React components, integrate APIs and optimize application performance."),
("Business Analyst Intern","Elevate Consulting","Internship","Hybrid","Mumbai, India","0-1 years","₹10,000–₹16,000 / month","excel, sql, communication, statistics, data analysis","Gather requirements, prepare reports, analyze business data and support stakeholder communication."),
("DevOps Engineer Trainee","CloudForge","Full-time","On-site","Gurugram, India","0-1 years","₹3.5–5 LPA","linux, docker, kubernetes, aws, git, cloud computing","Assist CI/CD pipelines, container deployments, monitoring and cloud automation."),
("NLP Research Intern","LanguageAI Lab","Internship","Remote","Remote, India","0-1 years","₹15,000–₹25,000 / month","python, nlp, machine learning, pandas, pytorch","Prepare text datasets, evaluate NLP models and document research experiments."),
("UI/UX Design Intern","Mosaic Design Co.","Internship","Remote","Remote, India","0-1 years","₹8,000–₹14,000 / month","figma, ui/ux, communication","Create wireframes, prototypes and design systems; conduct usability reviews and iterate on feedback."),
("Mobile App Developer Intern","AppNest","Internship","Hybrid","Hyderabad, India","0-1 years","₹10,000–₹18,000 / month","android, kotlin, java, firebase, git","Build Android features, connect Firebase services and test mobile experiences."),
("Power BI Developer Trainee","MetricWorks","Full-time","Hybrid","Chennai, India","0-1 years","₹3–4.5 LPA","power bi, sql, excel, data analysis, statistics","Develop reports, create data models, write DAX measures and validate dashboards."),
("Technical Support Engineer","HelpWave Technologies","Full-time","On-site","Visakhapatnam, India","0-1 years","₹2.8–4 LPA","communication, networking, linux, troubleshooting","Resolve technical issues, support customers, document solutions and escalate complex incidents."),
("Product Support Intern","LaunchPad Software","Internship","Remote","Remote, India","0-1 years","₹8,000–₹15,000 / month","communication, sql, troubleshooting, excel","Investigate user issues, reproduce bugs, maintain help articles and collaborate with engineering.")
]

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL,created TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY,user_id INTEGER UNIQUE,name TEXT,email TEXT,filename TEXT,path TEXT,text TEXT,skills TEXT,experience TEXT,location TEXT,created TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY,title TEXT,company TEXT,kind TEXT,mode TEXT,location TEXT,experience TEXT,salary TEXT,skills TEXT,description TEXT,hr_id INTEGER,created TEXT,active INTEGER DEFAULT 1)""")
        c.execute("""CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY,candidate_id INTEGER,job_id INTEGER,status TEXT DEFAULT 'Applied',created TEXT,UNIQUE(candidate_id,job_id))""")
        c.execute("""CREATE TABLE IF NOT EXISTS saved_jobs(candidate_id INTEGER,job_id INTEGER,created TEXT,UNIQUE(candidate_id,job_id))""")
        if c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]==0:
            now=datetime.now().isoformat(timespec="seconds")
            c.executemany("INSERT INTO jobs(title,company,kind,mode,location,experience,salary,skills,description,created) VALUES(?,?,?,?,?,?,?,?,?,?)",[(a,b,k,m,l,e,s,sk,d,now) for a,b,k,m,l,e,s,sk,d in SEED_JOBS])
init_db()

def pw_hash(pw,salt=None):
    salt=salt or secrets.token_hex(16)
    digest=hashlib.pbkdf2_hmac("sha256",pw.encode(),salt.encode(),180000).hex()
    return salt+"$"+digest

def check_pw(pw,stored):
    try:
        salt,digest=stored.split("$",1)
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256",pw.encode(),salt.encode(),180000).hex(),digest)
    except Exception:return False

def extract_resume(f):
    raw=f.getvalue(); name=f.name.lower()
    if name.endswith(".pdf"):
        doc=fitz.open(stream=raw,filetype="pdf"); return "\n".join(p.get_text() for p in doc)
    if name.endswith(".docx"):
        doc=Document(io.BytesIO(raw)); return "\n".join(p.text for p in doc.paragraphs)
    if name.endswith(".txt"):return raw.decode("utf-8",errors="ignore")
    raise ValueError("Please upload a PDF, DOCX or TXT resume.")

def find_skills(text):
    t=re.sub(r"\s+"," ",text.lower())
    return sorted(s for s in SKILLS if re.search(r"(?<![a-z0-9])"+re.escape(s)+r"(?![a-z0-9])",t))

def score_resume(resume,jobtext):
    rs=set(find_skills(resume)); js=set(find_skills(jobtext))
    matched=sorted(rs&js); missing=sorted(js-rs)
    coverage=len(matched)/len(js)*100 if js else 0
    try:
        x=TfidfVectorizer(stop_words="english").fit_transform([resume,jobtext])
        sim=float(cosine_similarity(x[0:1],x[1:2])[0][0])*100
    except Exception:sim=0
    return round(.75*coverage+.25*sim),matched,missing

def get_candidate(uid):
    with db() as c:return c.execute("SELECT * FROM candidates WHERE user_id=?",(uid,)).fetchone()

def ensure_candidate(user):
    ca=get_candidate(user["id"])
    if not ca:
        with db() as c:c.execute("INSERT INTO candidates(user_id,name,email,created) VALUES(?,?,?,?)",(user["id"],user["name"],user["email"],datetime.now().isoformat()))
        ca=get_candidate(user["id"])
    return ca

def all_jobs(search="",kind="All",mode="All"):
    q="SELECT * FROM jobs WHERE active=1"; args=[]
    if search:
        q+=" AND (title LIKE ? OR company LIKE ? OR skills LIKE ? OR location LIKE ?)"
        args += [f"%{search}%"]*4
    if kind!="All":q+=" AND kind=?";args.append(kind)
    if mode!="All":q+=" AND mode=?";args.append(mode)
    with db() as c:return c.execute(q+" ORDER BY id DESC",args).fetchall()

def candidate_matches(ca):
    if not ca or not ca["text"]:return []
    result=[]
    for j in all_jobs():
        score,matched,missing=score_resume(ca["text"],j["title"]+" "+j["skills"]+" "+j["description"])
        result.append((score,j,matched,missing))
    return sorted(result,key=lambda x:x[0],reverse=True)

def hero(kicker,title,subtitle):
    st.markdown(f'<div class="hero"><div class="eyebrow">{kicker}</div><h1>{title}</h1><p>{subtitle}</p></div>',unsafe_allow_html=True)

def metric(label,value,sub="Live platform data"):
    st.markdown(f'<div class="metric"><div class="k">{label}</div><div class="v">{value}</div><div class="s">{sub}</div></div>',unsafe_allow_html=True)

def pills(text):
    return " ".join(f'<span class="pill">{x.strip()}</span>' for x in (text or "").split(",") if x.strip())

def job_card(j,score=None,matched=None,missing=None):
    score_html=f'<span class="pill">✦ {score}% match</span>' if score is not None else ""
    st.markdown(f"""<div class="job"><div style="display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap">
    <div><div style="font-size:19px;font-weight:800;color:#202846">{j['title']}</div>
    <div style="color:#65738a;font-size:13px;margin-top:4px">{j['company']} &nbsp;·&nbsp; {j['location']}</div></div>
    <div>{score_html}<span class="pill">{j['kind']}</span><span class="pill">{j['mode']}</span></div></div>
    <div style="margin:12px 0;color:#526078;font-size:13px">{j['description']}</div>
    <div>{pills(j['skills'])}</div>
    <div style="margin-top:12px;color:#77849a;font-size:12px">◷ {j['experience']} &nbsp; · &nbsp; ◈ {j['salary']}</div></div>""",unsafe_allow_html=True)
    if matched is not None:
        st.caption("Matched skills: "+(", ".join(matched) if matched else "None detected")+" | Skills to build: "+(", ".join(missing[:8]) if missing else "No major gaps detected"))

def logout():
    for k in ["user","portal"]:st.session_state.pop(k,None)
    st.rerun()

def auth_screen():
    st.markdown('<div class="auth-wrap">',unsafe_allow_html=True)
    hero("CAREER INTELLIGENCE PLATFORM","Find your next opportunity. Build your next chapter.","One connected workspace for candidates and hiring teams — smarter matching, clearer insights and a better hiring experience.")
    col1,col2=st.columns(2)
    with col1:
        st.markdown('<div class="auth-card">',unsafe_allow_html=True)
        st.markdown("### 👩‍💻 Candidate portal")
        st.write("Discover relevant roles, understand your skill fit and manage applications.")
        if st.button("Continue as Candidate",use_container_width=True,type="primary"):st.session_state.portal="Candidate";st.rerun()
        st.markdown('</div>',unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="auth-card">',unsafe_allow_html=True)
        st.markdown("### 🏢 HR / Recruiter portal")
        st.write("Publish opportunities, review matched profiles and manage your pipeline.")
        if st.button("Continue as HR",use_container_width=True):st.session_state.portal="HR";st.rerun()
        st.markdown('</div>',unsafe_allow_html=True)
    st.markdown("</div>",unsafe_allow_html=True)
    st.markdown("<div style='text-align:center;color:#8792a6;font-size:12px'>TALENTBRIDGE AI · Resume intelligence · Job discovery · Recruitment workspace</div>",unsafe_allow_html=True)

def login_portal():
    role=st.session_state.get("portal","Candidate")
    st.markdown('<div class="auth-wrap">',unsafe_allow_html=True)
    if st.button("← Back to portal selection"):st.session_state.pop("portal",None);st.rerun()
    hero("SECURE WORKSPACE",f"{role} { 'Workspace' if role=='Candidate' else 'Recruiter Console'}","Sign in to continue, or create a new account to get started.")
    login,register=st.tabs(["Sign in","Create account"])
    with login:
        with st.form("login_"+role):
            email=st.text_input("Email address")
            password=st.text_input("Password",type="password")
            submit=st.form_submit_button("Sign in",type="primary",use_container_width=True)
        if submit:
            with db() as c:u=c.execute("SELECT * FROM users WHERE email=? AND role=?",(email.strip().lower(),role)).fetchone()
            if u and check_pw(password,u["password"]):st.session_state.user=dict(u);st.rerun()
            else:st.error("We couldn't verify those details. Check your email, password and portal.")
    with register:
        with st.form("register_"+role):
            name=st.text_input("Full name" if role=="Candidate" else "HR / Recruiter name")
            email=st.text_input("Work or personal email")
            pw=st.text_input("Create password",type="password")
            confirm=st.text_input("Confirm password",type="password")
            company=st.text_input("Company name (HR only)") if role=="HR" else None
            submit=st.form_submit_button("Create account",type="primary",use_container_width=True)
        if submit:
            if not name.strip() or not email.strip() or len(pw)<8:st.error("Enter your name and email, and use a password with at least 8 characters.")
            elif pw!=confirm:st.error("Passwords do not match.")
            else:
                try:
                    with db() as c:
                        cur=c.execute("INSERT INTO users(name,email,password,role,created) VALUES(?,?,?,?,?)",(name.strip(),email.strip().lower(),pw_hash(pw),role,datetime.now().isoformat()))
                        uid=cur.lastrowid
                        if role=="Candidate":c.execute("INSERT INTO candidates(user_id,name,email,created) VALUES(?,?,?,?)",(uid,name.strip(),email.strip().lower(),datetime.now().isoformat()))
                    st.success("Account created. Please sign in.")
                except sqlite3.IntegrityError:st.error("An account with this email already exists.")
    st.markdown("</div>",unsafe_allow_html=True)

def assistant_reply(question,ca=None):
    q=question.lower()
    if any(x in q for x in ["match","fit","suitable","recommend"]):
        if ca and ca["text"]:
            ms=candidate_matches(ca)
            if ms:
                top=ms[:3]
                return "Based on the skills found in your uploaded resume, your strongest current matches are:\n\n"+"\n".join([f"• **{j['title']}** at {j['company']} — **{s}%** estimated match." for s,j,_,_ in top])+"\n\nThese scores are decision-support estimates, not hiring decisions."
        return "Upload your latest PDF, DOCX or TXT resume first. I can then compare its skills and content with the available roles."
    if any(x in q for x in ["resume","cv","improve"]):
        return "For a stronger resume: (1) tailor the summary to the target role, (2) show measurable outcomes in project bullets, (3) list tools beside the project where you used them, (4) keep formatting readable and ATS-friendly, and (5) check spelling and dates. Share a target role and I can suggest a focused checklist."
    if any(x in q for x in ["interview","prepare"]):
        return "A practical interview plan: revise core concepts for your target role, prepare a 60-second introduction, explain two projects using problem → approach → result, practise role-specific questions, and prepare thoughtful questions for the interviewer. Ask me for a Python, Java, SQL, data or HR mock interview."
    if any(x in q for x in ["skill","learn","gap"]):
        if ca and ca["text"]:
            ms=candidate_matches(ca)
            if ms:
                _,j,matched,missing=ms[0]
                return f"For **{j['title']}**, detected strengths include: {', '.join(matched) or 'not yet detected'}. Skills in the job description that were not detected: {', '.join(missing) or 'none'}. Prioritize 1–2 gaps, build a small project, and add evidence to your resume."
        return "Choose a target role, compare its job requirements with your current skills, then prioritize one technical skill and one portfolio project at a time."
    if any(x in q for x in ["job","career","role"]):
        return "Explore roles by title, skill, work mode and location in Job Explorer. Common early-career paths include Python Developer, Full Stack Developer, Data Analyst, QA Engineer, Cloud Support, AI/ML Intern and Technical Support."
    return "I’m your TalentBridge career assistant. I can help with resume improvement, job matching, skill gaps, career paths and interview preparation. Try asking: “How can I improve my resume?”, “Which jobs match my skills?” or “Prepare me for a Python interview.”"

def assistant_panel(ca=None):
    st.markdown("### ✦ Career AI Assistant")
    st.caption("Guidance is generated from built-in career workflows and your resume when available. It is not a live external LLM.")
    if "chat" not in st.session_state:st.session_state.chat=[("assistant","Hi! I can help with resume feedback, job matching, skill gaps and interview preparation. What would you like to work on?")]
    for who,msg in st.session_state.chat:
        with st.chat_message(who):st.markdown(msg)
    prompt=st.chat_input("Ask about your resume, jobs or career...")
    if prompt:
        st.session_state.chat.append(("user",prompt))
        st.session_state.chat.append(("assistant",assistant_reply(prompt,ca)))
        st.rerun()

def candidate_app(user):
    ca=ensure_candidate(user)
    with st.sidebar:
        st.markdown("## ✦ TalentBridge")
        st.caption("CANDIDATE WORKSPACE")
        st.markdown(f"**{user['name']}**")
        page=st.radio("NAVIGATION",["Overview","Find jobs","My applications","My profile & resume","AI career assistant"],label_visibility="collapsed")
        st.divider()
        st.caption("Signed in as Candidate")
        if st.button("Sign out",use_container_width=True):logout()
    if page=="Overview":
        hero("YOUR CAREER, IN MOTION","Welcome back, "+user["name"].split()[0]+".","A clearer view of your opportunities starts here. Explore roles matched to your skills and keep your next move moving.")
        matches=candidate_matches(ca)
        with db() as c:
            apps=c.execute("SELECT COUNT(*) FROM applications WHERE candidate_id=?",(ca["id"],)).fetchone()[0]
            saved=c.execute("SELECT COUNT(*) FROM saved_jobs WHERE candidate_id=?",(ca["id"],)).fetchone()[0]
        a,b,d=st.columns(3)
        with a:metric("Recommended roles",len(matches),"Based on your resume")
        with b:metric("Applications",apps,"Your active job journey")
        with d:metric("Saved jobs",saved,"Roles to revisit")
        st.markdown("### Your strongest matches")
        if matches:
            for score,j,m,n in matches[:3]:
                job_card(j,score,m,n)
                x,y=st.columns([1,5])
                with x:
                    if st.button("View role",key=f"ov_{j['id']}"):st.session_state.selected_job=j["id"];st.session_state.candidate_page="Find jobs";st.rerun()
        else:st.info("Upload a resume in My profile & resume to unlock personalized job recommendations.")
        st.markdown("### Quick actions")
        x,y,z=st.columns(3)
        with x:
            if st.button("Explore all jobs",use_container_width=True):st.session_state.candidate_page="Find jobs";st.rerun()
        with y:
            if st.button("Update resume",use_container_width=True):st.session_state.candidate_page="My profile & resume";st.rerun()
        with z:
            if st.button("Ask career assistant",use_container_width=True):st.session_state.candidate_page="AI career assistant";st.rerun()
    elif page=="Find jobs":
        hero("JOB DISCOVERY","Find work that fits your next step.","Search roles by keyword, filter by work style and see how your resume aligns.")
        q=st.text_input("Search title, company, skill or location")
        f1,f2=st.columns(2)
        with f1:kind=st.selectbox("Employment type",["All","Full-time","Internship","Part-time","Contract"])
        with f2:mode=st.selectbox("Work mode",["All","Remote","Hybrid","On-site"])
        jobs=all_jobs(q,kind,mode)
        rec={j["id"]:(s,m,n) for s,j,m,n in candidate_matches(ca)}
        st.caption(f"{len(jobs)} opportunities found")
        for j in jobs:
            s,m,n=rec.get(j["id"],(None,None,None))
            job_card(j,s,m,n)
            c1,c2,c3=st.columns([1,1,4])
            with c1:
                if st.button("Apply",key=f"apply_{j['id']}",type="primary"):
                    if not ca["text"]:st.warning("Upload a resume before applying.")
                    else:
                        with db() as c:
                            c.execute("INSERT OR IGNORE INTO applications(candidate_id,job_id,status,created) VALUES(?,?,?,?)",(ca["id"],j["id"],"Applied",datetime.now().isoformat()))
                        st.success("Application recorded.");st.rerun()
            with c2:
                if st.button("☆ Save",key=f"save_{j['id']}"):
                    with db() as c:c.execute("INSERT OR IGNORE INTO saved_jobs(candidate_id,job_id,created) VALUES(?,?,?)",(ca["id"],j["id"],datetime.now().isoformat()))
                    st.toast("Job saved")
    elif page=="My applications":
        hero("APPLICATION TRACKER","Every application, in one place.","Review your submitted applications and saved opportunities.")
        with db() as c:
            rows=c.execute("SELECT a.status,a.created,j.title,j.company,j.location,j.salary FROM applications a JOIN jobs j ON j.id=a.job_id WHERE a.candidate_id=? ORDER BY a.id DESC",(ca["id"],)).fetchall()
            saved=c.execute("SELECT j.* FROM saved_jobs s JOIN jobs j ON j.id=s.job_id WHERE s.candidate_id=?",(ca["id"],)).fetchall()
        st.markdown("### Submitted applications")
        if rows:st.dataframe(pd.DataFrame([dict(r) for r in rows]),use_container_width=True,hide_index=True)
        else:st.info("You haven't applied to a role yet.")
        st.markdown("### Saved jobs")
        for j in saved:job_card(j)
        if not saved:st.caption("Saved roles will appear here.")
    elif page=="My profile & resume":
        hero("YOUR PROFESSIONAL PROFILE","Make your experience discoverable.","Keep your profile current so job recommendations can reflect your skills and goals.")
        with st.form("profile"):
            name=st.text_input("Full name",ca["name"] or user["name"])
            location=st.text_input("Preferred location",ca["location"] or "")
            experience=st.selectbox("Experience level",["Fresher","0–1 years","1–2 years","2–4 years","4+ years"],index=["Fresher","0–1 years","1–2 years","2–4 years","4+ years"].index(ca["experience"]) if ca["experience"] in ["Fresher","0–1 years","1–2 years","2–4 years","4+ years"] else 0)
            submit=st.form_submit_button("Save profile",type="primary")
        if submit:
            with db() as c:c.execute("UPDATE candidates SET name=?,location=?,experience=? WHERE id=?",(name,location,experience,ca["id"]))
            st.success("Profile updated.");st.rerun()
        st.markdown("### Resume intelligence")
        f=st.file_uploader("Upload latest resume",type=["pdf","docx","txt"])
        if st.button("Analyze and save resume",type="primary",disabled=f is None):
            try:
                txt=extract_resume(f)
                if not txt.strip():raise ValueError("No readable text found. Image-only scanned PDFs need OCR before analysis.")
                sk=find_skills(txt);digest=hashlib.sha256(f.getvalue()).hexdigest()[:14]
                path=os.path.join(UPLOADS,digest+"_"+re.sub(r"[^A-Za-z0-9._-]","_",f.name))
                with open(path,"wb") as out:out.write(f.getvalue())
                with db() as c:c.execute("UPDATE candidates SET filename=?,path=?,text=?,skills=? WHERE id=?",(f.name,path,txt,", ".join(sk),ca["id"]))
                st.success("Resume analyzed and saved.")
                st.rerun()
            except Exception as e:st.error(str(e))
        if ca["filename"]:
            st.success("Current resume: "+ca["filename"])
            st.markdown("**Detected skills**")
            st.markdown(pills(ca["skills"]),unsafe_allow_html=True)
            if ca["text"]:
                with st.expander("View extracted resume text"):st.text(ca["text"][:16000])
        else:st.info("No resume uploaded yet. Upload a PDF, DOCX or TXT file to generate recommendations.")
    else:
        hero("CAREER COPILOT","A practical partner for your next move.","Ask questions about your resume, interviews, skills or career direction.")
        assistant_panel(ca)

def hr_app(user):
    with st.sidebar:
        st.markdown("## ✦ TalentBridge")
        st.caption("RECRUITER WORKSPACE")
        st.markdown(f"**{user['name']}**")
        page=st.radio("NAVIGATION",["HR overview","Manage jobs","Candidate pipeline","AI matching","Recruiter assistant"],label_visibility="collapsed")
        st.divider();st.caption("Signed in as HR / Recruiter")
        if st.button("Sign out",use_container_width=True):logout()
    with db() as c:
        nc=c.execute("SELECT COUNT(*) FROM candidates WHERE text IS NOT NULL AND text!=''").fetchone()[0]
        nj=c.execute("SELECT COUNT(*) FROM jobs WHERE active=1").fetchone()[0]
        na=c.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        np=c.execute("SELECT COUNT(*) FROM applications WHERE status='Shortlisted'").fetchone()[0]
    if page=="HR overview":
        hero("RECRUITMENT INTELLIGENCE","Hire with more signal, less noise.","Your hiring workspace brings job publishing, candidate discovery and explainable skill matching together.")
        a,b,c,d=st.columns(4)
        with a:metric("Resume profiles",nc,"Candidates with a resume")
        with b:metric("Active jobs",nj,"Published opportunities")
        with c:metric("Applications",na,"Across the platform")
        with d:metric("Shortlisted",np,"Recruiter-reviewed status")
        st.markdown("### Recent applications")
        with db() as c:rows=c.execute("SELECT ca.name,ca.email,j.title,j.company,a.status,a.created FROM applications a JOIN candidates ca ON ca.id=a.candidate_id JOIN jobs j ON j.id=a.job_id ORDER BY a.id DESC LIMIT 12").fetchall()
        if rows:st.dataframe(pd.DataFrame([dict(r) for r in rows]),use_container_width=True,hide_index=True)
        else:st.info("Applications will appear here when candidates apply.")
    elif page=="Manage jobs":
        hero("OPPORTUNITY STUDIO","Create roles candidates can discover.","Add detailed job descriptions and required skills to power better recommendations.")
        with st.form("newjob"):
            x,y=st.columns(2)
            with x:title=st.text_input("Job title");company=st.text_input("Company",user["name"]+"'s company")
            with y:kind=st.selectbox("Employment type",["Full-time","Internship","Part-time","Contract"]);mode=st.selectbox("Work mode",["On-site","Hybrid","Remote"])
            x,y,z=st.columns(3)
            with x:location=st.text_input("Location","India")
            with y:exp=st.text_input("Experience","0-2 years")
            with z:salary=st.text_input("Salary range","As per company policy")
            skills=st.text_input("Required skills (comma separated)")
            desc=st.text_area("Job description",height=150,placeholder="Responsibilities, qualifications, preferred experience and what success looks like...")
            submit=st.form_submit_button("＋ Publish opportunity",type="primary")
        if submit:
            if not all([title.strip(),company.strip(),skills.strip(),desc.strip()]):st.error("Please complete title, company, skills and description.")
            else:
                with db() as c:c.execute("INSERT INTO jobs(title,company,kind,mode,location,experience,salary,skills,description,hr_id,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(title,company,kind,mode,location,exp,salary,skills,desc,user["id"],datetime.now().isoformat()))
                st.success("Opportunity published.");st.rerun()
        st.markdown("### Published opportunities")
        with db() as c:jobs=c.execute("SELECT * FROM jobs WHERE active=1 ORDER BY id DESC").fetchall()
        for j in jobs:
            with st.expander(f"{j['title']} · {j['company']}"):
                st.write(j["description"]);st.caption(f"{j['location']} · {j['kind']} · {j['mode']} · {j['salary']}")
                if st.button("Close this job",key=f"close_{j['id']}"):
                    with db() as c:c.execute("UPDATE jobs SET active=0 WHERE id=?",(j["id"],))
                    st.rerun()
    elif page=="Candidate pipeline":
        hero("TALENT DIRECTORY","Explore candidate profiles.","Review resume evidence and update application stages. Use matching as decision support, not automatic rejection.")
        search=st.text_input("Search candidate name, email or skill")
        with db() as c:
            rows=c.execute("SELECT * FROM candidates WHERE text IS NOT NULL AND text!='' AND (name LIKE ? OR email LIKE ? OR skills LIKE ?) ORDER BY id DESC",('%'+search+'%',)*3).fetchall()
        if not rows:st.info("No matching resume profiles found yet.")
        for ca in rows:
            with st.expander(f"{ca['name']} · {ca['email']}"):
                st.markdown(pills(ca["skills"]),unsafe_allow_html=True)
                st.caption(f"Experience: {ca['experience'] or 'Not specified'} · Location: {ca['location'] or 'Not specified'} · Resume: {ca['filename']}")
                st.text(ca["text"][:5000])
                with db() as c:apps=c.execute("SELECT a.id,a.status,j.title,j.company FROM applications a JOIN jobs j ON j.id=a.job_id WHERE a.candidate_id=?",(ca["id"],)).fetchall()
                if apps:
                    for ap in apps:
                        st.write(f"**{ap['title']}** — {ap['status']}")
                        status=st.selectbox("Update application status",["Applied","Under Review","Shortlisted","Interview","Rejected","Hired"],index=["Applied","Under Review","Shortlisted","Interview","Rejected","Hired"].index(ap["status"]),key=f"status_{ap['id']}")
                        if st.button("Save status",key=f"save_status_{ap['id']}"):
                            with db() as c:c.execute("UPDATE applications SET status=? WHERE id=?",(status,ap["id"]))
                            st.success("Status updated.");st.rerun()
    elif page=="AI matching":
        hero("MATCH INTELLIGENCE","Find the strongest skill alignment.","Compare candidate resumes against active roles and inspect matched and missing skills.")
        with db() as c:cs=c.execute("SELECT * FROM candidates WHERE text IS NOT NULL AND text!=''").fetchall();js=c.execute("SELECT * FROM jobs WHERE active=1").fetchall()
        if not cs or not js:st.info("Add candidate resumes and active jobs to start matching.")
        else:
            cm={f"{x['name']} · {x['email']}":x for x in cs};jm={f"{x['title']} · {x['company']}":x for x in js}
            x,y=st.columns(2)
            with x:cl=st.selectbox("Candidate profile",list(cm))
            with y:jl=st.selectbox("Open role",list(jm))
            ca=cm[cl];j=jm[jl]
            score,matched,missing=score_resume(ca["text"],j["title"]+" "+j["skills"]+" "+j["description"])
            st.markdown(f'<div class="panel"><div class="small-title">Estimated content and skill alignment</div><div style="font-size:48px;font-weight:800;color:#6651d8">{score}%</div><div class="muted">A review aid only — not a measure of candidate potential or a hiring decision.</div></div>',unsafe_allow_html=True)
            st.progress(score/100)
            x,y=st.columns(2)
            with x:st.markdown("**Matched skills**");st.success(", ".join(matched) or "No listed skills detected")
            with y:st.markdown("**Not detected in resume**");st.warning(", ".join(missing) or "No gaps detected")
            st.markdown("**Role details**");job_card(j)
        st.markdown("### All candidate-to-job matches")
        report=[]
        for ca in cs if 'cs' in locals() else []:
            for j in js:
                s,m,n=score_resume(ca["text"],j["title"]+" "+j["skills"]+" "+j["description"])
                report.append({"Candidate":ca["name"],"Email":ca["email"],"Role":j["title"],"Company":j["company"],"Match %":s,"Matched skills":", ".join(m),"Skills not detected":", ".join(n)})
        if report:
            df=pd.DataFrame(report).sort_values("Match %",ascending=False)
            st.dataframe(df,use_container_width=True,hide_index=True)
            st.download_button("Download matching report (CSV)",df.to_csv(index=False).encode(), "talentbridge_matching_report.csv","text/csv")
    else:
        hero("RECRUITER COPILOT","Make your hiring workflow more focused.","Ask for help writing job descriptions, reviewing matching signals or structuring interviews.")
        assistant_panel(None)

def main():
    if "user" not in st.session_state:
        if "portal" not in st.session_state:auth_screen()
        else:login_portal()
        return
    user=st.session_state.user
    if user["role"]=="Candidate":candidate_app(user)
    else:hr_app(user)

main()
