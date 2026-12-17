# AI-Powered Resume Screening and Job Recommendation System

## Run
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Streamlit Cloud deployment
Upload the CONTENTS of this folder to the root of your GitHub repository.
- Branch: `main`
- Main file path: `streamlit_app.py`

## Included
- PDF, DOCX and TXT resume upload and text extraction
- Skill detection using an editable skill vocabulary
- SQLite candidate and job storage
- Add/delete job listings
- Resume-to-job match scoring using skill coverage and TF-IDF cosine similarity
- Job recommendations, shortlist review threshold and CSV export
- Candidate profile, extracted text view and deletion

The app creates `data/resume_screening.db` and stores files in `data/resumes/`.
Scanned image-only PDFs are not OCR processed. Match scores are heuristic aids, not hiring decisions. Use human review, obtain consent and protect candidate personal information.
