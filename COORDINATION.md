# Shared project board

Run from the target Git repository. Set B to the absolute path of board.py in the
installed skill folder or this checkout. IDs are unique across all teams in that
checkout. Use one independent task per candidate branch.

    python3 "$B" add shop --owner builder --file shop.py --note "Handle duplicate receipts"
    python3 "$B" link shop --edge resolves bug-17
    python3 "$B" add integration --owner integrator --dep shop
    python3 "$B" start shop --worktree
    python3 "$B" status --watch

Stop watching with Ctrl+C. Send the printed directory to the worker. Use a clean
local commit as the starting point. Worktrees share Git metadata and permissions,
so they separate edits but are not security sandboxes. Skip --worktree for serial work.
Only create branches or commits within the user's permission. Never publish automatically.
From the worker directory, after saving a candidate commit locally:

    python3 "$B" note shop --tokens 800 --note "Candidate ready"
    python3 "$B" check shop -- python3 -B -m unittest
    python3 "$B" history shop
    python3 "$B" graph
    python3 "$B" approve shop --owner reviewer --note "Verified replay and exact balance cases"

Use a trusted project-specific test command. Check records its arguments locally,
so omit secrets. A failure or reject returns exit 1. Start again in the existing
directory, change the approach and retest. Three attempts maximum. Approve only
after actual independent review. The board checks names and clean Git revisions,
not identity or test quality. Review and integrate each accepted branch manually,
then check the combined revision. Dependencies do not merge code.

Resume with status and history after a restart. Notes, estimated token increments
and graph edges persist in the common Git directory in team-board.db. No automatic
background agents, session restart, billing telemetry or automatic merge.
