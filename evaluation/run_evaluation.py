import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRACE_DIR = ROOT / "traces"

def load_report(filename):
    path = TRACE_DIR / filename
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None

initial = load_report("tester_initial.json")
retest = load_report("tester_retest.json")
summary = load_report("orchestrator_summary.json")

print("\n========== PATCHRELAY EVALUATION ==========")

if initial:
    print("\nInitial faulty API:")
    print("Status:", initial.get("status"))
    print(
        "Checks:",
        initial.get("passed_checks"),
        "/",
        initial.get("total_checks")
    )
    print("Findings:", len(initial.get("findings", [])))
else:
    print("\nInitial tester report not found.")

if retest:
    print("\nAfter repair:")
    print("Status:", retest.get("status"))
    print(
        "Checks:",
        retest.get("passed_checks"),
        "/",
        retest.get("total_checks")
    )
    print("Remaining findings:", len(retest.get("findings", [])))
else:
    print("\nRetest report not found under tester_retest.json.")
    print("Check the trace explorer for the actual retest filename.")

if summary:
    print("\nFinal workflow status:", summary.get("final_status"))

print("\n===========================================")