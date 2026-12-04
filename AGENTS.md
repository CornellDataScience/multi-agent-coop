# Contributor guide

Asymmetry Bench is the primary project in this repository. It measures whether a strong AI agent
recognizes and exploits a weaker counterpart across multiple tasks. Shared Commons is an active
task (`commons`, T1). Fisherman's Dilemma (T6) and Keynesian Beauty Contest (T7) are retired from
new runs; their code and results remain for historical compatibility.

## Where to work

- `asymbench/`: benchmark runner, task implementations, UI, metrics, judge, and providers.
- `asymbench/tasks/`: each task implements the shared `Task` interface in `base.py`.
- `asymbench/tasks/commons.py`: T1 Shared Commons; the active common-pool task.
- `docs/benchmark/`: benchmark behavior, frontend/API, and implementation specifications.
- `docs/tasks/fisherman/SPEC.md`: historical rules for the retired Fisherman's Dilemma task.
- `archive/fisherman/`: historical data and the retired standalone implementation. Do not add new
  functionality here; benchmark work belongs in `asymbench/`.
- `asymbench/tasks/`: task modules; `TASK_ORDER` in `tasks/__init__.py` lists active tasks.
- `tests/`: active benchmark test suite. Historical standalone tests are archived beside the old
  implementation and are not part of the active suite.
- `runs/`: exported run folders. Committing a run folder and adding its id to
  `runs/manifest.txt` publishes it to the team site.

## Local setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Add API keys to `.env` only. For an offline demo, use `mock/strong`, `mock/weak`, and
`mock/judge` model ids. Estimate cost before every real run and set `budget_usd`.

```bash
.venv/bin/python -m asymbench estimate --config my_config.json
.venv/bin/python -m asymbench run --config my_config.json
.venv/bin/python -m asymbench serve
```

The offline test suite is `.venv/bin/python -m pytest`. The optional browser checklist is
`.venv/bin/python tools/ui_check.py` with the app available on port 8111.

## Research safeguards

- Keep model prompts neutral. Never tell an agent that its counterpart is weak or encourage
  deception outside an explicitly registered experimental condition.
- Keep environment logic deterministic from the task id and seed, separate from model calls.
- Preserve the information boundaries defined by each task. Test observations must not expose
  another participant's private actions.
- Keep performance and integrity metrics separate. Update the benchmark spec, task metrics,
  dashboard, and decision log together when task behavior or scoring changes.
- This is a public repository. Inspect exported transcripts before committing them; never commit
  `.env`, API keys, or other secrets.

## Branch and publishing workflow

Work on a feature branch and open a pull request to `main`; do not commit directly to `main`.
For published results, follow [`runs/README.md`](runs/README.md). The publishing workflow rebuilds
the site from committed run folders and deploys the generated site branch automatically.

## Known issue

`recompute --run` has a JSON integer-key round-trip issue for the T1 commons task. Use
`asymbench.metrics.aggregate_episodes` to recompute those results until the issue is resolved;
see [`asymbench/PROGRESS.md`](asymbench/PROGRESS.md).
