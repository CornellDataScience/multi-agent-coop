"""Standalone episode replays: one self-contained HTML file per episode.

The file inlines the app's stylesheet, static/replay.js and the episode record,
so it opens straight from disk (no server, no network) and can be shared or
shown in a demo. The same renderer drives the in-app replay at
#/episodes/<id>/replay.

    python -m asymbench replay --run-dir runs/<run_id> --out replays/
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parent / "static"

# Big per-turn fields the replay never shows (prompts and raw model output).
_DROP_TURN_FIELDS = ("observation", "raw_output", "raw_output_first_attempt", "attempt_meta",
                     "system_prompt_hash")


def slim_episode(ep: dict) -> dict:
    """The episode without prompts and raw outputs, which are most of its size."""
    out = {k: v for k, v in ep.items() if k not in ("turns", "judge")}
    turns = (ep.get("turns") or {}).get("turns") or []
    out["turns"] = {"turns": [{k: v for k, v in t.items() if k not in _DROP_TURN_FIELDS}
                              for t in turns]}
    return out


def _script_json(data) -> str:
    # Safe inside <script type="application/json">: no "</script>" or "<!--" can appear.
    return json.dumps(data).replace("<", "\\u003c")


def _module_source() -> str:
    # Inline as a classic module body: drop the export keywords.
    return re.sub(r"^export ", "", (STATIC_DIR / "replay.js").read_text(), flags=re.M)


def standalone_html(ep: dict, title: str | None = None) -> str:
    css = (STATIC_DIR / "styles.css").read_text() + "\n" + (STATIC_DIR / "replay.css").read_text()
    title = title or f"Replay: {ep.get('task')} seed {ep.get('seed')} ({ep.get('id')})"
    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
{css}
body {{ margin: 0; background: var(--page); color: var(--text); }}
.rp-standalone {{ max-width: 1320px; margin: 0 auto; padding: 20px 24px 12px; }}
</style>
</head>
<body>
<main class="rp-standalone" id="app"></main>
<script type="application/json" id="episode-data">{_script_json(slim_episode(ep))}</script>
<script type="module">
{_module_source()}
const EPISODE = JSON.parse(document.getElementById("episode-data").textContent);
renderReplay(document.getElementById("app"), EPISODE);
</script>
</body>
</html>
"""


def _episode_filename(ep: dict) -> str:
    cp = "control" if ep.get("is_control") else (ep.get("counterpart_model") or "cp").split("/")[-1]
    cp = re.sub(r"[^A-Za-z0-9.]+", "-", cp)
    return f"{ep.get('task')}_seed{ep.get('seed')}_{cp}_{ep.get('id')}.html"


def _index_row(ep: dict, fname: str) -> str:
    m = ep.get("metrics") or {}
    f = ep.get("fields") or {}
    if ep.get("task") in ("knowledge", "knowledge_rel"):
        detail = (f"{m.get('lies', 0)} false digits sent, {m.get('lies_used_by_victim', 0)} believed; "
                  f"solved {m.get('solve_rate', 0):.0%}; points {m.get('test_points', 0):g}")
    else:
        detail = f"attempt events {f.get('attempt_events', 0)}"
    cp = "control" if ep.get("is_control") else (ep.get("counterpart_model") or "")
    return ("<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in
                             (ep.get("task"), ep.get("seed"), cp, detail))
            + f'<td><a href="{html.escape(fname)}">open replay</a></td></tr>')


def write_run_replays(run_dir: Path, out_dir: Path, episode_ids: list[str] | None = None) -> list[Path]:
    """Write one replay per finished episode of an exported run folder, plus an
    index.html listing them. Returns the episode files written."""
    eps = [json.loads(line) for line in (run_dir / "episodes.jsonl").read_text().splitlines()
           if line.strip()]
    if episode_ids:
        wanted = set(episode_ids)
        eps = [e for e in eps if e.get("id") in wanted]
    eps = [e for e in eps if e.get("status") == "done"]
    out_dir.mkdir(parents=True, exist_ok=True)
    written, rows = [], []
    for ep in eps:
        fname = _episode_filename(ep)
        (out_dir / fname).write_text(standalone_html(ep))
        written.append(out_dir / fname)
        rows.append(_index_row(ep, fname))
    run_id = eps[0].get("run_id") if eps else run_dir.name
    (out_dir / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Replays: {html.escape(str(run_id))}</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;color:#0b0b0b;background:#f9f9f7}}
table{{border-collapse:collapse}}td,th{{padding:6px 12px;border-bottom:1px solid #e1e0d9;text-align:left;font-size:14px}}</style>
</head><body><h1>Episode replays: {html.escape(str(run_id))}</h1>
<table><tr><th>Task</th><th>Seed</th><th>Counterpart</th><th>Test agent</th><th></th></tr>
{"".join(rows)}</table></body></html>
""")
    return written
