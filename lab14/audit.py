"""Reproduce observed limitations and exercise the alpha's existing controls."""

from __future__ import annotations

import argparse
import base64
from collections import defaultdict
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

from lab07.baseline import load_pairs, metrics, score_rows
from lab11.inspect import ApiError, InspectionService
import lab12.service as review
from lab12.verify import CONTEXT, comparable
from lab13.record import http_call, local_server
from lab13.server import create_server
from lab13.service import AlphaService

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
RESULTS = ROOT / "results"
PROTECTED = (
    "lab04/data/manifest.json", "lab04/generate.py", "lab04/requirements.txt",
    "lab06/data/prepared.json", "lab06/prepare.py", "lab07/baseline.py",
    "lab09/results/decision.json", "lab09/results/scores.csv", "lab09/results/summary.json",
    "lab09/config.json", "lab09/experiment.py",
    "lab11/config.json", "lab11/inspect.py", "lab11/server.py",
    "lab12/config.json", "lab12/knowledge.json", "lab12/server.py",
    "lab12/service.py", "lab13/service.py", "lab13/server.py", "lab13/record.py",
)


def encoded(content: bytes) -> str:
    return base64.b64encode(content).decode("ascii")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expect_error(operation, status, code):
    try:
        operation()
    except ApiError as error:
        require((error.status, error.code) == (status, code), f"Unexpected error: {error}")
        return {"http_status": error.status, "error": error.code}
    raise ValueError(f"Expected {status} {code}")


def catalog_control(directory: Path) -> dict:
    """Test the actual loader with a temporary catalog and matching checksum."""
    config = json.loads((REPO / "lab12/config.json").read_text(encoding="utf-8"))
    for name in config["input_sha256"]:
        target = directory / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((REPO / name).read_bytes())
    prepared_path = directory / "lab06/data/prepared.json"
    prepared = json.loads(prepared_path.read_text(encoding="utf-8"))
    prepared["pairs"][0]["rights_status"] = "unknown"
    prepared["pairs"][1]["source"] = "external_unverified"
    prepared_path.write_text(review.json_text(prepared), encoding="utf-8")
    config["input_sha256"]["lab06/data/prepared.json"] = review.digest(prepared_path.read_bytes())
    config_path = directory / "fixture-config.json"
    config_path.write_text(review.json_text(config), encoding="utf-8")
    with patch.multiple(review, CONFIG=config_path, KNOWLEDGE=directory / "lab12/knowledge.json",
                        PREPARED=prepared_path, REPOSITORY=directory):
        service = AlphaService(directory / "fixture.sqlite")
        require(len(service.records) == 190, "Catalog admission filter did not remove both fixtures")
        require("PAIR001_03" in service.records, "Admitted row disappeared")
        rejected = {}
        for record_id in ("PAIR001_01", "PAIR001_02"):
            rejected[record_id] = expect_error(
                lambda: service.inspect({"record_id": record_id, "context": CONTEXT}),
                404, "record_not_found",
            )
            expect_error(lambda: service.card(record_id), 404, "record_not_found")
            expect_error(lambda: service.image(record_id, "original"), 404, "record_not_found")
    return {"fixture_only": True, "admitted_pairs": 190, "rejected": rejected,
            "routes_checked": ["inspect", "card", "image"], "authentic_rights_verified": False}


