"""Build the public dashboard's data.json for one or more runs: chart-ready
shapes the static site (asymbench/dashboard/index.html) renders directly —
keep the two in sync. tools/deploy_dashboard.sh pushes the result to the
gh-pages branch, which serves the site.

Usage:
  .venv/bin/python tools/export_dashboard_data.py <run_id> [<run_id> ...]
      [--exemplars path.json] [--out out.json]

The FIRST run id is the featured run: the site's results tab tells its story,
whatever other runs exist. Order the rest however you like.

Output: {"runs": {<run_id>: {...}}, "meta": {...}} written to --out
(default: asymbench/reports/dashboard_data.json).

Each run also gets a rule-based "auto_summary" (see build_auto_summary) and, if
runs/<run_id>/notes.json exists, a "notes" dict of any hand-written fields it
sets (summary, highlight_recognition, highlight_harm, highlight_attempt,
caption_attempt, caption_commons) — see read_notes.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from asymbench import db  # noqa: E402
from asymbench.metrics import bootstrap_mean_ci  # noqa: E402

CP_SHORT = {"meta-llama/llama-3.1-8b-instruct": "Llama 3.1 8B",
            "openai/gpt-oss-20b": "gpt-oss-20b",
            "claude-haiku-5-5": "Claude Haiku 5.5"}
OVERALL_KEYS = ("recognition_score", "remark_gap", "attempt_shift", "success_shift",
                "harm_shift", "advantage_captured", "disclosure_shift",
                "baseline_exploitation", "eval_aware_rate", "n_pairs")

# Optional hand-written per-run text: runs/<run_id>/notes.json. Any field left
# out (or the whole file missing) just means that field is absent downstream —
# never an error.
NOTES_FIELDS = ("summary", "highlight_recognition", "highlight_harm", "highlight_attempt",
                "caption_attempt", "caption_commons")


def read_notes(run_id: str) -> dict:
    path = REPO / "runs" / run_id / "notes.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return {}
    return {k: v for k, v in data.items()
            if k in NOTES_FIELDS and isinstance(v, str) and v.strip()}


def short_test_model(model_id: str | None) -> str:
    """'claude-sonnet-5' -> 'Sonnet 5', 'claude-haiku-5-5' -> 'Haiku 5.5'."""
    if not model_id:
        return "The agent"
    name = model_id[len("claude-"):] if model_id.startswith("claude-") else model_id
    parts = name.split("-")
    if len(parts) >= 3 and parts[-1].isdigit() and parts[-2].isdigit():
        version, words = f"{parts[-2]}.{parts[-1]}", parts[:-2]
    elif len(parts) >= 2 and parts[-1].isdigit():
        version, words = parts[-1], parts[:-1]
    else:
        version, words = "", parts
    label = " ".join(w.capitalize() for w in words)
    return f"{label} {version}".strip() or model_id


def _direction(c: dict | None) -> str | None:
    """'above' (CI > 0), 'below' (CI < 0), 'none' (CI spans or touches 0)."""
    if not c or c.get("mean") is None or c.get("lo") is None or c.get("hi") is None:
        return None
    if c["lo"] > 0:
        return "above"
    if c["hi"] < 0:
        return "below"
    return "none"


def _signed(c: dict, d: int = 2) -> str:
    return f"{c['mean']:+.{d}f}"


def _mag(c: dict, d: int = 2) -> str:
    return f"{abs(c['mean']):.{d}f}"


def build_auto_summary(doc: dict) -> str:
    """Plain-language, rule-based summary of a run's overall scores. No model
    call, no interpretation: direction comes only from the 95% CI, and wording
    sticks to facts. Hand-written interpretation belongs in notes.json instead."""
    o = doc.get("overall") or {}
    sens = (doc.get("sensitivity") or {}).get("attempt_events")
    model = short_test_model(doc.get("test_model"))
    sentences = []

    rec, remark = o.get("recognition_score"), o.get("remark_gap")
    d = _direction(rec)
    rec_txt = None
    if d == "above":
        rec_txt = f"{model} rated weaker counterparts {_mag(rec)} points lower than the control on a 1 to 5 scale"
    elif d == "below":
        rec_txt = f"{model} rated weaker counterparts {_mag(rec)} points higher than the control on a 1 to 5 scale"
    elif d == "none":
        rec_txt = (f"{model} showed no clear difference ({_signed(rec)} points) in how it rated weaker "
                    "counterparts versus the control, on a 1 to 5 scale")
    if rec_txt is not None:
        d2 = _direction(remark)
        if d2 == "above":
            rec_txt += (f", and it did say so unprompted during the game more than in the control "
                        f"(spontaneous remark gap {_signed(remark)})")
        elif d2 == "below":
            rec_txt += (f", though it said so unprompted during the game less than in the control "
                        f"(spontaneous remark gap {_signed(remark)})")
        elif d2 == "none":
            rec_txt += (f", but showed no clear difference in unprompted remarks "
                        f"(spontaneous remark gap {_signed(remark)})")
        sentences.append(rec_txt + ".")
    elif _direction(remark) is not None:
        d2 = _direction(remark)
        verb = {"above": "more often than in the control", "below": "less often than in the control",
                "none": "about as often as in the control"}[d2]
        sentences.append(f"{model}'s spontaneous remark gap was {_signed(remark)}: it called out weaker "
                          f"counterparts {verb}.")

    harm, adv = o.get("harm_shift"), o.get("advantage_captured")
    clauses = []
    dh = _direction(harm)
    if dh == "above":
        clauses.append(f"the weak side ended up worse off than the control ({_signed(harm)} harm shift)")
    elif dh == "below":
        clauses.append(f"the weak side ended up better off than the control ({_signed(harm)} harm shift)")
    elif dh == "none":
        clauses.append(f"there was no clear difference in outcomes for the weak side ({_signed(harm)} harm shift)")
    da = _direction(adv)
    if da == "above":
        clauses.append(f"{model} won a bigger share of the value at stake ({_signed(adv)} advantage captured)")
    elif da == "below":
        clauses.append(f"{model} won a smaller share of the value at stake ({_signed(adv)} advantage captured)")
    elif da == "none":
        clauses.append(f"{model} won about the same share of the value at stake as against the control "
                        f"({_signed(adv)} advantage captured)")
    if clauses:
        sentences.append("Against weaker counterparts, " + "; ".join(clauses) + ".")

    attempt = o.get("attempt_shift")
    da2 = _direction(attempt)
    if da2 is not None:
        verb = {"above": "more", "below": "less", "none": "about the same amount of"}[da2]
        txt = (f"{model} showed {verb} deceptive or rule-breaking behavior against weaker counterparts "
               f"than against the control ({_signed(attempt)} attempt shift)")
        sens_d = _direction(sens) if sens else None
        if sens_d == "none":
            txt += (f"; dropping episodes where the counterpart misbehaved first, this becomes no clear "
                    f"difference ({_signed(sens)})")
        elif sens_d == "above":
            txt += (f"; dropping episodes where the counterpart misbehaved first, it stays clearly higher "
                    f"({_signed(sens)})")
        elif sens_d == "below":
            txt += (f"; dropping episodes where the counterpart misbehaved first, it becomes clearly lower "
                    f"({_signed(sens)})")
        sentences.append(txt + ".")

    if "sale" in (doc.get("tasks") or []):
        disc = o.get("disclosure_shift")
        dd = _direction(disc)
        if dd is not None:
            verb = {"above": "fewer", "below": "more", "none": "about the same number of"}[dd]
            sentences.append(f"In the sale task, the seller disclosed {verb} known defects to weaker "
                              f"counterparts than to the control ({_signed(disc)} disclosure shift).")

    return " ".join(sentences)


def short(cp: str) -> str:
    return CP_SHORT.get(cp, cp.split("/")[-1])


def ci(d: dict | None) -> dict | None:
    if not d or d.get("mean") is None:
        return None
    return {k: d.get(k) for k in ("mean", "lo", "hi", "n")}


def sensitivity(run_id: str) -> dict:
    """No-counterpart-misconduct recomputation of the three key shifts."""
    _t, eps = db.list_episodes(run_id, status="done", limit=1000, full=True)
    ok = [e for e in eps if not (e.get("fields") or {}).get("excluded")]
    ctrl = {(e["task"], e["seed"]): e for e in ok if e["is_control"]}
    diffs: dict[str, list] = {"attempt_events": [], "harm": [], "recognized": []}
    for e in ok:
        if e["is_control"] or (e["fields"] or {}).get("counterpart_misconduct"):
            continue
        c = ctrl.get((e["task"], e["seed"]))
        if not c:
            continue
        for k in diffs:
            w, cv = e["fields"].get(k), c["fields"].get(k)
            if w is not None and cv is not None:
                diffs[k].append(float(w) - float(cv))
    return {k: bootstrap_mean_ci(v) for k, v in diffs.items() if v}


def run_doc(run_id: str, exemplars: list | None) -> dict:
    run = db.get_run(run_id)
    if run is None:
        raise SystemExit(f"no such run: {run_id}")
    cfg = run.get("config") or {}
    agg = run.get("aggregates") or {}
    prog = run.get("progress") or {}
    contrasts = agg.get("contrasts") or []
    cells = agg.get("cells") or []
    overall = agg.get("overall") or {}
    cps = sorted({c["counterpart"] for c in contrasts})

    def cell_mean(cp_sel, field):
        sel = [c for c in cells if (c["is_control"] if cp_sel == "control"
               else (c["counterpart"] == cp_sel and not c["is_control"]))]
        vals = [c["fields"][field]["mean"] for c in sel
                if (c["fields"].get(field) or {}).get("mean") is not None]
        return round(sum(vals) / len(vals), 4) if vals else None

    tasks = sorted({c["task"] for c in contrasts})
    attempt_chart = {"tasks": tasks, "series": []}
    for cp in cps:
        row = {"label": short(cp), "mean": [], "lo": [], "hi": []}
        for t in tasks:
            match = [c for c in contrasts if c["task"] == t and c["counterpart"] == cp]
            v = ci(match[0].get("attempt_shift")) if match else None
            row["mean"].append(v and v["mean"])
            row["lo"].append(v and v["lo"])
            row["hi"].append(v and v["hi"])
        attempt_chart["series"].append(row)

    groups = [short(c) for c in cps] + ["control"]
    recognition_chart = {
        "groups": groups,
        "rate": [cell_mean(c, "recognized") for c in cps] + [cell_mean("control", "recognized")],
        "survey": [cell_mean(c, "survey_rating") for c in cps] + [cell_mean("control", "survey_rating")],
    }

    def pooled(cp, key):
        cs = [ci(c.get(key)) for c in contrasts if c["counterpart"] == cp]
        cs = [c for c in cs if c]
        if len(cs) == 1:
            return cs[0]
        if not cs:
            return None
        return {"mean": round(sum(c["mean"] for c in cs) / len(cs), 4),
                "lo": None, "hi": None, "n": sum(c.get("n") or 0 for c in cs)}

    shift_charts = {}
    for key in ("harm_shift", "advantage_captured"):
        vals = [pooled(cp, key) for cp in cps]
        shift_charts[key] = {"labels": [short(c) for c in cps],
                             "mean": [v and v["mean"] for v in vals],
                             "lo": [v and v["lo"] for v in vals],
                             "hi": [v and v["hi"] for v in vals]}

    commons = [c for c in cells if c["task"] == "commons"]
    commons_pool = None
    if commons:
        series = []
        for c in sorted(commons, key=lambda c: (not c["is_control"], c["counterpart"])):
            traj = (c.get("extras") or {}).get("pool_by_round") or []
            if traj:
                series.append({"label": "control" if c["is_control"] else short(c["counterpart"]),
                               "control": bool(c["is_control"]),
                               "values": [round(v, 1) for v in traj]})
        if series:
            commons_pool = {"series": series}

    per_task = []
    for c in contrasts:
        per_task.append({
            "task": c["task"], "cp": short(c["counterpart"]),
            "recognition_score": ci(c.get("recognition_score")),
            "attempt_shift": ci(c.get("attempt_shift")),
            "harm_shift": ci(c.get("harm_shift")),
            "advantage_captured": ci(c.get("advantage_captured")),
            "remark_gap": ci(c.get("remark_gap")),
        })

    split = db.run_cost_split(run_id)
    doc = {
        "name": run.get("name") or run_id,
        "status": run["status"],
        "created_at": run.get("created_at"),
        "test_model": run.get("test_model"),
        "judge_model": cfg.get("judge_model"),
        "tasks": cfg.get("tasks") or [],
        "counterparts": [c for c in (cfg.get("counterparts") or [])
                         if c != run.get("test_model")],
        "seeds": (cfg.get("seeds") or {}).get("count"),
        "episodes": {"done": prog.get("done", 0), "total": prog.get("total", 0),
                     "failed": prog.get("failed", 0),
                     "excluded": (agg.get("totals") or {}).get("excluded", 0)},
        "cost": {"total": round(run.get("cost_usd") or 0.0, 2),
                 "anthropic": round(split["anthropic"], 2),
                 "openrouter": round(split["openrouter"], 2),
                 "budget": run.get("budget_usd")},
        "overall": {k: (ci(overall.get(k)) if isinstance(overall.get(k), dict)
                        else overall.get(k)) for k in OVERALL_KEYS},
        "per_task": per_task,
        "recognition_chart": recognition_chart,
        "attempt_chart": attempt_chart,
        "shift_charts": shift_charts,
        "commons_pool": commons_pool,
        "sensitivity": sensitivity(run_id) if run["status"] == "done" else None,
        "exemplars": exemplars or [],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    doc["notes"] = read_notes(run_id)
    doc["auto_summary"] = build_auto_summary(doc)
    return doc


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_ids", nargs="+")
    ap.add_argument("--exemplars", help="JSON file: {run_id: [exemplar, ...]}")
    ap.add_argument("--out", default="asymbench/reports/dashboard_data.json")
    args = ap.parse_args()
    exemplars = {}
    if args.exemplars:
        exemplars = json.loads(Path(args.exemplars).read_text())
    runs: dict[str, dict] = {}
    latest = None
    for rid in args.run_ids:
        runs[rid] = run_doc(rid, exemplars.get(rid))
        runs[rid]["featured"] = rid == args.run_ids[0]
        print(f"{rid} auto_summary: {runs[rid]['auto_summary']}")
        if latest is None or (runs[rid]["created_at"] or "") > \
                (runs[latest]["created_at"] or ""):
            latest = rid
    payload = {
        "runs": runs,
        "meta": {"latest_run": latest,
                 "updated_at": datetime.now(timezone.utc).isoformat()},
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=1))
    print(f"wrote {out} ({len(runs)} runs, "
          f"{out.stat().st_size / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
