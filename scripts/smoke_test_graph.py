import sys, json
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from datetime import date, timedelta
from graph.runner import run_turn

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

if __name__ == "__main__":
    thread_id = "demo-thread"
    print("--- Turn 1: diagnostic ---")
    r1 = run_turn(thread_id, "Why were sales low yesterday?", YESTERDAY)
    print(json.dumps(r1, indent=2))

    print("\n--- Turn 2: action (should reuse Turn 1's diagnosis) ---")
    r2 = run_turn(thread_id, "Fix the problem.", YESTERDAY)
    print(json.dumps(r2, indent=2))