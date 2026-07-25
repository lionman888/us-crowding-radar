## What changed

## Why

## Verification

- [ ] `python3 -m unittest discover -s tests -v`
- [ ] `node --check us_crowding_radar/web/app.js`
- [ ] `python3 scripts/release_check.py`

## Data and safety impact

- [ ] No credential, runtime data, cache, scan history, or private payload is included.
- [ ] External response changes include a redacted fixture and contract test.
- [ ] Scoring changes update `docs/SCORING.md` and the scoring version.
