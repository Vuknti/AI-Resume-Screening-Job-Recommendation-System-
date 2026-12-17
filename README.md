# TalentBridge AI — Resume Screening & Job Recommendation System

A Streamlit-based career and recruitment platform with separate Candidate and HR portals.

## Features

### Candidate portal
- Separate candidate sign-in and account registration
- Candidate profile and preferred location / experience
- PDF, DOCX and TXT resume upload and text extraction
- Skill detection from resume text
- Job explorer with keyword, employment type and work-mode filters
- Resume-to-job matching with matched and not-detected skills
- Apply to jobs, save jobs and track application status
- Career assistant for resume, interview, skills and job-search guidance

### HR / Recruiter portal
- Separate HR sign-in and account registration
- Recruitment dashboard and application metrics
- Create and close job postings
- Candidate directory with searchable resume profiles
- Candidate application pipeline and status updates
- Resume-to-role matching with explainable skill overlap
- Downloadable CSV matching report
- Recruiter assistant for hiring workflow guidance

### Platform
- SQLite database created automatically
- Seeded with 20 sample job listings
- Modern responsive layout, gradient hero sections, dashboard cards and sidebar navigation
- Passwords stored as salted PBKDF2-HMAC-SHA256 hashes

## Run locally

1. Install Python 3.10 or newer.
2. Extract this project folder.
3. Open a terminal in the folder.
4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Start the app:

   ```bash
   streamlit run streamlit_app.py
   ```

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository.
2. Extract this ZIP on your computer.
3. Upload the **contents** of the extracted folder to the repository root (do not upload only the ZIP).
4. Commit the files.
5. In Streamlit Community Cloud select the repository and branch.
6. Set **Main file path** to exactly:

   `streamlit_app.py`

7. Deploy.

## Important notes

- The built-in Career Assistant uses local rule-based career guidance and resume matching. It does not call a hosted LLM or require an API key.
- Matching percentages are heuristic indicators based on detected skills and TF-IDF text similarity. They are not validated hiring predictions and must not be used to automatically reject applicants.
- Resume parsing extracts embedded text from PDF/DOCX/TXT. Scanned image-only PDFs require OCR and are not supported in this version.
- This is an educational MVP. For real-world production use, add verified HR onboarding, role-based authorization, secure session management, database hosting/persistence, encryption, audit logs, retention/deletion controls, privacy notices and legal review.
- Streamlit Community Cloud local files and SQLite storage should not be treated as durable production storage. Use a managed database and object storage for production.
- Anyone can register as an HR user in this demo. Restrict HR registration or add an administrator approval workflow before real deployment.
- Do not upload resumes without the candidate's permission. Handle personal information in accordance with applicable privacy laws.

## Project structure

```text
AI_Resume_Screening_Pro/
├── streamlit_app.py
├── requirements.txt
├── README.md
├── .gitignore
└── data/
    └── resumes/
        └── .gitkeep
```
