
import httpx
from datetime import datetime


class TesterAgent:
    def __init__(self, base_url="http://127.0.0.1:8000"):
        self.base_url = base_url
        self.trace = []
        self.findings = []

    def record(self, action, expected, observed, passed):
        self.trace.append({
            "time": datetime.now().isoformat(),
            "action": action,
            "expected": expected,
            "observed": observed,
            "passed": passed
        })

        if not passed:
            self.findings.append({
                "action": action,
                "expected": expected,
                "observed": observed
            })

    def run(self):
        self.trace = []
        self.findings = []

        with httpx.Client(base_url=self.base_url, timeout=10) as client:

            # Reset test environment
            response = client.post("/reset")
            if response.status_code != 200:
                return self.result(False, "Could not reset API")

            # Test 1: Initial inventory
            response = client.get("/inventory")
            balance = response.json()["available_units"]
            self.record(
                "Check initial inventory",
                5,
                balance,
                balance == 5
            )

            # Test 2: Reserve two units
            response = client.post(
                "/reservations",
                json={"quantity": 2}
            )

            if response.status_code != 200:
                return self.result(False, "Reservation creation failed")

            reservation_id = response.json()["reservation_id"]

            balance = response.json()["available_units"]
            self.record(
                "Reserve 2 units",
                3,
                balance,
                balance == 3
            )

            # Test 3: Cancel reservation once
            response = client.delete(
                f"/reservations/{reservation_id}"
            )

            balance = response.json().get("available_units")
            self.record(
                "Cancel reservation once",
                5,
                balance,
                response.status_code == 200 and balance == 5
            )

            # Test 4: Cancel the same reservation again
            response = client.delete(
                f"/reservations/{reservation_id}"
            )

            second_cancel_rejected = response.status_code == 409

            # Check actual inventory after duplicate cancellation
            inventory_response = client.get("/inventory")
            balance = inventory_response.json()["available_units"]

            self.record(
                "Cancel same reservation twice",
                {"status": 409, "inventory": 5},
                {"status": response.status_code, "inventory": balance},
                second_cancel_rejected and balance == 5
            )

            # Test 5: Reject zero quantity
            response = client.post(
                "/reservations",
                json={"quantity": 0}
            )

            balance = client.get("/inventory").json()["available_units"]

            self.record(
                "Reject zero quantity",
                {"status": 422, "inventory": 5},
                {"status": response.status_code, "inventory": balance},
                response.status_code == 422 and balance == 5
            )

            # Test 6: Reject reservation exceeding stock
            response = client.post(
                "/reservations",
                json={"quantity": 6}
            )

            balance = client.get("/inventory").json()["available_units"]

            self.record(
                "Reject over-capacity reservation",
                {"status": 400, "inventory": 5},
                {"status": response.status_code, "inventory": balance},
                response.status_code == 400 and balance == 5
            )

        passed = all(item["passed"] for item in self.trace)

        return self.result(passed)

    def result(self, passed, error=None):
        return {
            "agent": "TesterAgent",
            "status": "PASSED" if passed else "FAILED",
            "total_checks": len(self.trace),
            "passed_checks": sum(
                item["passed"] for item in self.trace
            ),
            "findings": self.findings,
            "trace": self.trace,
            "error": error
        }


if __name__ == "__main__":
    agent = TesterAgent()
    result = agent.run()

    print("\n========== PATCHRELAY TESTER AGENT ==========")
    print("Status:", result["status"])
    print("Passed:", result["passed_checks"], "/", result["total_checks"])
    print("Findings:", result["findings"])
