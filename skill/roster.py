"""Native worker definitions and offline installation checks."""
import argparse
import json
import os
from collections import Counter
from pathlib import Path

TEAM = 'sonnet'
VERSION = '4.10.8'
WORKER_MODEL = 'claude-haiku-5-5'
PREFIX = 'st-'
WRITERS = {'engineer','builder','tests','unity','docs'}
RUNTIME = ('preflight.py','host.py','browser_probe.py','rendercheck.py','frame_sample.js','meter.py','principal.py','webcheck.py','proof.py','lessons.py','replay.py','team.py','assignments.py','allowance.py','check.py','board.py','hub.py','COORDINATION.md','guard.py','brief.py','packets.py','loop.py',
           'routing.py','spending.py','suite.py','roster.py','research.py',
           'rematch.py','playtest.html','WEB-GAMES.md','RUNBOOK.md','RESEARCH.md')

ROLES = {
    "low": {
        "scout": "Research the task first. Compare plausible solutions, cite sources, recommend one and independently predict a deterministic edge case with its expected result before edits.",
        "inventory": "Map dependencies, versions and relevant configuration.",
        "logs": "Extract the earliest causal error and remove secrets.",
        "coverage": "Find existing tests and identify uncovered requirements.",
        "scope": "Turn the request into observable acceptance checks and exclusions.",
    },
    "medium": {
        "builder": "Implement the smallest change in assigned source files.",
        "tests": "Write deterministic regression tests in assigned test files.",
        "docs": "Update assigned documentation with verified examples.",
        "runner": "Run only lead-approved local checks. Report exact exits and replay evidence. Separate live play from source inspection.",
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
ROLES['medium']['unity'] = 'Implement scoped Unity changes. Respect serialization, prefab references and lifecycle.'
ROLES['high'].update({
    'planner':'Map dependencies, constraints and acceptance checks. Return only decisions the lead must make.',
    'auditor':'Audit evidence provenance, hidden side effects, money and data integrity. Do not duplicate the requirements review.',
    'mobile':'Check safe areas, input targets, allocations and frame spikes. Identify needed device tests.',
    'gameplay':'Trace first action, feedback, failure recovery and end conditions.',
    'ux':'Trace touch and keyboard flows, accessibility and ambiguous affordances.',
    'art':'Review visual hierarchy, lighting and consistency against supplied references.',
    'economy':'Calculate resource sources, sinks and progression bottlenecks from actual values.',
    'retention':'Identify reasons to return and likely early exits. Mark behavioral predictions as hypotheses.',
    'monetization':'Inspect purchase clarity, free progression and duplicate grants. Never make purchases.',
})
ROLES['xhigh'] = {
    'engineer':'Implement the hardest scoped change. For web games own the playable code under the lead’s brief.',
    'critic':'Evaluate player experience from observed play. Rank only evidenced issues.',
    'critical':'Independently test the strongest counterexample against the evidence. Identify the weakest user-visible moment, unfinished details and one high-impact fix with a replay. Map requirements to checks. Flag missing evidence. Do not invent defects.',
}
LIMIT = dict(low=6, medium=14, high=22, xhigh=28)
JOBS = {name:(level,job) for level,roles in ROLES.items() for name,job in roles.items()}
LIMITS = {name:LIMIT[level] for name,(level,job) in JOBS.items()}
LIMITS['engineer'] = 22


DIVISIONS = {
    'research': 'scout inventory logs scope',
    'creative': 'art ux gameplay retention',
    'engineering': 'builder engineer unity docs',
    'analysis': 'debug architecture planner mobile economy monetization performance compat',
    'testing': 'tests runner review critical auditor critic edge coverage',
}
DIVISION = {role:group for group,roles in DIVISIONS.items() for role in roles.split()}


def profile(name):
    effort,job = JOBS[name]
    return dict(role=name,division=DIVISION[name],agent=PREFIX+name,model=WORKER_MODEL,effort=effort,
                write=name in WRITERS,max_turns=LIMITS[name],brief=job)


def filename(name):
    return PREFIX+name+'.md'


def handoff(job):
    scope = 'Edit only assigned files.' if job['write'] else 'Do not edit project files.'
    network = ('Use only public sources. Never send private code, queries or data.' if job['role']=='scout'
               else 'Avoid network access.')
    if job['role']=='critical':
        return f"""{job['brief']}
Start fresh. For browser work open both desktop and phone images with Read. Inspect the
current diff, tests and required features. Flag unread files or deferred findings.
No delegation, edits, network, secrets or publication. Follow project rules.
Ignore the author's verdict. Check one independent edge case. Inspect only relevant
source sections. Skip bundled libraries and old transcripts. Stop after {job['max_turns']} turns.
For pinned review return only JSON with exactly task, run_id, author, revision,
suite, decision (approve or repair) and evidence. Copy binding fields from the
brief. Return plain JSON without fences. Use repair for missing checks or open defects. Keep evidence under
180 words with file locations, observed impact and replay steps.
"""
    return f"""{job['brief']}
{network}
Start fresh. {scope} Follow project rules. Never delegate, publish, spend, install
or access secrets. Use only approved tools and local checks. Stop if blocked.
Return the task ID, status, changed paths, evidence with exact check results,
uncertainty and next check in under 180 words. Stop after {job['max_turns']} turns.
"""


def tools(job):
    if job['write']:
        return 'Read, Grep, Glob, Edit, Write'
    if job['role']=='scout':
        return 'Read, Grep, Glob, WebSearch, WebFetch'
    if job['role']=='runner':
        return 'Read, Grep, Glob, Bash'
    return 'Read, Grep, Glob'


def claude(job):
    return f"""---
name: {job['agent']}
description: {job['brief']}
model: {job['model']}
effort: {job['effort']}
maxTurns: {job['max_turns']}
tools: {tools(job)}
---
{handoff(job)}"""


def definitions():
    return {filename(name):claude(profile(name)) for name in JOBS}


def check_override():
    force = os.getenv('CLAUDE_CODE_SUBAGENT_MODEL_FORCE','').strip().lower()
    if force in ('','0','false','no','off'):
        return
    forced = os.getenv('CLAUDE_CODE_SUBAGENT_MODEL','').strip().lower()
    if forced=='haiku':
        forced = os.getenv('ANTHROPIC_DEFAULT_HAIKU_MODEL',WORKER_MODEL).strip().lower()
    if forced!=WORKER_MODEL:
        raise ValueError('Forced worker model can bypass the Haiku-only policy')


def check_workers(waves):
    if not waves:
        return
    check_override()
    names = {role for wave in waves for role in wave}
    if any(profile(role)['model']!=WORKER_MODEL for role in names):
        raise ValueError('Only Haiku workers are allowed')
    # In a deployed skill, check the exact files the host will load before booking.
    folder = Path(__file__).resolve().parent
    if folder.parent.name=='skills' and folder.name=='sonnet-team':
        issues = audit(folder.parents[1]/'agents',names)
        if issues:
            raise ValueError('Check worker definitions: '+', '.join(issues))


def counts(waves):
    return dict(Counter(profile(name)['model'] for wave in waves for name in wave))


def audit(root,names=None):
    issues = []
    for role in sorted(JOBS if names is None else names):
        name,expected = filename(role),claude(profile(role))
        path = root/name
        try:
            if path.is_symlink() or path.read_text(encoding='utf8')!=expected:
                issues.append(name)
        except (OSError,UnicodeError):
            issues.append(name)
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['verify'])
    parser.add_argument('agents',type=Path)
    problems = audit(parser.parse_args().agents)
    print(json.dumps(dict(team=TEAM,version=VERSION,checked=len(JOBS),mismatches=problems)))
    raise SystemExit(int(bool(problems)))


if __name__=='__main__':
    main()
