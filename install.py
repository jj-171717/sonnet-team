"""Install a project-local Claude Code team without changing global defaults."""
import argparse
from pathlib import Path

ROLES = {
    "low": {
        "scout": "Research the task once: approach, docs, pitfalls, tests, definitions and callers.",
        "inventory": "Map dependencies, versions and relevant configuration.",
        "logs": "Extract the earliest causal error and remove secrets.",
        "coverage": "Find existing tests and identify uncovered requirements.",
        "scope": "Turn the request into observable acceptance checks and exclusions.",
    },
    "medium": {
        "builder": "Implement the smallest change in assigned source files.",
        "tests": "Write deterministic regression tests in assigned test files.",
        "docs": "Update assigned documentation with verified examples.",
        "runner": "Run only the lead-approved local test commands and report exit codes.",
        "compat": "Trace callers for breaking changes and missing migration steps.",
    },
    "high": {
        "debug": "Rank causes, trace the failing path and propose a discriminating check.",
        "review": "Independently inspect the patch against acceptance checks and cite defects.",
        "edge": "Construct counterexamples involving empty inputs, retries and state changes.",
        "performance": "Identify repeated work, estimate scaling and propose a benchmark.",
        "architecture": "Compare two designs against actual project constraints and failure modes.",
    },
}
import json
import hashlib
BASE = Path(__file__).resolve().parent
ROLES['medium']['unity'] = 'Implement scoped Unity changes. Respect serialization, prefab references and lifecycle.'
ROLES['high'].update({
    'mobile':'Check safe areas, input targets, allocations and frame spikes. Identify needed device tests.',
    'gameplay':'Trace first action, feedback, failure recovery and end conditions.',
    'ux':'Trace touch and keyboard flows, accessibility and ambiguous affordances.',
    'art':'Review visual hierarchy, lighting and consistency against supplied references.',
    'economy':'Calculate resource sources, sinks and progression bottlenecks from actual values.',
    'retention':'Identify reasons to return and likely early exits. Mark behavioral predictions as hypotheses.',
    'monetization':'Inspect purchase clarity, free progression and duplicate grants. Never make purchases.',
})
ROLES['xhigh'] = {
    'critic':'Evaluate the player journey independently. Rank three fixes using observable evidence.',
    'critical':'Challenge the design with failure scenarios and check each requirement against the diff.',
}
LIMIT = dict(low=6, medium=14, high=22, xhigh=28)
LIMITS = {name: LIMIT[level] for level,roles in ROLES.items() for name in roles}
SONNET = {
    'planner': 'Define dependencies, constraints, alternatives and falsifiable acceptance checks.',
    'engineer': 'Resolve the hardest implementation issue in assigned files and justify the tradeoff.',
    'auditor': 'Independently challenge the patch with counterexamples and verify the evidence.',
}
LIMITS.update(dict.fromkeys(SONNET,22))
SKILL = (BASE/'workflow.md').read_text(encoding='utf8')

def permissions(name):
    tools = "Read, Grep, Glob"
    if name == "scout":
        tools += ", WebSearch, WebFetch"
    if name in {"engineer", "builder", "tests", "docs"}:
        tools += ", Edit, Write"
    if name == "runner":
        tools += ", Bash"
    return tools

def network_rule(name):
    if name == "scout":
        return "installs. Read public docs only and never put private code or data in a query."
    return "installs and network access."


def agent(name, job, effort):
    return f"""---
name: st-{name}
description: {job}
model: {'sonnet' if name in SONNET else 'claude-haiku-5-5'}
effort: {effort}
maxTurns: {LIMIT[effort]}
tools: {permissions(name)}
---
{job}
Respect the brief and project rules. Never expand scope or delegate. Edit only assigned
files if authorized. Avoid destructive operations, secrets, {network_rule(name)}
Return task ID, status, evidence with paths or exact command results, changed files,
uncertainty and next check. Stop if blocked. Keep the handoff under 180 words.
"""

def files():
    result, roster = {}, []
    for effort, roles in ROLES.items():
        for name, job in roles.items():
            result[f"agents/st-{name}.md"] = agent(name, job, effort)
            roster.append(f"- st-{name} ({effort}) {job}")
    for name,job in SONNET.items():
        result[f"agents/st-{name}.md"] = agent(name, job, "high")
        roster.append(f"- st-{name} (Sonnet high) {job}")
    result["skills/sonnet-team/SKILL.md"] = SKILL + "\n".join(roster) + "\n"
    for script in ('team.py','check.py','board.py','guard.py','brief.py','loop.py','routing.py','spending.py','suite.py'):
        result['skills/sonnet-team/'+script] = (BASE/script).read_text(encoding='utf8')
    return result

def changes(root):
    versions = [json.loads((BASE/name).read_text()) for name in ("legacy.json","v2.json","v3.json","v31.json","v32.json","v321.json","v33.json","v34.json","v341.json","v35.json","v36.json","v37.json","v38.json","v39.json")]
    for rel, body in files().items():
        path = root / rel
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise SystemExit(f"Unsafe destination: {path}")
        if path.exists():
            old = path.read_text(encoding='utf8')
            if old == body:
                continue
            if hashlib.sha256(old.encode()).hexdigest() not in {data.get(rel) for data in versions}:
                raise SystemExit(f"Conflict, no changes made: {path}")
        yield path,body

def install(root, dry):
    pending = list(changes(root))
    for path, body in pending:
        print(path)
        if dry:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            backup = path.with_suffix(path.suffix+'.pre-v4-0-0')
            with backup.open('xb') as copy:
                copy.write(path.read_bytes())
        path.write_text(body,encoding='utf8')

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claude-dir", type=Path, default=Path(".claude"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    install(args.claude_dir, args.dry_run)