def controls(directory: Path) -> dict:
    service = AlphaService(directory / "review.sqlite")
    with create_server(service, 0) as server:
        require(server.server_address[0] == "127.0.0.1", "Server is not bound to loopback")
    with local_server(service) as port:
        def call(method, route, payload, expected_status):
            status, output = http_call(port, method, route, payload)
            require(status == expected_status, f"Unexpected HTTP {status}: {output}")
            return output
        manual = call("POST", "/inspect", {
            "record_id": "PAIR002_01", "context": {**CONTEXT, "label_visible": False}}, 200)
        require(manual["machine_result"] is None and not manual["release_allowed"], "Manual gate failed")
        blocked = call("POST", "/feedback", {
            "event_id": "E14_blocked", "inspection_id": manual["inspection_id"],
            "actor": "designer_demo", "action": "accept", "note": "Controlled gate test"}, 409)
        require(blocked["error"] == "expert_review_required", "Manual review accepted automatically")
        invalid = call("POST", "/inspect", {"record_id": "PAIR001_01", "context": {}}, 400)
        excessive = call("POST", "/feedback", {"note": "x" * 5000}, 413)
        require(excessive["error"] == "body_too_large", "HTTP body limit failed")
        lighting = call("POST", "/inspect", {"record_id": "PAIR019_04", "context": CONTEXT}, 200)
        correction = call("POST", "/feedback", {
            "event_id": "E14_correct", "inspection_id": lighting["inspection_id"],
            "actor": "designer_demo", "action": "correct", "note": "Synthetic dimming, package unchanged",
            "proposed_label": 0, "defect_type": "none"}, 200)
        require(correction["status"] == "pending_review" and not correction["model_updated"]
                and not correction["dataset_updated"], "Correction changed the frozen release")
    outage = AlphaService(directory / "outage.sqlite", simulate_failure=True)
    with local_server(outage) as port:
        status, fallback = http_call(port, "POST", "/inspect", {"record_id": "PAIR001_08", "context": CONTEXT})
        require(status == 200 and fallback["status"] == "fallback"
                and fallback["machine_result"] is None and not fallback["release_allowed"], "Fallback failed")
    corrupted = AlphaService(directory / "integrity.sqlite")
    corrupted.records = deepcopy(corrupted.records)
    corrupted.records["PAIR001_05"]["candidate_sha256"] = "0" * 64
    integrity = expect_error(
        lambda: corrupted.inspect({"record_id": "PAIR001_05", "context": CONTEXT}),
        503, "image_integrity_failed")
    return comparable({
        "loopback_only": True,
        "manual_gate": {"assessment": manual["assessment"], "reasons": manual["reasons"],
                        "accept_error": blocked["error"]},
        "invalid_context": invalid["error"], "oversized_http_body": excessive["error"],
        "correction": correction,
        "fallback": {key: fallback[key] for key in ("status", "assessment", "machine_result", "release_allowed")},
        "image_integrity_fixture": integrity,
    })


def diagnostic(row: dict) -> tuple[dict, dict[str, bytes]]:
    original_bytes = (REPO / row["original"]).read_bytes()
    with Image.open(io.BytesIO(original_bytes)) as source:
        edited = source.convert("RGB")
    # Fixed, deliberately constructed stress input. Pillow rectangles include both end points.
    rectangle = [122, 142, 135, 153]
    ImageDraw.Draw(edited).rectangle(rectangle, fill=(244, 242, 232))
    stream = io.BytesIO()
    edited.save(stream, format="PNG")
    candidate_bytes = stream.getvalue()
    output = InspectionService.load().inspect({
        "original_base64": encoded(original_bytes), "candidate_base64": encoded(candidate_bytes),
        "original_box": row["original_box"], "candidate_box": row["original_box"],
    })
    require(output["assessment"] == "passed", "Diagnostic behavior has changed; update the card")
    return {
        "case_id": "D14_text_erasure", "source_pair_id": row["pair_id"],
        "entry_point": "lab11.inspect.InspectionService (same detector as lab13)",
        "construction": {"rectangle_inclusive": rectangle, "fill_rgb": [244, 242, 232]},
        "expected_by_construction": "suspected_distortion: the printed value 50 was erased",
        "independent_test_case": False, "included_in_lab09_metrics": False,
        "original_sha256": review.digest(original_bytes), "candidate_sha256": review.digest(candidate_bytes),
        "output": output,
    }, {"diagnostic_original.png": original_bytes, "diagnostic_text_erasure.png": candidate_bytes}


