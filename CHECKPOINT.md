# Checkpoint

- Version: 4.0.0 candidate, branch claude/confident-brown-27osf7 (base e927f50, v3.9)
- Commit: the commit that last changed this file (`git log -1 -- CHECKPOINT.md`)
- Tests: `python3 -B -m unittest` 113 passed, `python3 -B check.py --project` clean
- Done: single research stage, strict focus tests, benchmark row and model checks, 3.9 upgrade
- Not proven: no Opus comparison has been run, so parity and the under-50% cost target are unknown
- Known limits: token spend is lead-reported, routing.py --add trusts its input file
- Review: fresh reviewer findings fixed (spaced task names, unverified CSV runs, ledger-enforced research, docs)
- Next: opus-team and astra-team carry the research and proof rules; a real matched Opus benchmark is the open item
