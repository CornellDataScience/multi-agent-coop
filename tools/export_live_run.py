"""Export a (possibly still-running) run folder with aggregates computed from
its done episodes, so partial results can be published to the team site while
the run progresses. Usage: python tools/export_live_run.py <run_id>"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from asymbench import db
from asymbench.export import write_run_files
from asymbench.metrics import aggregate_episodes

run_id = sys.argv[1]
write_run_files(run_id)

_total, eps = db.list_episodes(run_id, status="done", limit=10**9, full=True)
agg = aggregate_episodes(eps)
out = Path("runs") / run_id / "aggregates.json"
out.write_text(json.dumps(agg, indent=1))

run = db.get_run(run_id)
prog = run.get("progress") or {}
print(f"{run_id}: {run['status']}, exported {len(eps)} done episodes "
      f"of {prog.get('total', '?')}")
