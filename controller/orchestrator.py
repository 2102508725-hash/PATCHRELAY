
import json
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

import httpx

from agents.tester import TesterAgent
from agents.builder import BuilderAgent

ROOT = Path(__file__).resolve().parent.parent
BACKEND_FILE = ROOT / "backend" / "main.py"
TRACE_DIR = ROOT / "traces"
TRACE_DIR.mkdir(exist_ok=True)

PORT = 8001
BASE_URL = f"http://127.0.0.1:{PORT}"


class PatchRelayOrchestrator:

    def save_trace(self, filename, data):
        path = TRACE_DIR / filename
        path.write_text(json.dumps(data, indent=2, default=str))

    def start_server(self):
        log_file = open(TRACE_DIR / "test_server.log", "w")

        process = subprocess.Popen(
            [
                sys.executable, "-m", "uvicorn",
                "backend.main:app",
                "--host", "127.0.0.1",
                "--port", str(PORT)
            ],
            cwd=str(ROOT),
            stdout=log_file,
            stderr=subprocess.STDOUT
        )

        for _ in range(30):
            try:
                response = httpx.get(
                    f"{BASE_URL}/health",
                    timeout=2
                )
                if response.status_code == 200:
                    return process, log_file
            except httpx.HTTPError:
                pass

            if process.poll() is not None:
                break

            time.sleep(1)

        process.terminate()
        log_file.close()
        raise RuntimeError("API server failed to start. Check traces/test_server.log")

    def stop_server(self, process, log_file):
        if process:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        if log_file and not log_file.closed:
            log_file.close()

    def inject_bug(self, original):
        correct_guard = 'if reservation.status == "cancelled":'

        if correct_guard not in original:
            raise RuntimeError("Could not find the original cancellation guard.")

        faulty = original.replace(correct_guard, "if False:", 1)
        BACKEND_FILE.write_text(faulty)

    def apply_approved_repair(self):
        current = BACKEND_FILE.read_text()

        # Allowlisted repair for the known duplicate-cancellation defect.
        faulty_guard = "if False:"
        correct_guard = 'if reservation.status == "cancelled":'

        if faulty_guard not in current:
            raise RuntimeError("Expected injected defect was not found; refusing repair.")

        repaired = current.replace(faulty_guard, correct_guard, 1)
        BACKEND_FILE.write_text(repaired)

        self.save_trace("repair_report.json", {
            "repair_type": "RESTORE_CANCELLATION_GUARD",
            "repair_method": "Allowlisted controller repair",
            "changed": True,
            "before": faulty_guard,
            "after": correct_guard,
            "note": "The LLM proposal was reviewed; arbitrary model-generated code was not applied."
        })

    def run(self):
        print("\n========== PATCHRELAY REPAIR WORKFLOW ==========")

        original = BACKEND_FILE.read_text()
        server = None
        log_file = None
        final_status = "INCONCLUSIVE"

        try:
            print("\n[1] Injecting the known duplicate-cancellation defect...")
            self.inject_bug(original)

            print("\n[2] Starting isolated faulty API on port 8001...")
            server, log_file = self.start_server()
            print("Faulty API started.")

            print("\n[3] Running independent Tester Agent...")
            tester = TesterAgent(base_url=BASE_URL)
            initial_report = tester.run()
            self.save_trace("tester_initial.json", initial_report)

            print("Initial status:", initial_report["status"])
            print("Checks:", initial_report["passed_checks"], "/", initial_report["total_checks"])
            print("Findings:", len(initial_report["findings"]))

            if initial_report["status"] == "PASSED":
                final_status = "INCONCLUSIVE"
                print("The injected defect was not detected.")
            else:
                print("\n[4] Asking Builder Agent to analyze the failures...")
                builder = BuilderAgent()
                proposal = builder.analyze_failure(initial_report)
                self.save_trace("builder_proposal.json", proposal)

                print("Builder status:", proposal.get("status", "UNKNOWN"))

                print("\n[5] Stopping faulty API...")
                self.stop_server(server, log_file)
                server = None
                log_file = None

                print("\n[6] Applying the approved, allowlisted repair...")
                self.apply_approved_repair()

                print("\n[7] Restarting API with repaired code...")
                server, log_file = self.start_server()
                print("Repaired API started.")

                print("\n[8] Rerunning independent tests...")
                retest = TesterAgent(base_url=BASE_URL).run()
                self.save_trace("tester_retest.json", retest)

                print("Retest status:", retest["status"])
                print("Checks:", retest["passed_checks"], "/", retest["total_checks"])
                print("Remaining findings:", len(retest["findings"]))

                if retest["status"] == "PASSED":
                    final_status = "REPAIRED_AND_VERIFIED"
                else:
                    final_status = "REPAIR_FAILED"

        except Exception as error:
            print("\nOrchestration error:", str(error))
            final_status = "INCONCLUSIVE"

        finally:
            self.stop_server(server, log_file)

            # Always restore the original, clean source file.
            BACKEND_FILE.write_text(original)

            summary = {
                "project": "PatchRelay",
                "timestamp": datetime.now().isoformat(),
                "final_status": final_status
            }
            self.save_trace("orchestrator_summary.json", summary)

            print("\n[9] Original backend source restored.")
            print("\n========== FINAL RESULT ==========")
            print("Status:", final_status)


if __name__ == "__main__":
    PatchRelayOrchestrator().run()
