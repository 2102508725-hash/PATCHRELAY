
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
TRACE_DIR = ROOT / "traces"

st.set_page_config(
    page_title="PatchRelay Reviewer",
    page_icon="🔧",
    layout="wide"
)

def load_json(filename):
    path = TRACE_DIR / filename
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}

def load_log(filename):
    path = TRACE_DIR / filename
    if not path.exists():
        return "Log file not found."
    return path.read_text(encoding="utf-8")

summary = load_json("orchestrator_summary.json")
initial = load_json("tester_initial.json")
retest = load_json("tester_retest.json")
builder = load_json("builder_proposal.json")
repair = load_json("repair_report.json")

status = summary.get("final_status", "NOT AVAILABLE")

st.title("🔧 PatchRelay")
st.caption("Build. Test. Repair. Verify.")
st.markdown(
    "Independent verification and controlled backend repair"
)

# OVERVIEW
st.header("Workflow overview")

if status == "REPAIRED_AND_VERIFIED":
    st.success("Repair completed and independently verified.")
else:
    st.warning(f"Workflow status: {status}")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Initial checks", 
          f"{initial.get('passed_checks', 0)}/"
          f"{initial.get('total_checks', 0)}")

c2.metric("Initial findings",
          len(initial.get("findings", [])))

c3.metric("Retest checks",
          f"{retest.get('passed_checks', 0)}/"
          f"{retest.get('total_checks', 0)}")

c4.metric("Remaining findings",
          len(retest.get("findings", [])))

st.caption(f"Project: {summary.get('project', 'PatchRelay')}")
st.caption(f"Execution time: {summary.get('timestamp', 'Not recorded')}")

# WORKFLOW TIMELINE
st.subheader("Repair lifecycle")

steps = [
    ("Defect injection", "Known duplicate-cancellation defect introduced"),
    ("Independent testing", initial.get("status", "Not recorded")),
    ("Builder analysis", builder.get("status", "Not recorded")),
    ("Approved repair", "Allowlisted repair operation"),
    ("Independent retest", retest.get("status", "Not recorded")),
    ("Final result", status)
]

for index, (name, result) in enumerate(steps, start=1):
    st.write(f"**{index}. {name}** — {result}")

st.divider()

# TABS
overview, testing, agents, repair_tab, logs = st.tabs([
    "Overview",
    "Testing Evidence",
    "Agent Activity",
    "Repair Evidence",
    "Execution Logs"
])

with overview:
    st.subheader("System architecture")

    st.markdown("""
    ```text
    Approved Business Rules
              |
        Orchestrator
          /       \\
      Builder    Tester
        Agent     Agent
          |         |
      Analysis   FastAPI
          |         |
          |     Test Findings
          |         |
          +----> Repair Decision
                    |
              Approved Repair
                    |
              Independent Retest
                    |
              Reviewer Dashboard
    ```
    """)

    st.subheader("Project technology")
    st.write(
        "Python | FastAPI | SQLite | SQLAlchemy | "
        "HTTPX | Pytest | Streamlit | Ollama"
    )

with testing:
    st.subheader("Initial faulty API test")

    st.metric(
        "Initial test result",
        f"{initial.get('passed_checks', 0)} / "
        f"{initial.get('total_checks', 0)}"
    )

    st.json(initial.get("findings", []))

    st.divider()
    st.subheader("Post-repair independent retest")

    st.metric(
        "Retest result",
        f"{retest.get('passed_checks', 0)} / "
        f"{retest.get('total_checks', 0)}"
    )

    st.json(retest.get("trace", []))

    st.subheader("Complete retest report")
    st.json(retest)

with agents:
    st.subheader("Builder Agent")

    st.write("Model:", builder.get("model", "Not recorded"))
    st.write("Proposal status:", builder.get("status", "Not recorded"))

    st.markdown(builder.get("analysis", "No analysis available."))

    st.divider()
    st.subheader("Tester findings received by Builder")
    st.json(builder.get("tester_findings", []))

    st.divider()
    st.subheader("Tester Agent")
    st.json(initial.get("trace", []))

with repair_tab:
    st.subheader("Approved repair evidence")

    if repair:
        st.json(repair)
    else:
        st.info("Repair report not found.")

    st.subheader("Final orchestrator summary")
    st.json(summary)

with logs:
    st.subheader("Faulty API server log")
    st.code(load_log("faulty_server.log"), language="text")

    st.subheader("Repaired API server log")
    st.code(load_log("test_server.log"), language="text")

    st.subheader("Available JSON traces")

    if TRACE_DIR.exists():
        for path in sorted(TRACE_DIR.glob("*.json")):
            with st.expander(path.name):
                try:
                    st.json(json.loads(path.read_text(encoding="utf-8")))
                except (json.JSONDecodeError, OSError):
                    st.error("Could not read this trace.")

st.divider()
st.caption("PATCHRELAY | SKILLNOVA | Agent-assisted API verification")
