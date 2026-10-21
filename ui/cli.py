import json
import uuid
from datetime import date, timedelta
import requests

API_URL = "http://localhost:8000"


def main():
    thread_id = f"cli-{uuid.uuid4().hex[:8]}"
    print(f"AI Ops Brain CLI — thread_id={thread_id}")
    print("Type your question, 'reset' to restore demo data, or 'exit' to quit.\n")

    while True:
        question = input("You: ").strip()
        if not question:
            continue
        if question.lower() == "exit":
            break
        if question.lower() == "reset":
            print(requests.post(f"{API_URL}/admin/reset").json())
            continue

        target_date = input("Date in question (YYYY-MM-DD, blank = yesterday): ").strip()
        if not target_date:
            target_date = (date.today() - timedelta(days=1)).isoformat()

        resp = requests.post(f"{API_URL}/ask", json={
            "thread_id": thread_id, "question": question, "target_date": target_date,
        })
        if resp.status_code != 200:
            print(f"Error: {resp.text}")
            continue

        data = resp.json()
        print("\n--- Response ---")
        print(f"Intent: {data['intent']}")
        print(f"Root cause: {data['root_cause_category']} (confidence={data['confidence']})")
        print(f"Summary: {data['root_cause_summary']}")
        if data.get("contributing_factors"):
            print(f"Contributing factors: {data['contributing_factors']}")
        if data.get("historical_context"):
            print(f"Historical context: {json.dumps(data['historical_context'], indent=2)}")

        if data.get("requires_approval"):
            handle_approval(data)
        print()


def handle_approval(data):
    actions = data["proposed_actions"]
    print("\nProposed actions requiring approval:")
    for i, a in enumerate(actions):
        print(f"  [{i}] {a['action_type']}({a['params']}) — {a['rationale']}")

    decisions = {}
    for i, a in enumerate(actions):
        ans = input(f"Approve action [{i}] {a['action_type']}? (y/n): ").strip().lower()
        decisions[str(i)] = ans == "y"

    start_resp = requests.post(f"{API_URL}/workflows/start", json={
        "incident_id": "INC-LIVE", "proposed_actions": actions,
        "synthesis": {"root_cause_summary": data["root_cause_summary"],
                      "root_cause_category": data["root_cause_category"]},
    })
    workflow_id = start_resp.json()["workflow_id"]

    requests.post(f"{API_URL}/workflows/{workflow_id}/decide", json={"decisions": decisions})
    result = requests.get(f"{API_URL}/workflows/{workflow_id}/result").json()

    print("\n--- Execution Result ---")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()