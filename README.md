# AI Recruitment Assistant Dashboard for HR

A Streamlit web application that helps HR teams screen resume PDFs against a job description. It extracts PDF text, analyzes candidates with a Gemini + LangChain pipeline when an API key is available, ranks candidates, and exports results as CSV.

## Features

- Upload job description PDF or paste job description text
- Upload single or multiple resume PDFs
- Extract text from PDFs
- Generate candidate summary, education, experience, and key skills
- Compare matching, missing, and extra skills
- Produce a 0-100 match score
- Give HR recommendation with justification
- Generate technical and HR interview questions
- Rank all candidates in a comparison table
- Download CSV results
- Radar chart comparison across Skills, Experience, Education, Projects, and Communication
- Expandable interactive candidate cards
- Chat with Resume using lightweight RAG-style retrieval
- Browser voice summary for candidate summaries
- Email draft generator for interview and rejection messages
- Signup and login for HR users
- Optional MongoDB analysis history storage
- Local fallback analysis for demo when Gemini API key is not configured

## Folder Structure

```text
AI-Recruitment-Assistant/
|-- app.py
|-- requirements.txt
|-- .env.example
|-- README.md
|-- PROJECT_EXPLANATION.md
|-- ai/
|   |-- chains.py
|   `-- llm.py
|-- components/
|   |-- ranking.py
|   |-- sidebar.py
|   `-- uploader.py
|-- data/
|   |-- sample_job_descriptions/
|   `-- sample_resumes/
|-- outputs/
|-- screenshots/
`-- utils/
    |-- auth.py
    |-- database.py
    |-- parser.py
    |-- pdf_reader.py
    `-- prompts.py
```

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment:

```bash
copy .env.example .env
```

Open `.env` and add your Gemini key if you want live AI results:

```text
GOOGLE_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=["gemini-2.5-flash","gemini-2.5-flash-lite","gemma-4-31b-it","gemma-4-26b-a4b-it","gemini-flash-lite-latest","gemini-omni-flash-preview","gemini-3-flash-preview","gemini-2.5-pro"]
GEMINI_MODEL_TIMEOUT=12
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=hr_resume_helper
MONGODB_COLLECTION=analysis_history
```

The app tries Gemini models in this order. If one model fails, it automatically tries the next model. During a multi-resume run, the first successful model is reused for the remaining resumes, and failed models are skipped to keep analysis fast. If no API key is added, the app still runs with local demo scoring.

On first run, open the Signup tab and create an account with username, email, and password. User accounts are stored locally in `data/users.json` with hashed passwords.

MongoDB is optional. If MongoDB is running and `MONGODB_URI` is correct, the app saves each candidate analysis in the `analysis_history` collection.

## Run

```bash
streamlit run app.py
```

Then open:

```text
http://localhost:8501
```

## Sample Data

Use the included PDFs for demo:

- `data/sample_resumes/` contains 5 resume PDFs
- `data/sample_job_descriptions/` contains 2 job description PDFs

## Screenshots

### Login and Signup

![Login and Signup screen](screenshots/dashboard_home.png)

### HR Dashboard

![AI Recruitment Assistant dashboard](screenshots/dashboard_home_2.png)
<!-- 
## Demo Video Checklist

1. Project introduction
2. Folder structure
3. Code explanation
4. LangChain + LLM workflow
5. Prompt template
6. Resume upload demo
7. Job description input demo
8. Resume summary
9. Skill matching
10. Candidate ranking
11. Radar chart comparison
12. Chat with Resume
13. HR feedback and email draft
14. Interview questions -->
