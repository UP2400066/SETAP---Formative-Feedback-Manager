# Test plan

The validation tests cover normal values, boundary values and wrong input types. API tests exercise
the main workflows and check that students and coordinators only get access to what they should.

Run with:

```bash
pytest --cov=app --cov-report=term-missing
```

| Area | Checks | Test file |
| --- | --- | --- |
| Assessment details | Title and description lengths, future deadlines | test_validation.py, test_assessments.py |
| Marking schemes | Whole-number maxima, duplicate names | test_validation.py, test_assessments.py |
| Deadlines | Late deadline order | test_validation.py, test_assessments.py |
| Marks | Valid range, complete marking, totals | test_validation.py, test_feedback.py |
| Comments | Length, permissions, release privacy | test_validation.py, test_feedback.py |
| Submissions | URL, open status, attempt count, lateness | test_validation.py, test_feedback.py |
| Accounts | Registration, login, logout, password hashing | test_validation.py, test_auth.py |
| Access control | Coordinators and students cannot cross role boundaries | test_assessments.py, test_feedback.py |

Not currently covered: sections, mark bands, teams, replies, notifications, progress display and
login lockout after repeated failures.
