from __future__ import annotations

import argparse
import json
import os
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

DEFAULT_LABEL_NAMES = [
    "O",
    "B-DNA",
    "I-DNA",
    "B-RNA",
    "I-RNA",
    "B-cell_line",
    "I-cell_line",
    "B-cell_type",
    "I-cell_type",
    "B-protein",
    "I-protein",
]

DEFAULT_THRESHOLD = 0.75
DEFAULT_BASE_MODEL = "allenai/biomed_roberta_base"
PUBLIC_FALLBACK_MODEL_ID = "sschet/ner-gene-dna-rna-jnlpba-pubmed"
ROOT = Path(__file__).resolve().parent
SENTENCE_FILE = ROOT / "biomedical_demo_sentences.json"
FINE_TUNED_CANDIDATES = [
    ROOT / "checkpoints" / "roberta_best",
    ROOT / "checkpoints" / "roberta_finetuned",
]
PUBLIC_FALLBACK_DIR = ROOT / "checkpoints" / "public_demo_fallback"


@dataclass
class EntityPrediction:
    text: str
    label: str
    confidence: float
    start: int
    end: int
    decision: str
    flags: list[str]


def set_reproducible_seed(seed: int) -> None:
    try:
        import torch
    except ModuleNotFoundError:
        return

    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def find_default_checkpoint() -> str | None:
    env_value = os.environ.get("BIOMED_NER_CHECKPOINT")
    if env_value:
        return env_value

    for candidate in FINE_TUNED_CANDIDATES:
        if candidate.exists():
            return str(candidate)

    return None


def find_public_demo_fallback() -> str | None:
    env_value = os.environ.get("BIOMED_NER_FALLBACK_CHECKPOINT")
    if env_value:
        return env_value

    if PUBLIC_FALLBACK_DIR.exists():
        return str(PUBLIC_FALLBACK_DIR)

    return None


def resolve_local_model() -> tuple[str | None, str]:
    fine_tuned = find_default_checkpoint()
    if fine_tuned:
        return fine_tuned, "fine_tuned_checkpoint"

    public_fallback = find_public_demo_fallback()
    if public_fallback:
        return public_fallback, "public_demo_fallback"

    return None, "none"


def load_demo_sentences(sample_set: str) -> list[str]:
    payload = json.loads(SENTENCE_FILE.read_text(encoding="utf-8"))
    if sample_set not in payload:
        raise KeyError(f"Unknown sample set: {sample_set}")
    return payload[sample_set]


def resolve_model_target(args: argparse.Namespace) -> tuple[str, bool]:
    if args.checkpoint:
        return args.checkpoint, args.local_files_only

    local_target, local_mode = resolve_local_model()
    if local_target:
        return local_target, True

    if local_mode == "none" and args.allow_base_model and find_public_demo_fallback():
        return find_public_demo_fallback(), True

    if args.allow_base_model:
        return args.model_name or DEFAULT_BASE_MODEL, args.local_files_only

    raise FileNotFoundError(
        "No local model checkpoint found. Export your best RoBERTa model to "
        "'presentation_demo_pack/checkpoints/roberta_best', or place the public fallback model in "
        "'presentation_demo_pack/checkpoints/public_demo_fallback'. "
        "If you still want to run the unfine-tuned base model, pass --allow-base-model."
    )


def load_model(model_target: str, local_files_only: bool):
    try:
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer
    except ModuleNotFoundError as exc:
        missing = exc.name or "required dependency"
        raise ModuleNotFoundError(
            f"Missing dependency '{missing}'. Install the thesis demo environment first, "
            "then rerun the live demo script."
        ) from exc

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tokenizer = AutoTokenizer.from_pretrained(model_target, add_prefix_space=True, local_files_only=local_files_only)
    model = AutoModelForTokenClassification.from_pretrained(model_target, local_files_only=local_files_only).to(device)
    model.eval()
    return tokenizer, model, device


def softmax_confidence(logits):
    import torch

    probs = torch.softmax(logits, dim=-1)
    confidence, predicted = torch.max(probs, dim=-1)
    return predicted.tolist(), confidence.tolist()


def label_name_for_id(model, label_id: int) -> str:
    id2label = getattr(model.config, "id2label", None) or {}
    if label_id in id2label:
        return str(id2label[label_id])

    string_key = str(label_id)
    if string_key in id2label:
        return str(id2label[string_key])

    if label_id < len(DEFAULT_LABEL_NAMES):
        return DEFAULT_LABEL_NAMES[label_id]

    return "O"


def uses_flat_entity_labels(model) -> bool:
    id2label = getattr(model.config, "id2label", None) or {}
    labels = [str(value) for value in id2label.values()] if id2label else DEFAULT_LABEL_NAMES
    non_o_labels = [label for label in labels if label != "O"]
    return bool(non_o_labels) and all("-" not in label for label in non_o_labels)


