from __future__ import annotations

import csv
import json
import sys
import urllib.parse
from dataclasses import asdict
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SITE_ROOT = ROOT / "site"
METRICS_CSV = ROOT.parent / "results" / "model_results_summary.csv"
EXAMPLES_JSON = ROOT / "biomedical_demo_sentences.json"

sys.path.insert(0, str(ROOT))
import biomedical_ner_safe_demo as ner_demo


MODEL_RUNTIME: dict[str, object] = {
    "model_target": None,
    "model_mode": None,
    "tokenizer": None,
    "model": None,
    "device": None,
}


def load_results() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    with METRICS_CSV.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            best_f1 = row["best_eval_f1"].strip()
            rows.append(
                {
                    "notebook": row["notebook"],
                    "model_name": row["model_name"],
                    "best_eval_f1": float(best_f1) if best_f1 else None,
                    "eval_precision": float(row["eval_precision"]) if row["eval_precision"] else None,
                    "eval_recall": float(row["eval_recall"]) if row["eval_recall"] else None,
                    "eval_loss": float(row["eval_loss"]) if row["eval_loss"] else None,
                    "epoch": float(row["epoch"]) if row["epoch"] else None,
                    "runs_found": int(row["runs_found"]),
                }
            )
    return rows


def load_examples() -> dict[str, list[str]]:
    return json.loads(EXAMPLES_JSON.read_text(encoding="utf-8"))


def runtime_status() -> dict[str, object]:
    local_target, model_mode = ner_demo.resolve_local_model()
    dependencies: list[str] = []
    missing_dependency = None

    for package_name in ("torch", "transformers"):
        try:
            __import__(package_name)
            dependencies.append(package_name)
        except ModuleNotFoundError as exc:
            missing_dependency = exc.name or package_name
            break

    return {
        "checkpoint_found": model_mode == "fine_tuned_checkpoint",
        "checkpoint_path": ner_demo.find_default_checkpoint(),
        "fallback_model_found": model_mode == "public_demo_fallback",
        "fallback_model_path": ner_demo.find_public_demo_fallback(),
        "model_mode": model_mode,
        "dependencies_ready": missing_dependency is None,
        "missing_dependency": missing_dependency,
        "demo_ready": bool(local_target) and missing_dependency is None,
    }


def load_model_runtime() -> tuple[str, str, object, object, object]:
    if MODEL_RUNTIME["model"] is not None:
        return (
            str(MODEL_RUNTIME["model_target"]),
            str(MODEL_RUNTIME["model_mode"]),
            MODEL_RUNTIME["tokenizer"],
            MODEL_RUNTIME["model"],
            MODEL_RUNTIME["device"],
        )

    model_target, model_mode = ner_demo.resolve_local_model()
    if not model_target:
        raise FileNotFoundError(
            "No local model is available yet. Export the fine-tuned RoBERTa checkpoint to "
            "'presentation_demo_pack/checkpoints/roberta_best' or download the public fallback "
            "model into 'presentation_demo_pack/checkpoints/public_demo_fallback'."
        )

    tokenizer, model, device = ner_demo.load_model(model_target, local_files_only=True)
    MODEL_RUNTIME["model_target"] = model_target
    MODEL_RUNTIME["model_mode"] = model_mode
    MODEL_RUNTIME["tokenizer"] = tokenizer
    MODEL_RUNTIME["model"] = model
    MODEL_RUNTIME["device"] = device
    return model_target, model_mode, tokenizer, model, device


class ThesisDemoHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE_ROOT), **kwargs)

    def do_GET(self) -> None:
        path = urllib.parse.urlparse(self.path).path

        if path == "/api/results":
            self.write_json({"results": load_results()})
            return

        if path == "/api/examples":
            self.write_json(load_examples())
            return

        if path == "/api/status":
            self.write_json(runtime_status())
            return

        if path == "/":
            self.path = "/index.html"

        super().do_GET()

    def do_POST(self) -> None:
        path = urllib.parse.urlparse(self.path).path
        if path != "/api/demo":
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(content_length).decode("utf-8") or "{}")
            text = str(payload.get("text", "")).strip()
            threshold = float(payload.get("threshold", ner_demo.DEFAULT_THRESHOLD))

            if not text:
                self.write_json({"error": "Please provide biomedical text for analysis."}, status=HTTPStatus.BAD_REQUEST)
                return

            model_target, model_mode, tokenizer, model, device = load_model_runtime()
            predictions = ner_demo.build_predictions(
                text=text,
                tokenizer=tokenizer,
                model=model,
                device=device,
                threshold=threshold,
            )

            self.write_json(
                {
                    "text": text,
                    "threshold": threshold,
                    "model_target": model_target,
                    "model_mode": model_mode,
                    "entities": [asdict(entity) for entity in predictions],
                    "review_required": any(entity.decision == "review" for entity in predictions),
                }
            )
        except FileNotFoundError as exc:
            self.write_json({"error": str(exc)}, status=HTTPStatus.SERVICE_UNAVAILABLE)
        except ModuleNotFoundError as exc:
            self.write_json({"error": str(exc)}, status=HTTPStatus.SERVICE_UNAVAILABLE)
        except Exception as exc:  # pragma: no cover - terminal-facing fallback
            self.write_json({"error": f"Unexpected server error: {exc}"}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

    def write_json(self, payload: dict[str, object], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Local thesis presentation website server.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind.")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on.")
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), ThesisDemoHandler)
    print(f"Serving thesis demo at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
