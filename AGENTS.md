# Repository Instructions

- Keep the application local-first. Bind the web server to `127.0.0.1` by default.
- This project is read-only market intelligence. Do not add brokerage, order, wallet, or trade-execution code.
- Never log, echo, or include API keys in reports, fixtures, screenshots, or browser responses.
- The only allowed local Key persistence is `Store.provider_credentials_path`: write atomically, keep mode `600`, and keep the file Git-ignored.
- Keep Clawby calls behind `ClawbyClient` and its explicit interface whitelist.
- Every score must expose its component metrics, source timestamps, coverage, and missing-data notes.
- A verified Clawby Key is required before dashboard scans.
- Run `python3 -m unittest discover -s tests -v` after behavioral changes.
- Distinguish mocked tests from live integration tests in every delivery note.
