import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from datetime import date, timedelta
from agents import sales_agent, inventory_agent, marketing_agent, support_agent

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

QUESTIONS = {
    sales_agent: "Why were sales low yesterday?",
    inventory_agent: "Were any top-selling products out of stock yesterday?",
    marketing_agent: "Were any campaigns paused or underperforming?",
    support_agent: "Did customer complaints increase yesterday?",
}

if __name__ == "__main__":
    for module, question in QUESTIONS.items():
        print(f"\n=== {module.__name__} ===")
        findings = module.run(question, YESTERDAY)
        print(findings.model_dump_json(indent=2))