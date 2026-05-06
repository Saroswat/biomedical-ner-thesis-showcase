# Biomedical NER Thesis Showcase

Repository package for the master's thesis:

**Fine-tuning and Leveraging Large Language Models for Named Entity Recognition on Biomedical Text: A Safe Human-AI Collaboration Approach**

This repository turns the thesis deliverables into a cleaner, GitHub-ready structure with:

- the core experiment notebooks
- the thesis PDF and viva slides
- extracted model comparison results
- a local presentation website for live biomedical NER demos
- reproducibility and demo automation scripts

![RoBERTa Fine-Tuning Flowchart](assets/figures/roberta_finetuning_flowchart.png)

## Repository Highlights

- `RoBERTa` is the strongest saved model family in the current notebook outputs.
- The repository includes a local demo website with a safety layer that flags uncertain outputs for human review.
- The original thesis workspace is intentionally not mirrored in full; personal/admin documents and oversized local runtime artifacts are excluded.

## Key Results

The extracted notebook results currently rank the top saved runs as:

1. `09_roberta_biomedical_finetuned_experiment.ipynb` -> `F1 0.7831`
2. `08_roberta_biomedical_experiment.ipynb` -> `F1 0.7809`
3. `03_biobert_experiment.ipynb` -> `F1 0.7731`

Full comparison tables:

- [results/model_results_summary.csv](results/model_results_summary.csv)
- [results/model_results_summary.md](results/model_results_summary.md)

## Quick Start

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File ".\demo\run_thesis_demo_anywhere.ps1"
```

This will:

- create or reuse the demo virtual environment
- install the Python dependencies
- regenerate the notebook metrics summary
- use the thesis checkpoint if one is present in `demo/checkpoints/roberta_best`
- otherwise download and use a public JNLPBA-trained fallback model
- start the local thesis demo site
- open the browser

The site runs at:

- [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Repository Structure

```text
biomedical-ner-thesis-showcase/
|-- artifacts/
|-- assets/
|-- demo/
|-- docs/
|-- notebooks/
`-- results/
```

Directory guide:

- [artifacts/](artifacts): thesis PDF and viva slide deck
- [assets/](assets): figures used for documentation and presentation
- [demo/](demo): local web demo, setup scripts, and inference utilities
- [docs/](docs): repository notes, demo playbook, and research summary
- [notebooks/](notebooks): curated thesis notebooks with repository-safe names
- [results/](results): extracted model comparison outputs

## Core Materials

- [artifacts/thesis.pdf](artifacts/thesis.pdf)
- [artifacts/viva_slides.pptx](artifacts/viva_slides.pptx)
- [notebooks/README.md](notebooks/README.md)
- [docs/research_summary.md](docs/research_summary.md)
- [docs/live_demo_playbook.md](docs/live_demo_playbook.md)
- [demo/README.md](demo/README.md)

## Checkpoint Handling

The repository does **not** commit large model weights.

Expected local thesis checkpoint location:

- `demo/checkpoints/roberta_best`

If that directory is absent, the demo launcher falls back to a public JNLPBA-trained biomedical NER model and marks the runtime mode accordingly.

## Publication Scope

Included:

- thesis-facing notebooks
- thesis PDF
- viva slides
- demo website and scripts
- extracted results

Excluded by design:

- personal university/admin files
- large local caches and virtual environments
- heavyweight model checkpoints
- the original large MP4 presentation recording

## Citation

See [CITATION.cff](CITATION.cff) for repository and thesis citation metadata.
