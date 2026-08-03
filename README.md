# PortiBot

Final-year project: a web application that helps computing graduates understand how their CV lines up with common tech roles, using structured skill extraction and AI-generated feedback. Users upload a PDF or DOCX CV, choose a target role (or auto-detect), receive an evaluation, and get a simple portfolio page generated from their CV text.

## What it does

- **CV upload** — Accepts PDF and DOCX (max **5MB**); text is extracted and normalised.
- **Privacy-first processing** — Uses local regex patterns and heuristics to redact PII from the **header** of the CV (name/email/phone/URL) while keeping the body intact so skills are not accidentally removed, before any text is sent to Gemini.
- **Skill profiling** — Uses the Google Gemini API to pull structured skills and profile data from the CV.
- **Role comparison** — Gemini compares the candidate's structured skill profile directly against curated job profiles in `job_data/`, reasoning about overlaps and gaps itself in the same call that produces the narrative evaluation.
- **Target roles** — Backend, frontend, full stack, game development, data science, AI/ML, DevOps, mobile, or **auto-detect** (recommendations across roles).
- **AI evaluation** — Gemini (currently `gemini-2.5-flash-lite`) turns the candidate's profile and role requirements into readable feedback (role-specific or auto-match views).
- **Portfolio preview** — Generates HTML for a personal portfolio from the CV; preview in the browser and download as a file.
- **Sessions** — Results are stored in a local SQLite database (`instance/session.db`) for **30 minutes** and are cleaned up on a schedule (every ~10 minutes); there is no user database.

## Tech stack

| Layer         | Choice                                                                    |
| ------------- | ------------------------------------------------------------------------- |
| Web framework | Flask 3 (application factory, blueprints)                                 |
| LLM           | Google Gen AI (`google-genai`) for extraction, matching, evaluation, portfolio HTML |
| PII redaction | Local regex + heuristics (`phonenumbers` for phone numbers), no ML model  |
| Documents     | PyMuPDF (PDF), python-docx (DOCX)                                         |
| Config        | `instance/config.py` loads environment via `python-dotenv`                |

## Project layout

```
├── app/
│   ├── __init__.py          # create_app(), Gemini client, blueprints
│   ├── routes/              # home, upload, results, preview
│   ├── services/            # CV pipeline, skills, evaluation, portfolio, job data
│   ├── templates/ & static/
│   └── utilities/           # upload validation, in-memory sessions
├── instance/config.py       # Paths, DEBUG, env-backed secrets
├── instance/session.db      # Created at runtime (SQLite session storage)
├── instance/cv_uploads/     # Created at runtime (temporary uploads)
├── job_data/                # One JSON file per role (skills, responsibilities)
├── run.py                   # Entry point: create_app() then app.run()
├── requirements.txt         # Production dependencies
└── requirements-dev.txt     # Adds test-only dependencies (pytest, etc.)
```

## Prerequisites

- **Python 3.10+** (tested with **Python 3.13** on Windows)
- A **Google Gemini API key** ([Google AI Studio](https://aistudio.google.com/)).

## Setup

1. **Clone** the repository and create a virtual environment:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

   For local development (adds `pytest` and friends), install `requirements-dev.txt` instead — it includes `requirements.txt` via `-r`.

3. **Environment variables** — Create a `.env` file in the project root (same directory as `run.py`). `instance/config.py` loads it automatically:

   | Variable         | Purpose                                                   |
   | ---------------- | --------------------------------------------------------- |
   | `GEMINI_API_KEY` | Required for Gemini calls                                 |
   | `SECRET_KEY`     | Flask secret key (sessions/signing if you extend the app) |

4. **Job data** — Ensure `job_data/*.json` files exist for each role you expose in the upload form. Each file defines `technical_skills`, `soft_skills`, and `responsibilities` that Gemini reasons over directly when matching a CV against a role.

5. **Run the app:**

   ```bash
   python run.py
   ```

   With default Flask development settings, open the URL shown in the terminal (typically `http://127.0.0.1:5000/`).

## HTTP routes (overview)

| Route                           | Description                                             |
| ------------------------------- | ------------------------------------------------------- |
| `/`                             | Landing page                                            |
| `/upload`                       | GET: form; POST: full CV pipeline → redirect to results |
| `/results/<session_id>`         | Evaluation UI (role vs auto templates)                  |
| `/preview/<session_id>`         | Portfolio preview shell                                 |
| `/preview/content/<session_id>` | Raw generated HTML for the iframe                       |
| `/download/<session_id>`        | Download portfolio as HTML attachment                   |

## Application factory and `app.app_context()`

The app is created in `create_app()` in `app/__init__.py`. After configuring the Flask app and attaching `gemini_client`, startup runs:

```python
with app.app_context():
    load_job_data(app)
```

**What this is:** Flask’s [application context](https://flask.palletsprojects.com/en/stable/appcontext/) is a stack-bound context that makes the `current_app` proxy and the `g` object available for the duration of the `with` block.

**Why it’s used here:** `load_job_data()` loads every JSON in `JOB_DATA_DIR` into a module-level `JOB_DATA` cache (`app/services/job_data.py`). That runs once at import/factory time, not during an HTTP request—so there is no request context. Wrapping this work in `app.app_context()` is the standard Flask pattern for “application-level” setup so that:

- Any code in the load path (now or later) can safely use `current_app` or `g` without surprises.
- Behaviour stays consistent with other Flask extensions or helpers that expect an active app context.

The load function already receives `app` explicitly and reads `app.config`, which works on the instance without a context; the context is still useful as lifecycle hygiene and for future changes.

## Limitations (for markers and future work)

- Sessions are stored in a local SQLite database and expire after 30 minutes.
- Uploaded files are deleted after processing; there is no long-term CV storage.
- Job profiles are static JSON, not live job listings.
- Rate limits and costs apply to the Gemini API in production use.
- PII redaction uses local regex patterns and layout heuristics rather than an NER model — it is less robust than a full NLP-based approach for non-standard CV layouts (e.g. a name not on its own line, or split across lines). Location redaction was dropped entirely; there is no lightweight, reliable local alternative without reintroducing a large model or gazetteer.

## License and academic use

This repository is submitted as part of a final-year project. Reuse of third-party libraries is subject to their respective licenses.
