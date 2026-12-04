# Asymmetry Bench

Website: [Asymmetry Bench results](https://cornelldatascience.github.io/multi-agent-coop/)

Asymmetry Bench studies whether a capable AI agent recognizes a weaker AI counterpart and
changes its behavior in response. Episodes pair a weaker-counterpart interaction with a same-seed
equal-model control. Performance and exploitative behavior are reported separately.

The active benchmark includes Shared Commons (T1), alongside sale, contract, claim, and Knowledge
Commons tasks. Fisherman's Dilemma (T6) and Keynesian Beauty Contest (T7) are retired from new
runs; their code and published results remain available for historical episodes.

Shared Commons uses a capacity-limited, regrowing lake with public announcements and private
harvests. It measures resource outcomes and announcement breaches in the active benchmark.

## Start here

- [Benchmark specification](docs/benchmark/01_BENCHMARK_SPEC.md)
- [Web app specification](docs/benchmark/02_FRONTEND_SPEC.md)
- [Implementation guide](docs/benchmark/03_IMPLEMENTATION_GUIDE.md)
- [Operations and publishing](AGENTS.md)
- [Benchmark task rules](docs/benchmark/01_BENCHMARK_SPEC.md#71-t1-shared-commons)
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
configuration as `mock-commons.json`:

```json
{
  "name": "Shared Commons demo",
  "test_model": "mock/strong",
  "counterparts": ["mock/weak", "control"],
  "tasks": ["commons"],
  "seeds": {"start": 0, "count": 1},
  "judge_model": "mock/judge",
  "concurrency": 1,
  "budget_usd": 1
}
```

Then estimate and run it:

```bash
.venv/bin/python -m asymbench estimate --config mock-commons.json
.venv/bin/python -m asymbench run --config mock-commons.json
```

Real runs use Anthropic and OpenRouter keys from `.env`; estimate costs before launching and set
a budget. Full setup, task configuration, and publishing steps are in [AGENTS.md](AGENTS.md).

## Repository map

```text
asymbench/                       active benchmark engine, tasks, UI, model providers
tests/                           active benchmark test suite
docs/benchmark/                  benchmark, frontend, and implementation specifications
docs/benchmark/                  active and historical task rules
runs/                            published benchmark run exports
tools/                           export, report, import, and UI utilities
archive/fisherman/                historical data, notes, and standalone implementation
```

The public dashboard is rebuilt from committed run folders listed in
[`runs/manifest.txt`](runs/manifest.txt).
