"""Compose the earlier detector, knowledge rules, and persistent review workflow."""

from pathlib import Path
from contextlib import closing

from lab11.inspect import ApiError, InspectionService
from lab12.service import ReviewService, REPOSITORY, digest, identifier, json_text


class AlphaService(ReviewService):
    def __init__(self, store_path: Path, simulate_failure: bool = False):
        super().__init__(store_path)
        self.simulate_failure = simulate_failure
        if simulate_failure:
            # Exercise the existing Lab 11 failure path without changing files.
            self.detector = InspectionService(self.detector.config, None, "controlled_failure")

    def health(self) -> dict:
        with closing(self.store.connect()) as db:
            db.execute("SELECT COUNT(*) FROM inspections").fetchone()
        available = self.detector.decision is not None
        return {
            "status": "ok" if available else "degraded",
            "model_available": available,
            "fallback": "manual_review" if not available else None,
            "simulate_failure": self.simulate_failure,
            "catalog_pairs": len(self.records),
            "dataset_version": self.config["dataset_version"],
            "knowledge_version": self.knowledge["version"],
        }

    def card(self, record_id: str) -> dict:
        record_id = identifier(record_id, "invalid_record_id")
        row = self.records.get(record_id)
        if row is None:
            raise ApiError(404, "record_not_found")
        return {
            "record_id": record_id,
            "source": row["source"], "rights_status": row["rights_status"],
            "original_url": f"/pairs/{record_id}/original",
            "candidate_url": f"/pairs/{record_id}/candidate",
            "original_box": row["original_box"], "candidate_box": row["candidate_box"],
            "instruction": self.knowledge["source"],
        }

    def image(self, record_id: str, kind: str) -> bytes:
        self.card(record_id)
        if kind not in ("original", "candidate"):
            raise ApiError(404, "not_found")
        row = self.records[record_id]
        content = (REPOSITORY / row[kind]).read_bytes()
        if digest(content) != row[f"{kind}_sha256"]:
            raise ApiError(503, "image_integrity_failed")
        return content

    def inspect(self, payload: object) -> dict:
        try:
            return super().inspect(payload)
        except ApiError as error:
            if (error.status, error.code) != (503, "model_unavailable"):
                raise

        # The earlier entry point has already validated record, context, and
        # image hashes before asking the detector to score the pair.
        record_id = payload["record_id"]
        row = self.records[record_id]
        frozen = {
            "route": "manual_fallback",
            "record_id": record_id,
            "context": payload["context"],
            "original_sha256": row["original_sha256"],
            "candidate_sha256": row["candidate_sha256"],
            "knowledge_sha256": self.config["input_sha256"]["lab12/knowledge.json"],
            "decision_sha256": self.detector.config["decision_sha256"],
        }
        return self.store.remember({
            "inspection_id": "I_" + digest(json_text(frozen).encode("utf-8"))[:24],
            "record_id": record_id,
            "status": "fallback", "assessment": "manual_review",
            "fallback_reason": "model_unavailable", "machine_result": None,
            "review_status": "awaiting_expert", "release_allowed": False,
            "human_decision_required": True,
            "knowledge_version": self.knowledge["version"],
            "context": payload["context"],
            "applied_rules": [rule["rule_id"] for rule in self.knowledge["required_context"]],
            "reasons": ["model_unavailable"],
            "provenance": {
                "source": row["source"], "rights_status": row["rights_status"],
                "instruction": self.knowledge["source"],
                "original": row["original"], "candidate": row["candidate"],
                "original_sha256": row["original_sha256"],
                "candidate_sha256": row["candidate_sha256"],
            },
            "model_updated": False, "dataset_updated": False,
        })
