from __future__ import annotations

from pathlib import Path

from transformers import AutoModelForTokenClassification, AutoTokenizer

import biomedical_ner_safe_demo as ner_demo


def main() -> None:
    target_dir = Path(ner_demo.PUBLIC_FALLBACK_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    print(f"Downloading public fallback model: {ner_demo.PUBLIC_FALLBACK_MODEL_ID}")
    tokenizer = AutoTokenizer.from_pretrained(ner_demo.PUBLIC_FALLBACK_MODEL_ID)
    model = AutoModelForTokenClassification.from_pretrained(ner_demo.PUBLIC_FALLBACK_MODEL_ID)

    tokenizer.save_pretrained(target_dir)
    model.save_pretrained(target_dir)
    print(f"Saved fallback model to: {target_dir}")


if __name__ == "__main__":
    main()
