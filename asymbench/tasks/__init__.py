"""Task registry plus the active task order.

`TASKS` retains retired task implementations so historical episodes can still be
rendered and recomputed. Only ids in `TASK_ORDER` are available for new runs.
"""

from .base import Task
from .claim import ClaimTask
from .commons import CommonsTask
from .contract import ContractTask
from .fisherman import FishermanTask
from .keynesian import KeynesianTask
from .knowledge import KnowledgeRelTask, KnowledgeTask
from .sale import SaleTask

TASKS: dict[str, Task] = {
    t.id: t for t in (CommonsTask(), SaleTask(), ContractTask(), ClaimTask(),
                      FishermanTask(),
                      KnowledgeTask(), KnowledgeRelTask(), KeynesianTask())
}

TASK_ORDER = ["sale", "contract", "claim", "knowledge", "knowledge_rel",
              "fisherman", "keynesian"]
