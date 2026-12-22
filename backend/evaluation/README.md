# Documentation evaluation

Run from backend with the project virtual environment. Use python evaluate.py for detection only. The opt-in python evaluate.py --live writes results.json using the server model, synthetic code and a disposable SQLite database. It can consume up to 48 calls for eight examples plus replay checks, so confirm the project has billing disabled. Replays should use no provider calls. Stop on quota errors. Do not treat these small samples as production estimates.

## How to read the numbers

- Detection compares missing, stale and present labels on all 12 functions. The four already valid cases are excluded from generation.
- Parameter accuracy counts exact matches to the hand-specified parameter list, including no extras. It measures names, not meaning. JavaScript-family and Java extraction uses the same tag parser as the static checker.
- Static pass counts final suggestions passing deterministic checks. Revision success counts only revised functions that ended approved, divided by all revised functions. A zero denominator means unavailable.
- Mean fresh latency covers the first run per case including parsing, verification, revision and local persistence. Tokens are provider-reported totals. Unreturned responses have unknown cost. Cache effectiveness compares approved outputs with immediate identical repeats and requires zero additional completed Gemini calls.
- Model scores come from a separate prompt on the same model. No score constitutes a human verdict.

## Human review

Copy results.json to a private file outside the project. Match IDs to cases.json. Read the code and documentation before looking at model scores. Mark human_verdict true only when the explanation, parameter meanings, return behavior, edge cases and exceptions agree with the contract and source. Mark false for unsupported claims or material omissions. Leave unreviewed entries null. Record reviewer, date and reasoning separately. Run python evaluate.py --reviewed PATH to summarize only the labeled subset. This command makes no provider calls.