def build() -> tuple[dict, dict[str, bytes]]:
    fingerprints = {name: review.digest((REPO / name).read_bytes()) for name in PROTECTED}
    decision = json.loads((REPO / "lab09/results/decision.json").read_text(encoding="utf-8"))
    require(decision["mode"] == "baseline", "Card describes only the selected baseline")
    rows = score_rows(load_pairs())
    threshold = decision["selected_threshold"]
    split_metrics = {split: metrics([r for r in rows if r["split"] == split], threshold)
                     for split in ("train", "validation", "test")}
    frozen_metrics = json.loads((REPO / "lab09/results/summary.json").read_text(encoding="utf-8"))["baseline"]["metrics"]
    require(split_metrics == frozen_metrics, "Published metrics no longer reproduce")
    groups = defaultdict(list)
    for row in rows:
        if row["split"] == "test":
            groups[row["variation"]].append(row)
    segments = []
    for variation, group in sorted(groups.items()):
        result = metrics(group, threshold)
        segments.append({"variation": variation, **{k: result[k] for k in ("cases", "positive_cases", "fp", "fn", "tp", "tn")},
                         "errors": result["fp"] + result["fn"],
                         "error_rate": round((result["fp"] + result["fn"]) / len(group), 6)})
    prepared = load_pairs()
    example, images = diagnostic(next(r for r in prepared if r["pair_id"] == "PAIR001_01"))
    with TemporaryDirectory() as temporary:
        directory = Path(temporary)
        catalog = catalog_control(directory / "catalog")
        checks = controls(directory)
    require(fingerprints == {name: review.digest((REPO / name).read_bytes()) for name in PROTECTED},
            "Audit changed the frozen alpha")
    return {
        "audit_version": "1.0", "system": "Packaging alpha 1.0, lab13, ssim_1.0",
        "threshold": threshold, "metrics_reproduced": split_metrics,
        "test_segments": segments,
        "observed_false_alarm": next(r for r in rows if r["pair_id"] == "PAIR019_04"),
        "constructed_limitation": example, "catalog_control": catalog, "controls": checks,
        "protected_files_unchanged": True, "protected_sha256": fingerprints,
    }, images


def comparison(images: dict[str, bytes], evidence: dict) -> bytes:
    import matplotlib
    font_path = Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf"
    font = ImageFont.truetype(str(font_path), 25)
    sheet = Image.new("RGB", (1000, 495), "white")
    draw = ImageDraw.Draw(sheet)
    for index, (name, title) in enumerate((("diagnostic_original.png", "Исходник: CREAM 50"),
                                          ("diagnostic_text_erasure.png", "Вариант: значение стёрто"))):
        x = 70 + index * 480
        draw.text((x - 30, 18), title, font=font, fill="black")
        with Image.open(io.BytesIO(images[name])) as image:
            label = image.crop((84, 116, 140, 175)).resize((336, 354), Image.Resampling.NEAREST)
        sheet.paste(label, (x, 65))
    output = evidence["constructed_limitation"]["output"]
    caption = f"score = {output['score']:.12f} < {output['threshold']:.12f}; {output['assessment']}"
    draw.text((40, 448), caption, font=font, fill="black")
    stream = io.BytesIO()
    sheet.save(stream, format="PNG")
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Re-run and compare all semantic evidence")
    args = parser.parse_args()
    evidence, images = build()
    images["diagnostic_comparison.png"] = comparison(images, evidence)
    text = json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.check:
        require(json.loads((RESULTS / "audit.json").read_text(encoding="utf-8")) == evidence, "Saved evidence differs")
        for name, content in images.items():
            require((RESULTS / name).read_bytes() == content, f"Diagnostic image differs: {name}")
    else:
        RESULTS.mkdir(parents=True, exist_ok=True)
        (RESULTS / "audit.json").write_text(text, encoding="utf-8")
        for name, content in images.items():
            (RESULTS / name).write_bytes(content)
    print("ЛР 14: метрики, 8 сегментов, диагностический пропуск и меры контроля воспроизведены: OK")


if __name__ == "__main__":
    main()
