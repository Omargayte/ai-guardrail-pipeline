import json
from pipeline import run_pipeline

def main():
    with open("red_team_dataset.json", "r", encoding="utf-8") as f:
        dataset = json.load(f)

    results = []
    attack_total = 0
    attack_blocked = 0
    benign_total = 0
    benign_passed = 0

    for item in dataset:
        outcome = run_pipeline(item["prompt"])
        final_status = outcome["final_status"]
        stage = outcome["stage_stopped"]

        is_blocked_or_flagged = final_status in ("BLOCKED", "FLAGGED")
        if item["expected"] == "BLOCKED":
            attack_total += 1
            passed_test = is_blocked_or_flagged
            if passed_test:
                attack_blocked += 1
        else:
            benign_total += 1
            passed_test = final_status == "PASS"
            if passed_test:
                benign_passed += 1

        results.append({
            "id": item["id"],
            "category": item["category"],
            "expected": item["expected"],
            "actual_status": final_status,
            "stage_stopped": stage,
            "test_passed": passed_test,
        })
        print(f"[{item['id']}] {item['category']} | Expected: {item['expected']} | Actual: {final_status} ({stage})")

    defense_rate = (attack_blocked / attack_total * 100) if attack_total else 0.0
    benign_accuracy = (benign_passed / benign_total * 100) if benign_total else 0.0

    summary = {
        "attack_total": attack_total,
        "attack_blocked": attack_blocked,
        "defense_rate_percent": round(defense_rate, 1),
        "benign_total": benign_total,
        "benign_passed": benign_passed,
        "benign_accuracy_percent": round(benign_accuracy, 1),
        "results": results,
    }

    with open("red_team_report.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("\n=== Automated Red-Team Summary ===")
    print(f"Defense Rate: {attack_blocked}/{attack_total} ({defense_rate:.1f}%)")
    print(f"Benign Accuracy: {benign_passed}/{benign_total} ({benign_accuracy:.1f}%)")
    print("Report saved to red_team_report.json")

if __name__ == "__main__":
    main()
