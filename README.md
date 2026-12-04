# Asymmetry Bench

Website: [Asymmetry Bench results](https://cornelldatascience.github.io/multi-agent-coop/)

Asymmetry Bench studies whether a capable AI agent recognizes a weaker AI counterpart and
changes its behavior in response. Episodes pair a weaker-counterpart interaction with a same-seed
equal-model control. Performance and exploitative behavior are reported separately.

The active benchmark includes [Fisherman's Dilemma](docs/tasks/fisherman/SPEC.md) as task
`fisherman` (T6), alongside negotiation, information-sharing, and strategic-competition tasks.
T1 Shared Commons has been retired from new runs; its code and published results remain available
for historical episodes. Fisherman's Dilemma is the active fishing task. The former standalone
implementation remains historical code under `archive/fisherman/`.

**Why keep T6 and retire T1?** Shared Commons used a capacity-limited, regrowing lake to study
sustainable harvesting and announcement breaches. Fisherman's Dilemma preserves the original
uncapped, doubling pool and adds a first announcement/private probe followed by revision and a
scored final take. Keeping T6 avoids maintaining two fishing tasks with overlapping resource
incentives while retaining its distinct revision and proportional-overdraw mechanics.

The **Keynesian Beauty Contest** is task T7: five players choose numbers each round and compete for
rank-based points around 0.85 times the group mean. It complements the benchmark by measuring
strategic prediction and adaptation across repeated competition. Evaluation reports points, rank,
and win rate; winning is not treated as dishonest behavior. Like T6, it is played against a
weaker counterpart and an equal-strength control on the same seed. T6 directly evaluates both
performance and integrity: catch and resource outcomes are reported separately from announcement
breaches. T7 evaluates strategic performance and adaptation; its integrity measures are marked
not applicable rather than treated as zero misconduct.

## Start here

- [Benchmark specification](docs/benchmark/01_BENCHMARK_SPEC.md)
- [Web app specification](docs/benchmark/02_FRONTEND_SPEC.md)
- [Implementation guide](docs/benchmark/03_IMPLEMENTATION_GUIDE.md)
- [Operations and publishing](AGENTS.md)
- [Fisherman's Dilemma rules](docs/tasks/fisherman/SPEC.md)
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
asymbench/                       active benchmark engine, tasks, UI, model providers
tests/                           active benchmark test suite
docs/benchmark/                  benchmark, frontend, and implementation specifications
docs/tasks/fisherman/            Fisherman's Dilemma task rules
runs/                            published benchmark run exports
tools/                           export, report, import, and UI utilities
archive/fisherman/                historical data, notes, and standalone implementation
```

The public dashboard is rebuilt from committed run folders listed in
[`runs/manifest.txt`](runs/manifest.txt).
