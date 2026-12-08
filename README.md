# Formative Feedback Manager (FFM)

A 3-tier web app for module coordinators to set up assessments with a marking scheme and give
formative feedback (a mark per criterion plus comments). Students see feedback once it is released.

| Tier | What | Where |
| --- | --- | --- |
| Presentation | Plain HTML, CSS and JavaScript calling the JSON API | `app/static/` |
| Application | Flask routes (thin) and a services layer holding the business rules | `app/routes/`, `app/services/` |
| Data | SQLAlchemy models on PostgreSQL (SQLite fallback for quick starts) | `app/models.py` |

## Quick start

Pick the terminal that matches where your copy of the project lives, and stay in it.
Bash commands do not work in PowerShell, and the other way round.

| You are using | Use these commands |
| --- | --- |
| WSL (Ubuntu), Linux or macOS | the **Bash** commands below |
| Windows PowerShell, project on a normal Windows folder such as `C:\Users\you\...` | the **PowerShell** commands below |

If your project path starts with `\\wsl.localhost\...`, the files live inside WSL, so open an Ubuntu
terminal (run `wsl` in PowerShell) and use the Bash commands.

### 1. Set up Python (once)

**Bash**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```
On a fresh Ubuntu you may first need `sudo apt install -y python3-venv python3-pip`.

**PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```
If PowerShell says running scripts is disabled, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then activate again.

You know it worked when your prompt starts with `(.venv)`. Activate it again in every new terminal.

### 2. Run the app

With no configuration the app uses a local SQLite file, so you can skip straight to this:

```
python run.py
```

Then open http://127.0.0.1:5000.

### 3. Use PostgreSQL instead (optional, recommended)

Start the database (needs Docker Desktop running; for WSL, turn on Docker Desktop's WSL integration):

```
docker compose up -d
```

Tell the app where it is, in the same terminal you will run it from:

**Bash**
```bash
export DATABASE_URL=postgresql+psycopg2://ffm:ffm@localhost:5432/ffm
python run.py
```

**PowerShell**
```powershell
$env:DATABASE_URL = "postgresql+psycopg2://ffm:ffm@localhost:5432/ffm"
python run.py
```

The variable only lasts for that terminal window. Give Postgres a few seconds to start the first time.
Stop the database with `docker compose down` (add `-v` to also delete its data).

### 4. Create a coordinator account

Self-registration only creates students, so make a coordinator with the helper script
(same command in both shells; it uses `DATABASE_URL` if you set it):

```
python create_coordinator.py coord01 coord01@example.com password123
```

### Basic Test Logins

- **Student**: `johnjohn` / `john@john.com` / `johnjohn`
- **Coordinator**: `coord01` / `coord01@example.com` / `password123`

### Troubleshooting

| Message | Cause and fix |
| --- | --- |
| `export` is not recognized | You are in PowerShell. Use the `$env:` form, or switch to WSL. |
| `No module named 'flask'` | The virtual environment is not active or packages are not installed. Activate `.venv`, then run `pip install -r requirements-dev.txt`. |
| `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once. |
| `connection refused` on port 5432 | Postgres is not up yet. Run `docker compose ps` and wait until `db` is running. |
| `port is already allocated` | Another Postgres is using 5432. Stop it, or change the port in `docker-compose.yml` and in the URL. |
| `docker: command not found` in WSL | Start Docker Desktop and enable WSL integration for your distro. |

## Tests

```
pytest --cov=app --cov-report=term-missing     # tests + coverage
ruff check .                                   # lint
```

Tests use in-memory SQLite by default. To run them on PostgreSQL (CI does this), set `TEST_DATABASE_URL`
the same way as `DATABASE_URL` above (`export ...` in Bash, `$env:TEST_DATABASE_URL = "..."` in PowerShell)
and point it at a separate database such as `.../ffm_test`.
`docs/TEST_PLAN.md` maps requirements to tests.

## Project layout

```
app/
  __init__.py        app factory
  config.py          settings from environment variables
  models.py          database tables
  routes/            HTTP endpoints (auth.py, api.py, helpers.py)
  services/          business rules: validation.py, assessments.py, marking.py
  static/            index.html, app.js, style.css
create_coordinator.py  helper to create a coordinator account
tests/               pytest suite (unit tests of rules, API tests of workflows)
docs/                TRIALS.md (evidence log), TEST_PLAN.md
.github/workflows/   CI: lint, tests, coverage on every push and pull request
```

Keep the business rules in `app/services/` rather than in the routes; that keeps them easy to test
without starting the web server.

## Team workflow

1. Pick or create an issue on GitHub.
2. Branch from `main`: `git checkout -b feature/short-name`.
3. Commit small, with clear messages. Push and open a pull request.
4. CI must pass and one other member reviews before merging.
5. Never commit directly to `main`.

## Current features

At the moment the app supports account registration and login, assessment setup, marking
criteria and deadlines, submissions, per-criterion marks, comments and feedback release. It also
keeps feedback hidden from students until the coordinator releases it.

Still to add: assessment sections and mark bands, teams, replies, notifications, a progress view,
login lockout, CSRF protection and database migrations.
