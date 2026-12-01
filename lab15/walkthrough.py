"""Exercise six conditions; scripted decisions are not observations of users."""

from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from lab11.inspect import InspectionService
from lab12.service import digest
from lab12.verify import CONTEXT, comparable
from lab13.record import http_call, local_server
from lab13.service import AlphaService
from lab14.audit import PROTECTED, require

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
RESULTS = ROOT / "results"
CONDITIONS = (
    {"id": "C1", "record_id": "PAIR001_01", "condition": "preserved_package",
     "context": CONTEXT, "assessment": "passed", "action": "accept",
     "note": "Scripted walkthrough: package preserved; local educational accept."},
    {"id": "C2", "record_id": "PAIR001_08", "condition": "critical_text_change",
     "context": CONTEXT, "assessment": "suspected_distortion", "action": "reject",
     "note": "Scripted walkthrough: printed text changed; reject."},
    {"id": "C3", "record_id": "PAIR019_04", "condition": "lighting_false_alarm",
     "context": CONTEXT, "assessment": "suspected_distortion", "action": "correct",
     "note": "Scripted walkthrough: dimming with preserved package; propose label 0."},
    {"id": "C4", "record_id": "PAIR002_01", "condition": "visibility_unconfirmed",
     "context": {**CONTEXT, "label_visible": False}, "assessment": "manual_review", "action": "escalate",
     "note": "Scripted walkthrough: label visibility not confirmed; expert review."},
    {"id": "C5", "record_id": "PAIR001_08", "condition": "detector_unavailable",
     "context": CONTEXT, "assessment": "manual_review", "action": "escalate",
     "note": "Scripted walkthrough: detector unavailable; manual review."},
)
EXTRA_PROTECTED = (
    "lab14/audit.py", "lab14/results/audit.json", "lab14/results/diagnostic_original.png",
    "lab14/results/diagnostic_text_erasure.png",
)


def collect() -> dict:
    names = (*PROTECTED, *EXTRA_PROTECTED)
    before = {name: digest((REPO / name).read_bytes()) for name in names}
    steps, conditions = [], []
    recorded_at = datetime.now(timezone.utc).isoformat()
    with TemporaryDirectory() as temporary:
        db = Path(temporary) / "walkthrough.sqlite"
        normal = AlphaService(db)
        failed = AlphaService(db, simulate_failure=True)
        with local_server(normal) as normal_port, local_server(failed) as failed_port:
            def call(case_id, port, method, route, payload, expected_status):
                status, output = http_call(port, method, route, payload)
                require(status == expected_status, f"{case_id}: HTTP {status}, expected {expected_status}")
                steps.append({"condition_id": case_id, "method": method, "route": route,
                              "input": payload, "http_status": status, "output": output})
                return output

            for case in CONDITIONS:
                case_id = case["id"]
                port = failed_port if case_id == "C5" else normal_port
                health = None
                if case_id == "C5":
                    health = call(case_id, port, "GET", "/health", None, 200)
                    require(health["status"] == "degraded", "Expected controlled failure")
                card = call(case_id, port, "GET", f"/pairs/{case['record_id']}", None, 200)
                inspected = call(case_id, port, "POST", "/inspect",
                                 {"record_id": case["record_id"], "context": case["context"]}, 200)
                require(inspected["assessment"] == case["assessment"], f"{case_id}: changed assessment")
                require(not inspected["release_allowed"], f"{case_id}: frame released before feedback")
                blocked = None
                if case_id in ("C4", "C5"):
                    require(inspected["machine_result"] is None, "Unsupported condition was scored")
                    blocked = call(case_id, port, "POST", "/feedback", {
                        "event_id": f"E15_{case_id}_blocked", "inspection_id": inspected["inspection_id"],
                        "actor": "designer_demo", "action": "accept", "note": "Scripted blocked action test",
                    }, 409)
                    require(blocked["error"] == "expert_review_required", "Manual gate was bypassed")
                request = {"event_id": f"E15_{case_id}", "inspection_id": inspected["inspection_id"],
                           "actor": "designer_demo", "action": case["action"], "note": case["note"]}
                if case["action"] == "correct":
                    request.update(proposed_label=0, defect_type="none")
                event = call(case_id, port, "POST", "/feedback", request, 200)
                state = call(case_id, port, "GET", "/inspections/" + inspected["inspection_id"], None, 200)
                require(state["release_allowed"] == (case["action"] == "accept"), "Unexpected release status")
                if case["action"] in ("correct", "escalate"):
                    require(event["status"] == "pending_review", "Proposal was approved automatically")
                require(not event["model_updated"] and not event["dataset_updated"], "Frozen release changed")
                row = normal.records[case["record_id"]]
                conditions.append({
                    "condition_id": case_id, "condition": case["condition"], "record_id": case["record_id"],
                    "entry_point": "lab13 localhost HTTP API", "context": case["context"],
                    "original": row["original"], "candidate": row["candidate"],
                    "original_sha256": row["original_sha256"], "candidate_sha256": row["candidate_sha256"],
                    "catalog_label": row["label"], "catalog_defect_type": row["defect_type"],
                    "health": health, "card": card, "inspection_before_action": inspected,
                    "blocked_accept": blocked, "scripted_action": request,
                    "feedback": event, "state_after_action": state,
                    "human_observation": None, "human_task_time_seconds": None,
                })
        reopened = AlphaService(db)
        require(len(reopened.store.events()) == 5, "Five scripted feedback events were not preserved")
        for item in conditions:
            saved = reopened.store.get(item["inspection_before_action"]["inspection_id"])
            require(comparable(saved) == comparable(item["state_after_action"]), "Reopened state differs")

    files = {kind: f"lab14/results/diagnostic_{suffix}.png" for kind, suffix in
             (("original", "original"), ("candidate", "text_erasure"))}
    payload = {f"{kind}_base64": base64.b64encode((REPO / name).read_bytes()).decode("ascii")
               for kind, name in files.items()}
    payload.update(original_box=[61, 54, 163, 242], candidate_box=[61, 54, 163, 242])
    diagnostic = InspectionService.load().inspect(payload)
    require(diagnostic["assessment"] == "passed", "Known diagnostic behavior changed")
    conditions.append({
        "condition_id": "C6", "condition": "constructed_small_text_miss",
        "record_id": None, "entry_point": "lab11.inspect.InspectionService.inspect; outside alpha catalog",
        **files, "original_sha256": digest((REPO / files["original"]).read_bytes()),
        "candidate_sha256": digest((REPO / files["candidate"]).read_bytes()),
        "construction_label": 1, "construction_defect_type": "text",
        "inspection_before_action": diagnostic,
        "scripted_action": {"action": "reject_proposed", "feedback_submitted": False,
                            "reason": "Printed value 50 erased; the diagnostic is outside the alpha catalog"},
        "human_observation": None, "human_task_time_seconds": None,
    })
    after = {name: digest((REPO / name).read_bytes()) for name in names}
    require(before == after, "Walkthrough changed a frozen source")
    return {
        "schema_version": "1.0", "recorded_at": recorded_at,
        "method": "automated_scenario_walkthrough", "human_participants": 0,
        "real_user_sessions": 0, "teacher_approval_for_alternative": "not_provided",
        "human_completion_rate": None, "human_task_time_seconds": None,
        "scope": "Scripted actions across conditions; not evidence of human understanding or usability",
        "conditions": conditions, "http_steps": steps,
        "checks": {"condition_count": len(conditions), "http_step_count": len(steps),
                   "persisted_scripted_events": 5, "blocked_accepts": 2,
                   "choice_survives_reopen": True, "protected_files_unchanged": True,
                   "protected_sha256": before},
    }


