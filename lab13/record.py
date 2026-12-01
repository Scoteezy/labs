"""Record real alpha HTTP calls as JSON, text, asciinema v2, and an animated GIF."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
from http.client import HTTPConnection
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import textwrap
from threading import Thread
import time

from lab12.verify import CONTEXT, comparable
from lab12.service import REPOSITORY, digest
from lab13.service import AlphaService
from lab13.server import create_server

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
PROTECTED = (
    "lab04/data/manifest.json", "lab06/data/prepared.json",
    "lab09/results/decision.json", "lab11/config.json", "lab11/inspect.py",
    "lab12/knowledge.json", "lab12/config.json", "lab12/service.py",
)
CLEAR = "\x1b[2J\x1b[H"


@contextmanager
def local_server(service: AlphaService):
    with create_server(service, port=0) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


def http_call(port: int, method: str, path: str, payload=None):
    connection = HTTPConnection("127.0.0.1", port, timeout=5)
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    try:
        connection.request(method, path, body=body, headers={"Content-Type": "application/json"})
        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


def summary(output: dict) -> dict:
    keys = (
        "status", "assessment", "review_status", "release_allowed",
        "model_available", "fallback", "simulate_failure", "catalog_pairs",
        "source", "rights_status", "original_url", "candidate_url",
        "event_id", "error", "fallback_reason", "model_updated", "dataset_updated",
    )
    result = {key: output[key] for key in keys if key in output}
    machine = output.get("machine_result")
    if machine is not None:
        result.update({key: machine[key] for key in ("score", "threshold", "model_version")})
    if output.get("reasons"):
        result["reasons"] = output["reasons"]
    if "events" in output:
        result["events"] = [
            {"event_id": event["event_id"], "action": event["action"], "status": event["status"]}
            for event in output["events"]
        ]
    return result


class Recording:
    def __init__(self, pause: float, quiet: bool):
        self.pause = pause
        self.quiet = quiet
        self.started = time.perf_counter()
        self.frames = []
        self.steps = []

    def emit(self, message):
        text = CLEAR + message + "\n"
        self.frames.append([round(time.perf_counter() - self.started, 6), "o", text])
        if not self.quiet:
            print(text, end="", flush=True)

    def call(self, name, port, profile, method, path, payload, expected):
        number = len(self.steps) + 1
        request_text = json.dumps(payload, ensure_ascii=False) if payload is not None else ""
        request_lines = textwrap.fill(request_text, width=108)
        heading = f"ЛР 13. Проверка упаковки. Шаг {number}: {name}\n{method} {path}\n{request_lines}\n"
        self.emit(heading + "\nОжидание HTTP-ответа...")
        started = time.perf_counter()
        status, output = http_call(port, method, path, payload)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 3)
        if status != expected["http_status"]:
            raise ValueError(f"{name}: HTTP {status}, expected {expected}")
        for key, value in expected.items():
            if key != "http_status" and output.get(key) != value:
                raise ValueError(f"{name}: {key}={output.get(key)}, expected {value}")
        self.steps.append({
            "case": name, "profile": profile, "method": method, "path": path,
            "input": payload, "expected": expected, "http_status": status,
            "output": output, "elapsed_ms": elapsed_ms,
        })
        lines = json.dumps(summary(output), ensure_ascii=False, indent=2).splitlines()
        shown = "\n".join(textwrap.fill(line, width=108, subsequent_indent="  ") for line in lines)
        self.emit(heading + f"\nHTTP {status}, {elapsed_ms:.3f} ms\n"
                  + shown + "\n\nПоказаны выбранные поля. Полный ответ сохранён в walkthrough.json.")
        if self.pause:
            time.sleep(self.pause)
        return output

    def capture(self):
        fingerprints = {name: digest((REPOSITORY / name).read_bytes()) for name in PROTECTED}
        recorded_at = datetime.now(timezone.utc).isoformat()
        with TemporaryDirectory() as temporary:
            db = Path(temporary) / "alpha.sqlite"
            healthy = AlphaService(db)
            unavailable = AlphaService(db, simulate_failure=True)
            with local_server(healthy) as normal_port, local_server(unavailable) as fallback_port:
                def normal(name, method, path, payload, **expected):
                    return self.call(name, normal_port, "normal", method, path, payload, expected)

                def reserve(name, method, path, payload, **expected):
                    return self.call(name, fallback_port, "simulated_model_failure", method, path, payload, expected)

                self.emit("ЛР 13. Alpha проверки упаковки\n"
                          "Автоматическая запись реальных HTTP-запросов к localhost.\n"
                          "Синтетические пары и заранее заданные действия дизайнера.\n"
                          "Полные ответы сохраняются в walkthrough.json.")
                normal("Готовность API", "GET", "/health", None, http_status=200, status="ok")
                normal("Источник и картинки пары", "GET", "/pairs/PAIR001_01", None,
                       http_status=200, source="controlled_synthetic")
                passed = normal("Оценка сохранённой упаковки", "POST", "/inspect",
                                {"record_id": "PAIR001_01", "context": CONTEXT},
                                http_status=200, assessment="passed")
                normal("Дизайнер принимает кадр", "POST", "/feedback", {
                    "event_id": "E13_accept", "inspection_id": passed["inspection_id"],
                    "actor": "designer_demo", "action": "accept",
                    "note": "Сопоставлены надпись, логотип и форма. Кадр принят в учебном сценарии.",
                }, http_status=200, review_status="designer_accepted")
                normal("Подтверждение сохранения выбора", "GET",
                       "/inspections/" + passed["inspection_id"], None,
                       http_status=200, release_allowed=True)
                lighting = normal("Ложная тревога при затемнении", "POST", "/inspect",
                                  {"record_id": "PAIR019_04", "context": CONTEXT},
                                  http_status=200, assessment="suspected_distortion")
                normal("Исправление отправлено ответственному", "POST", "/feedback", {
                    "event_id": "E13_correct", "inspection_id": lighting["inspection_id"],
                    "actor": "designer_demo", "action": "correct",
                    "proposed_label": 0, "defect_type": "none",
                    "note": "Свет стал темнее. Надпись, логотип и форма сохранены.",
                }, http_status=200, status="pending_review")
                manual = normal("Видимость этикетки не подтверждена", "POST", "/inspect",
                                {"record_id": "PAIR002_01", "context": {**CONTEXT, "label_visible": False}},
                                http_status=200, assessment="manual_review")
                normal("Эскалация сомнительной пары", "POST", "/feedback", {
                    "event_id": "E13_escalate", "inspection_id": manual["inspection_id"],
                    "actor": "designer_demo", "action": "escalate",
                    "note": "Нужен подходящий кадр и проверка видимости этикетки.",
                }, http_status=200, status="pending_review")
                normal("Неверный ввод", "POST", "/inspect",
                       {"record_id": "PAIR001_01", "context": {}},
                       http_status=400, error="context_requires_four_booleans")
                normal("Неизвестная пара", "POST", "/inspect",
                       {"record_id": "PAIR999_99", "context": CONTEXT},
                       http_status=404, error="record_not_found")
                reserve("Контролируемый отказ детектора", "GET", "/health", None,
                        http_status=200, status="degraded", model_available=False)
                fallback = reserve("Резервная ручная проверка", "POST", "/inspect",
                                   {"record_id": "PAIR001_08", "context": CONTEXT},
                                   http_status=200, status="fallback", assessment="manual_review",
                                   machine_result=None)
                reserve("Сохранение обращения при отказе", "POST", "/feedback", {
                    "event_id": "E13_fallback", "inspection_id": fallback["inspection_id"],
                    "actor": "designer_demo", "action": "escalate",
                    "note": "Детектор недоступен. Исходная пара передана на ручную проверку.",
                }, http_status=200, status="pending_review")
                queue = normal("Журнал завершённого сценария", "GET", "/feedback", None, http_status=200)
            reopened = AlphaService(db)
            if (len(queue["events"]) != 4 or len(reopened.store.events()) != 4
                    or not reopened.store.get(passed["inspection_id"])["release_allowed"]):
                raise ValueError("The completed user decision was not preserved")
            after = {name: digest((REPOSITORY / name).read_bytes()) for name in PROTECTED}
            if after != fingerprints:
                raise ValueError("Demonstration changed the model, data, or knowledge")
        duration = round(time.perf_counter() - self.started, 6)
        if duration > 180:
            raise ValueError("Recording exceeds the three-minute limit")
        return {
            "recording_version": "1.0", "recorded_at": recorded_at,
            "recording_kind": "automatic_real_http",
            "duration_seconds": duration, "display_pause_seconds": self.pause,
            "steps": self.steps,
            "checks": {"saved_events": 4, "choice_survives_reopen": True,
                       "protected_files_unchanged": True, "input_sha256": fingerprints},
        }


def render_gif(frames, duration: float, path: Path):
    from PIL import Image, ImageDraw, ImageFont
    import matplotlib

    font_path = Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSansMono.ttf"
    font = ImageFont.truetype(str(font_path), 17)
    images, holds = [], []
    for index, frame in enumerate(frames):
        stamp, _, content = frame
        lines = content.removeprefix(CLEAR).splitlines()
        if len(lines) > 37:
            raise ValueError("Terminal text does not fit the GIF frame")
        picture = Image.new("RGB", (1190, 820), "#101419")
        draw = ImageDraw.Draw(picture)
        for line_number, line in enumerate(lines):
            if font.getlength(line) > 1142:
                raise ValueError("Terminal line is wider than the GIF frame")
            draw.text((24, 18 + line_number * 21), line, font=font, fill="#ecf1f5")
        end = frames[index + 1][0] if index + 1 < len(frames) else duration
        images.append(picture)
        holds.append(max(10, round((end - stamp) * 1000 / 10) * 10))
    images[0].save(path, save_all=True, append_images=images[1:], duration=holds, loop=0, optimize=True)


def comparable_record(record: dict) -> dict:
    record = comparable(record)
    record.pop("duration_seconds")
    record.pop("recorded_at")
    record.pop("display_pause_seconds")
    for step in record["steps"]:
        step.pop("elapsed_ms")
    return record


def write_outputs(record: dict, frames, output: Path):
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output, prefix=".record-") as temporary:
        temporary = Path(temporary)
        (temporary / "walkthrough.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        transcript = "\n".join(frame[2].removeprefix(CLEAR) for frame in frames)
        (temporary / "walkthrough.txt").write_text(transcript, encoding="utf-8")
        header = {
            "version": 2, "width": 112, "height": 40,
            "timestamp": int(datetime.fromisoformat(record["recorded_at"]).timestamp()),
            "duration": record["duration_seconds"], "title": "ЛР 13 — проверка упаковки",
            "env": {"TERM": "xterm-256color"},
        }
        cast = "\n".join(json.dumps(line, ensure_ascii=False) for line in [header, *frames]) + "\n"
        (temporary / "walkthrough.cast").write_text(cast, encoding="utf-8")
        render_gif(frames, record["duration_seconds"], temporary / "walkthrough.gif")
        for file in temporary.iterdir():
            file.replace(output / file.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RESULTS)
    parser.add_argument("--pause", type=float, default=2.0)
    parser.add_argument("--check", action="store_true", help="Repeat HTTP calls and compare complete responses")
    args = parser.parse_args()
    if not math.isfinite(args.pause) or not 0 <= args.pause <= 5:
        parser.error("--pause must be between 0 and 5 seconds")
    recording = Recording(pause=0 if args.check else args.pause, quiet=args.check)
    record = recording.capture()
    if args.check:
        expected = json.loads((args.out / "walkthrough.json").read_text(encoding="utf-8"))
        if comparable_record(record) != comparable_record(expected):
            parser.exit(1, "Повторный прогон отличается от сохранённой демонстрации.\n")
    else:
        write_outputs(record, recording.frames, args.out)
    print(f"{len(record['steps'])} HTTP-шагов, 4 события, решение восстановлено: OK")


if __name__ == "__main__":
    main()
