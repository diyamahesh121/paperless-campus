
# Paperless Campus

A sample full-stack web application showcasing **Python (Flask)** and **SQLite** with a simple **HTML/CSS** frontend. It facilitates digital record keeping and communication within a campus:

- Submit requests to administration/principal
- Schedule appointments based on available slots (admin/teachers)
- View and download past question papers
- Digital library with online readable PDFs (reference guides, research papers)
- Upload assessments/assignments; teachers can evaluate and score

> Built to showcase SQL + Python + web development skills. Suitable for portfolio and GitHub.

## Tech Stack
- **Backend**: Python, Flask
- **Database**: SQLite
- **Frontend**: HTML, CSS (minimal JS)

## Quick Start
1. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the app:
   ```bash
   flask --app app.py --debug run
   # or
   python app.py
   ```
4. Open: `http://127.0.0.1:5000`

The app creates a SQLite DB (`instance/paperless.db`) with seed data on first run.

## Default Accounts
- **Admin**: principal@campus.edu / `admin123`
- **Teacher**: teacher@campus.edu / `teacher123`
- **Student**: student@campus.edu / `student123`

> Passwords are hashed in the DB. For demo only.

## Project Structure
```
paperless-campus/
├── app.py
├── requirements.txt
├── README.md
├── schema.sql
├── templates/
├── static/
├── data/
│   ├── question_papers/
│   ├── library/
│   └── assignments/
└── instance/
```

## Features Demonstrated
- Role-based dashboards (student/teacher/admin)
- Forms & file uploads
- SQL schema, queries, constraints
- ORM-less patterns using `sqlite3` and transactions

## Notes
- This is an educational demo; not production-ready (no CSRF, limited validation).
- Replace the minimal CSS with your own design.
- Extend with pagination, email notifications, calendar UI, etc.

## License
MIT