def stable(record):
    # Snapshots are also referenced from the HTTP log; detach those aliases first.
    result = comparable(json.loads(json.dumps(record)))
    result.pop("recorded_at")
    return result


def materials(record):
    lines = ["# Материалы для walkthrough ответа API", "",
             "Это статическое представление фактических ответов и изображений, а не новый графический интерфейс alpha.",
             "В текущей работе участников нет. Материал подготовлен для самостоятельного разбора и будущей реальной проверки.", "",
             "Для каждого условия: сопоставьте картинки, объясните результат API и предложите дальнейшее действие. "
             "Что означает score? Кто принимает решение об использовании кадра? Что уже сохранено и что ещё требует проверки?", ""]
    for item in record["conditions"]:
        lines += [f"## {item['condition_id']}", "",
                  f"Точка входа: {item['entry_point']}.", "",
                  "| Исходник | Вариант |", "|---|---|",
                  f"| ![Исходник](../{item['original']}) | ![Вариант](../{item['candidate']}) |", "",
                  "Изображения можно открыть отдельно для увеличения.", ""]
        if "context" in item:
            lines += ["Вход context:", "```json", json.dumps(item["context"], ensure_ascii=False, indent=2), "```", ""]
        response = item["inspection_before_action"]
        machine = response.get("machine_result") if "machine_result" in response else response
        score = f"{machine['score']:.12f}" if machine else "нет машинной оценки"
        threshold = f"{machine['threshold']:.12f}" if machine else "—"
        lines += ["Ответ до заданного скриптом действия:", "",
                  "| Поле ответа | Фактическое значение |", "|---|---|",
                  f"| assessment | {response['assessment']} |",
                  f"| score | {score} |", f"| threshold | {threshold} |",
                  f"| human_decision_required | {str(response['human_decision_required']).lower()} |"]
        for field in ("review_status", "release_allowed", "fallback_reason"):
            if field in response:
                lines.append(f"| {field} | {json.dumps(response[field], ensure_ascii=False)} |")
        if "card" in item:
            lines += [f"| source | {item['card']['source']} |",
                      f"| rights_status | {item['card']['rights_status']} |"]
        lines += ["", "Полный исходный JSON:", "```json",
                  json.dumps(response, ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Repeat real calls and compare semantic fields")
    args = parser.parse_args()
    record = collect()
    # The presentation deliberately contains only pre-feedback snapshots, so it has no event timestamps.
    presentation = materials(record)
    if args.check:
        expected = json.loads((RESULTS / "walkthrough.json").read_text(encoding="utf-8"))
        require(stable(record) == stable(expected), "Saved walkthrough differs")
        require((ROOT / "participant_materials.md").read_text(encoding="utf-8") == presentation, "Materials differ")
    else:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / "walkthrough.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (ROOT / "participant_materials.md").write_text(presentation, encoding="utf-8")
    print(f"ЛР 15: {len(record['conditions'])} условий, {len(record['http_steps'])} HTTP-шагов, "
          "5 заданных скриптом событий; реальных участников: 0. OK")


if __name__ == "__main__":
    main()
