# School Records

A Django project to help schools manage records and reduce workload.

## Setup

```bash
# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations (already done once)
python manage.py migrate

# Start development server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser.

## Landing Page

The home page has three actions:

- **Principal Login** — for principals to sign in
- **Teacher Login** — for teachers to sign in  
- **Create New Principal Account** — to register a new principal

Each button currently goes to a placeholder page. You can tell me what to build inside each next.

## Project structure

- `school_records/` — Django project settings and root URLs
- `core/` — main app: landing page, views, templates, static CSS
- `core/templates/core/` — HTML templates
- `core/static/core/css/` — stylesheets
