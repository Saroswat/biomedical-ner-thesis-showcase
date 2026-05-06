# Research Summary

## Problem

The project studies named entity recognition on biomedical text, focusing on how transformer models can be fine-tuned or adapted for extracting entities such as DNA, RNA, proteins, cell lines, and cell types.

## Dataset

The notebooks center on the `JNLPBA` biomedical NER benchmark and use it to compare several transformer backbones.

## Model Families Included

- Bio_ClinicalBERT
- BioBERT
- DistilBERT
- PubMedBERT
- SciBERT
- biomedical RoBERTa

## Strongest Saved Results

Based on the extracted evaluation blocks from the notebooks:

1. `09_roberta_biomedical_finetuned_experiment.ipynb` -> `F1 0.7831`
2. `08_roberta_biomedical_experiment.ipynb` -> `F1 0.7809`
3. `03_biobert_experiment.ipynb` -> `F1 0.7731`

The strongest saved run in this repository therefore comes from the fine-tuned biomedical RoBERTa workflow.

## Repository Demo Framing

The local website presents the work as a controlled research demo:

- one primary model path for live demonstration
- a confidence-aware review layer
- public biomedical example sentences
- a clear boundary that the system is a research prototype, not a clinical decision system

## Supporting Files

- [../results/model_results_summary.md](../results/model_results_summary.md)
- [../artifacts/thesis.pdf](../artifacts/thesis.pdf)
- [live_demo_playbook.md](live_demo_playbook.md)
