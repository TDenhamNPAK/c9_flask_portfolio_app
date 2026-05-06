# AGENTS.md

## Cursor Cloud specific instructions

### Overview

This is a simple Flask portfolio web application (`app.py`). It serves HTML templates with Bootstrap styling and has a few interactive mini-apps (add numbers, shopping list, current time).

### Running the dev server

```
python3 app.py
```

Starts Flask dev server on `http://127.0.0.1:5000` with debug mode and hot-reloading.

### Key caveats

- **requirements.txt is outdated**: The `requirements.txt` contains many legacy packages (Flask-OpenID, psycopg2, redis, etc.) that are incompatible with Python 3.12+ and not actually used by the app. The only runtime dependencies are `flask`, `pytz`, `requests`, and `gunicorn`. Install these directly rather than from `requirements.txt`.
- **Missing template**: The `/blog` route references `blog.html` which does not exist in `templates/`. Accessing this route will raise a `TemplateNotFound` error.
- **No automated tests**: There is no test suite in this repository. Validate changes by running the dev server and testing routes manually (e.g., `curl http://127.0.0.1:5000/`).
- **No linter configured**: No linting tools (flake8, pylint, etc.) are configured in the repo.
- **Static assets are pre-built**: The `static/` directory contains vendored CSS/JS. No Node.js build step is needed to run the app.