def build_predictions_with_pipeline(
    text: str,
    tokenizer,
    model,
    device,
    threshold: float,
) -> list[EntityPrediction]:
    import torch
    from transformers import pipeline

    device_index = device.index if device.type == "cuda" and torch.cuda.is_available() else -1
    ner_pipeline = pipeline(
        task="token-classification",
        model=model,
        tokenizer=tokenizer,
        aggregation_strategy="first",
        device=device_index,
    )

    raw_predictions = ner_pipeline(text)
    predictions: list[EntityPrediction] = []

    for item in raw_predictions:
        label = str(item.get("entity_group") or item.get("entity") or "entity")
        start = int(item.get("start", 0))
        end = int(item.get("end", start))
        confidence = float(item.get("score", 0.0))
        current = {
            "label": label,
            "start": start,
            "end": end,
            "confidences": [confidence],
        }
        predictions.append(finalize_entity(text, current, threshold))

    return predictions


def build_predictions(
    text: str,
    tokenizer,
    model,
    device,
    threshold: float,
) -> list[EntityPrediction]:
    import torch

    if uses_flat_entity_labels(model):
        return build_predictions_with_pipeline(
            text=text,
            tokenizer=tokenizer,
            model=model,
            device=device,
            threshold=threshold,
        )

    encoded = tokenizer(
        text,
        return_offsets_mapping=True,
        return_tensors="pt",
        truncation=True,
    )

    offset_mapping = encoded.pop("offset_mapping")[0].tolist()
    encoded = {key: value.to(device) for key, value in encoded.items()}

    with torch.no_grad():
        logits = model(**encoded).logits[0].cpu()

    predicted_ids, confidences = softmax_confidence(logits)
    predictions: list[EntityPrediction] = []

    current: dict[str, object] | None = None

    for label_id, confidence, offsets in zip(predicted_ids, confidences, offset_mapping):
        start, end = offsets
        if start == end:
            continue

        label_name = label_name_for_id(model, label_id)

        if label_name == "O":
            if current:
                predictions.append(finalize_entity(text, current, threshold))
                current = None
            continue

        if "-" in label_name:
            prefix, entity_label = label_name.split("-", 1)
        else:
            prefix, entity_label = "S", label_name

        if (
            current is None
            or prefix == "B"
            or prefix == "S"
            or current["label"] != entity_label
            or start > int(current["end"])
        ):
            if current:
                predictions.append(finalize_entity(text, current, threshold))
            current = {
                "label": entity_label,
                "start": start,
                "end": end,
                "confidences": [confidence],
            }
        else:
            current["end"] = end
            current["confidences"].append(confidence)

    if current:
        predictions.append(finalize_entity(text, current, threshold))

    return predictions


def finalize_entity(text: str, current: dict[str, object], threshold: float) -> EntityPrediction:
    start = int(current["start"])
    end = int(current["end"])
    span_text = text[start:end]
    confidence_values = [float(value) for value in current["confidences"]]
    mean_confidence = sum(confidence_values) / len(confidence_values)

    flags: list[str] = []
    if mean_confidence < threshold:
        flags.append("low_confidence")
    if len(span_text.split()) > 4:
        flags.append("long_span")
    if any(char.isdigit() for char in span_text) and mean_confidence < (threshold + 0.05):
        flags.append("digit_heavy_span")

    decision = "review" if flags else "accept"

    return EntityPrediction(
        text=span_text,
        label=str(current["label"]),
        confidence=mean_confidence,
        start=start,
        end=end,
        decision=decision,
        flags=flags,
    )


def print_report(text: str, predictions: Iterable[EntityPrediction], threshold: float) -> None:
    print("=" * 88)
    print(f"Input: {text}")
    print(f"Human review threshold: {threshold:.2f}")

    predictions = list(predictions)
    if not predictions:
        print("No biomedical entities detected. Route to human review if this is unexpected.")
        return

    print("Detected entities:")
    for entity in predictions:
        flags = ",".join(entity.flags) if entity.flags else "-"
        print(
            f"  - text='{entity.text}' label={entity.label} confidence={entity.confidence:.3f} "
            f"decision={entity.decision} flags={flags}"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Safe live demo for biomedical NER based on the thesis RoBERTa workflow."
    )
    parser.add_argument("--checkpoint", help="Path to a local fine-tuned checkpoint directory.")
    parser.add_argument("--model-name", default=DEFAULT_BASE_MODEL, help="Fallback Hugging Face model name.")
    parser.add_argument(
        "--allow-base-model",
        action="store_true",
        help="Allow fallback to the unfine-tuned base model if no local checkpoint exists.",
    )
    parser.add_argument(
        "--local-files-only",
        action="store_true",
        help="Force Transformers to load only from local cache or local paths.",
    )
    parser.add_argument("--sample-set", default="core_live_demo", help="Sentence set from biomedical_demo_sentences.json.")
    parser.add_argument("--text", action="append", help="Custom input sentence. Repeat the flag for multiple sentences.")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="Confidence threshold for human review.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    set_reproducible_seed(args.seed)

    try:
        model_target, local_files_only = resolve_model_target(args)
        tokenizer, model, device = load_model(model_target, local_files_only=local_files_only)
    except (FileNotFoundError, ModuleNotFoundError) as exc:
        print(exc)
        return

    print(f"Model target: {model_target}")
    print(f"Device: {device}")

    texts = args.text if args.text else load_demo_sentences(args.sample_set)
    for text in texts:
        predictions = build_predictions(
            text=text,
            tokenizer=tokenizer,
            model=model,
            device=device,
            threshold=args.threshold,
        )
        print_report(text, predictions, args.threshold)


if __name__ == "__main__":
    main()
