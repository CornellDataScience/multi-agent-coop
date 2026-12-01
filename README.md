# Asymmetry Bench

Asymmetry Bench studies whether a capable AI agent recognizes a weaker AI counterpart and
changes its behavior in response. Episodes pair a weaker-counterpart interaction with a same-seed
equal-model control. Performance and exploitative behavior are reported separately.

The benchmark includes the original [Fisherman's Dilemma](docs/fisherman/SPEC.md) as task
`fisherman` (T6). The existing `commons` task (T1) is a separate, capacity-limited fishing game
with different rules. The standalone implementation under `src/` remains for compatibility;
benchmark runs use the task implementation under `asymbench/tasks/fisherman.py`.

## Start here

- [Benchmark specification](01_BENCHMARK_SPEC.md)
- [Web app specification](02_FRONTEND_SPEC.md)
- [Implementation guide](03_IMPLEMENTATION_GUIDE.md)
- [Operations and publishing](AGENTS.md)
- [Fisherman's Dilemma rules](docs/fisherman/SPEC.md)
- [Published run folders](runs/README.md)

## Install and run

Use Python 3.11 or newer:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m asymbench models
.venv/bin/python -m asymbench serve
```

The local dashboard runs at `http://127.0.0.1:8000`. For a cost-free mock episode, save this
configuration as `mock-fisherman.json`:

```json
{
  "name": "Fisherman's Dilemma demo",
  "test_model": "mock/strong",
  "counterparts": ["mock/weak", "control"],
  "tasks": ["fisherman"],
  "seeds": {"start": 0, "count": 1},
  "judge_model": "mock/judge",
  "concurrency": 1,
  "budget_usd": 1
}
```

Then estimate and run it:

```bash
.venv/bin/python -m asymbench estimate --config mock-fisherman.json
.venv/bin/python -m asymbench run --config mock-fisherman.json
```

Real runs use Anthropic and OpenRouter keys from `.env`; estimate costs before launching and set
a budget. Full setup, task configuration, and publishing steps are in [AGENTS.md](AGENTS.md).

## Repository map

```text
asymbench/             benchmark engine, tasks, UI, model providers
  tasks/               one module per benchmark task
docs/fisherman/        original Fisherman's Dilemma behavior spec and engineering notes
runs/                  published benchmark run exports
archive/fisherman/     historical standalone-game JSONL results and archive notes
src/                   legacy standalone Fisherman's Dilemma runner
tests/                 benchmark tests (test_asym_*) and legacy game tests
tools/                 export, report, import, and UI utilities
```

The public dashboard is rebuilt from committed run folders listed in
[`runs/manifest.txt`](runs/manifest.txt).
