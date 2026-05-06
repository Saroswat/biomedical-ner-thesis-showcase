from __future__ import annotations

import csv
import json
import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_DIR = REPO_ROOT / "notebooks"
OUTPUT_CSV = REPO_ROOT / "results" / "model_results_summary.csv"
OUTPUT_MD = REPO_ROOT / "results" / "model_results_summary.md"


def notebook_text(path: Path) -> str:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    chunks: list[str] = []

    for cell in notebook.get("cells", []):
        source = cell.get("source", [])
        if isinstance(source, list):
            chunks.extend(source)
        elif isinstance(source, str):
            chunks.append(source)

        for output in cell.get("outputs", []):
            for key in ("text",):
                value = output.get(key)
                if isinstance(value, list):
                    chunks.extend(value)
                elif isinstance(value, str):
                    chunks.append(value)

            data = output.get("data", {})
            if isinstance(data, dict):
                for value in data.values():
                    if isinstance(value, list):
                        chunks.extend(str(item) for item in value)
                    elif isinstance(value, str):
                        chunks.append(value)

    return "\n".join(chunks)


def extract_model_name(text: str) -> str:
    direct = re.search(r'model_name\s*=\s*["\']([^"\']+)["\']', text)
    if direct:
        return direct.group(1)

    pretrained = re.search(r'from_pretrained\(\s*["\']([^"\']+)["\']', text)
    if pretrained:
        return pretrained.group(1)

    return "unknown"


def extract_eval_runs(text: str) -> list[dict[str, float]]:
    runs: list[dict[str, float]] = []

    for block in text.split("***** eval metrics *****")[1:]:
        metrics: dict[str, float] = {}

        for line in block.splitlines():
            match = re.search(r"([A-Za-z0-9_]+)\s*=\s*([0-9.]+)", line)
            if match:
                metrics[match.group(1)] = float(match.group(2))
            elif metrics and line.strip():
                break

        if metrics:
            runs.append(metrics)

    return runs


def build_rows() -> list[dict[str, str | float]]:
    rows: list[dict[str, str | float]] = []

    for path in sorted(NOTEBOOK_DIR.glob("*.ipynb")):
        text = notebook_text(path)
        runs = extract_eval_runs(text)
        model_name = extract_model_name(text)

        if runs:
            best_run = max(runs, key=lambda run: run.get("eval_f1", -1.0))
            row: dict[str, str | float] = {
                "notebook": path.name,
                "model_name": model_name,
                "best_eval_f1": best_run.get("eval_f1", ""),
                "eval_precision": best_run.get("eval_precision", ""),
                "eval_recall": best_run.get("eval_recall", ""),
                "eval_loss": best_run.get("eval_loss", ""),
                "epoch": best_run.get("epoch", ""),
                "runs_found": len(runs),
            }
        else:
            row = {
                "notebook": path.name,
                "model_name": model_name,
                "best_eval_f1": "",
                "eval_precision": "",
                "eval_recall": "",
                "eval_loss": "",
                "epoch": "",
                "runs_found": 0,
            }

        rows.append(row)

    rows.sort(key=lambda row: float(row["best_eval_f1"] or -1.0), reverse=True)
    return rows


def write_csv(rows: list[dict[str, str | float]]) -> None:
    fieldnames = [
        "notebook",
        "model_name",
        "best_eval_f1",
        "eval_precision",
        "eval_recall",
        "eval_loss",
        "epoch",
        "runs_found",
    ]

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(rows: list[dict[str, str | float]]) -> None:
    lines = [
        "# Model Results Summary",
        "",
        "| Rank | Notebook | Model | Best F1 | Precision | Recall | Eval Loss | Epoch |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]

    rank = 1
    for row in rows:
        if row["best_eval_f1"] == "":
            continue

        lines.append(
            "| {rank} | {notebook} | {model_name} | {best_eval_f1:.4f} | {eval_precision:.4f} | "
            "{eval_recall:.4f} | {eval_loss:.4f} | {epoch:.1f} |".format(
                rank=rank,
                notebook=row["notebook"],
                model_name=row["model_name"],
                best_eval_f1=float(row["best_eval_f1"]),
                eval_precision=float(row["eval_precision"]),
                eval_recall=float(row["eval_recall"]),
                eval_loss=float(row["eval_loss"]),
                epoch=float(row["epoch"]),
            )
        )
        rank += 1

    no_metrics = [row["notebook"] for row in rows if row["best_eval_f1"] == ""]
    if no_metrics:
        lines.extend(
            [
                "",
                "## No Recorded Eval Block Found",
                "",
                *[f"- {name}" for name in no_metrics],
            ]
        )

    OUTPUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    rows = build_rows()
    write_csv(rows)
    write_markdown(rows)

    print(f"Wrote {OUTPUT_CSV}")
    print(f"Wrote {OUTPUT_MD}")


if __name__ == "__main__":
    main()
