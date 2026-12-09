# Trial log

Add an entry whenever a tool or approach is actually tried. Short entries are ok, but include what
was tried, what went wrong or worked, and what was decided afterwards

## Entry template
Add an entry whenever a tool or approach is actually tried. Short entries are fine, but include what
was tried, what went wrong or worked, and what was decided afterwards.

## basic template

### Trial N: [tool or question]
- Date and person: [  ]
- What happened: [what was tried and the result]
- Evidence: [commit, PR, run or screenshot]
- Decision: [what we kept or changed and why]

### Trial 1: pytest catches a broken rule
- Date and person: 05/12/2026, Yannis
- What happened: I changed the mark validation in validation.py to allow max_mark + 1 and ran pytest. Tests failed, including test_mark_partitions_for_criterion_max_15, which checks that 16 out of 15 is rejected. This confirmed the boundary test catches an off-by-one error. I reverted the change and the suite passed again.
- Evidence: see evidence /evidence/trial_1_pass.png for passing test and /evidence/trial_1_fail.png for the failed test after the change
- Decision: I reverted the change and added a test for the maximum mark rule, then ran pytest again to confirm it passed.

### Trial 2: ruff and CI
- Date and person: 05/12/2026, Yannis
- What happened: I introduced a deliberate linting error (unused import) and pushed to GitHub. The CI failed as expected, and the ruff check in the CI logs showed the error.
- Evidence: see evidence /evidence/trial_2_fail.png for the failed CI run and /evidence/trial_2_pass.png for the passing CI run after fixing the error
- Decision: I fixed the lint error and pushed again, confirming that the CI passed.

### Trial 3: PostgreSQL vs SQLite
- Date and person: 05/12/2026, Yannis
- What happened: Ran the app with no DATABASE_URL set (uses SQLite default) and with it
set to the Postgres respective container, and compared. Along the way, I discovered that the app falls
  back to SQLite silently if DATABASE_URL is missing or set incorrectly (for example the zsh command
  `set VAR value` instead of `export VAR=value` fails silently and leaves the app on SQLite
  with no warning) - this initially caused confusion for me when accounts seemed to exist across both
  databases, when in fact Postgres was never actually being used. Confirmed the opposite failure mode
  too: pointing DATABASE_URL at a database that doesn't exist (ffm_test, which is only created
  in CI) fails loudly with a clear psycopg2.OperationalError, showing the app does actually
  depend on Postgres once the variable is correctly set. Inspected the schema with
  `docker compose exec db psql -U ffm -d ffm` and \dt as shown in the evidence screenshots
- Evidence: /evidence/trial_3_sqlite.png, /evidence/trial_3_psql.png, /evidence/trial_3_psql_tables.png, /evidence/trial_3_psql_err.png
- Decision: Keep PostgreSQL as the primary database for production-like use (matches NFR06,
  NFR07, NFR08, and is what CI tests against); keep the SQLite fallback for quicker local starts or similar scenarios.
  Flag the silent fallback as a risk: a misconfigured DATABASE_URL fails silently rather than
  erroring, which could let a team member test against the wrong database without noticing.

### Trial 4: Django prototype vs Flask
- Date and person: 06/12/2026, Yannis
- What happened: Built a minimalistic Django project (`django-admin startproject`) with a single
  Assessment model matching the one already defined in the Flask app (w/ title, description, deadline).
  Ran `makemigrations` cmd and `migrate` cmd: Django generated a migration file for the model and
  applied 17 migrations in total, covering admin, auth, contenttypes and sessions, none of
  which were actually written by hand. Hit a version error running against the local SQLite install
  (3.31.1, Django requires 3.37+), so pointed the project at the same Postgres container
  used by the Flask app instead; after that, setup succeeded. Registered the model with
  `admin.site.register(Assessment)` and got a working CRUD interface (list, add, change)
  at /admin with no routes, templates or forms written by hand, and a login screen with
  password strength/common-password checks enforced automatically on createsuperuser.
- Evidence: /evidence/trial_4_django_assessments.png, /evidence/trial_4_django_dash.png, /evidence/trial_4_django_logincreation.png,
 /evidence/trial_4_flask_dash.png, /evidence/trial_4_flask.png
 - Decision: Kept Flask. The app and tests were already built on it, and switching halfway through would cost more than it saves. The trial made the cost of that choice solid: Django provides migrations, an admin interface, authentication, password validation and CSRF protection by default, while our README lists CSRF protection, migrations and login lockout as still to add (NFR05, NFR06). These are planned for Coursework 2. Django also required SQLite v3.37+ where Flask/SQLAlchemy ran on our older version, so its larger feature set comes with more stringent dependencies.