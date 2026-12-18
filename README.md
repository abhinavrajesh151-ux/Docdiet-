# DocDiet

DocDiet is a Flask web application for managing patient registrations, health information, and diet plans. Doctors can review patient registrations, manage diet records, and assign diets; patients can sign up, submit health details, and view their assigned plan.

## Features

- Patient registration and login
- Doctor login and dashboard
- Patient approval and patient detail views
- Patient health records, including blood sugar, blood pressure, cholesterol, height, weight, allergies, and medical conditions
- Diet plan creation, editing, and assignment
- SQLite database created automatically when the application starts

## Requirements

- Python 3.11 or later
- Flask 3.x
- Werkzeug (used for password hashing)

The application uses Python's built-in `sqlite3` module. Install Flask with:

```bash
python -m pip install Flask
```

## Run locally

From the project directory, run:

```bash
python app.py
```

On Windows, you can activate the included virtual environment first:

```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

The development server is available at [http://127.0.0.1:5000](http://127.0.0.1:5000). The app initializes its tables in `docdiet.db` when run directly. If the database is absent, it will be created in the project directory.

## Main pages

| Page | URL |
| --- | --- |
| Home | `/` |
| Doctor sign-in | `/doctor-login` |
| Doctor dashboard | `/doctor-dashboard` |
| Patient registration | `/patient-register` |
| Patient sign-in | `/patient-login` |
| Patient dashboard | `/patient-dashboard` |
| Patient health details | `/patient-health` |
| Diet management | `/diet-master` |

Doctor-only pages require a doctor session. The current development credentials are `doctor` / `DocDiet@123`.

## Project layout

```text
app.py                 Flask routes and SQLite schema
docdiet.db             SQLite database (created/used at runtime)
templates/             Jinja HTML templates
static/css/style.css   Application styles
```

## Development notes

The app currently uses a hard-coded Flask secret key and development doctor credentials, and starts Flask with debug mode enabled. These settings are suitable only for local development. Before deployment, move secrets and credentials into environment configuration, set a strong secret key, and disable debug mode. Back up `docdiet.db` before replacing or removing it; it stores application records.
