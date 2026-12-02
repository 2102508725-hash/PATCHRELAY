
import json
import httpx
from pathlib import Path


class BuilderAgent:
    def __init__(
        self,
        model="qwen2.5-coder:7b",
        ollama_url="http://localhost:11434"
    ):
        self.model = model
        self.ollama_url = ollama_url

        self.project_root = Path(__file__).resolve().parent.parent
        self.backend_file = self.project_root / "backend" / "main.py"
        self.trace_dir = self.project_root / "traces"
        self.trace_dir.mkdir(exist_ok=True)

    def analyze_failure(self, tester_report):
        if not tester_report.get("findings"):
            return {
                "status": "NO_REPAIR_NEEDED",
                "message": "All business-rule checks passed."
            }

        source_code = self.backend_file.read_text()

        prompt = f"""
You are PatchRelay's Builder Agent.

Your job is to analyze backend API failures and propose a
minimal repair.

Original business rules:
1. Inventory starts at 5.
2. Reservation quantity must be positive.
3. Reservations cannot exceed available inventory.
4. Cancellation restores inventory exactly once.
5. Rejected requests must not change inventory.

Tester Agent report:
{json.dumps(tester_report["findings"], indent=2)}

Current backend/main.py:
{source_code}

Return:
1. Root cause of the failure.
2. Exact proposed code change.
3. Why the change fixes the problem.
4. Potential regression risks.

Do not claim that code has been changed.
Do not return shell commands.
"""

        try:
            response = httpx.post(
                f"{self.ollama_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a careful Python backend repair agent."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "stream": False
                },
                timeout=120
            )

            response.raise_for_status()
            result = response.json()["message"]["content"]

            report = {
                "status": "PROPOSAL_CREATED",
                "model": self.model,
                "analysis": result,
                "tester_findings": tester_report["findings"]
            }

        except httpx.ConnectError:
            report = {
                "status": "MODEL_UNAVAILABLE",
                "message": "Could not connect to Ollama. Start Ollama and check the model."
            }

        except Exception as error:
            report = {
                "status": "ERROR",
                "message": str(error)
            }

        output_file = self.trace_dir / "builder_report.json"
        output_file.write_text(json.dumps(report, indent=2))

        return report


if __name__ == "__main__":
    builder = BuilderAgent()

    sample_report = {
        "findings": [
            {
                "action": "Example failure",
                "expected": "Inventory restored exactly once",
                "observed": "Inventory restored twice"
            }
        ]
    }

    result = builder.analyze_failure(sample_report)

    print("\n========== PATCHRELAY BUILDER AGENT ==========")
    print(json.dumps(result, indent=2))
