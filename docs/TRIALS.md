# Trial log

Add an entry whenever a tool or approach is actually tried. Short entries are fine, but include what
was tried, what went wrong or worked, and what was decided afterwards.

## How to capture evidence

- Commit link: on GitHub open the commit and copy the URL.
- Pull request or issue link: copy the URL.
- CI run: Actions tab, open the run, copy the URL. Keep a failed run too if you fixed it.
- Screenshots: terminal output of `pytest --cov=app` and of a Postgres table (psql `\dt` and `\d assessment`).
- Save screenshots in `docs/evidence/` and commit them.

## Entry template (copy for each trial)

### Trial N: [tool or question]
- Date and person: [  ]
- What happened: [what was tried and the result]
- Evidence: [commit, PR, run or screenshot]
- Decision: [what we kept or changed and why]

## Suggested trials

1. **Flask JSON API and JavaScript front end.** Run `python run.py`, open the page, register, log in, create an assessment. Compare with how you think Django would handle the same login and roles.
2. **PostgreSQL vs SQLite.** Start the database with `docker compose up -d`, set `DATABASE_URL`, run the app, and inspect the tables. Note anything that differs.
3. **pytest and coverage.** Run `pytest --cov=app --cov-report=term-missing`. Break a rule on purpose (for example change the mark maximum check), see which tests fail, then fix it.
4. **GitHub Actions.** Push a branch, open a pull request, and watch the CI run. Record the run link, and any failure you had to fix.
5. **Code quality with ruff.** Run `ruff check .`, introduce a deliberate lint error, see it fail in CI, then fix it.
6. **Front end approach (optional).** Try one small alternative, for example a Bootstrap-styled form, and note whether it was worth adding.
