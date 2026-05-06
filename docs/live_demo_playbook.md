# Thesis Presentation And Live Demo Playbook

## What To Present Live

Use only one model live: `RoBERTa_Fine_Tuned_for_biomedical_texts.ipynb`.

Why this one:
- It has the strongest saved result in the notebooks: `F1 = 0.7831`.
- Your current viva notebook is already RoBERTa-based, so the narrative stays consistent.
- Presenting one strong model is defensible. Presenting all models live is slow, risky, and dilutes the story.

## What To Keep As Evidence Only

Do not live-demo these notebooks:
- `Bio_Clinical_BERT.ipynb`
- `BioBERT.ipynb`
- `Distil_BERT.ipynb`
- `PUBmedBERT_base_uncased_abstract.ipynb`
- `SciBERT.ipynb`
- `Scibert_finetuned.ipynb`

Use them only for:
- one comparison table slide
- one methods slide
- backup questions during viva

## How To Reshape The Existing Notebooks

### `Saroswat_Master's_Thesis_VIVA_short_demo_for_RoBERTa.ipynb`

Replace the current structure with these sections:
1. `Title + objective`
2. `Why RoBERTa was selected`
3. `Saved model metrics summary`
4. `Load fine-tuned checkpoint only`
5. `Run inference on 3 curated public biomedical sentences`
6. `Show confidence score + human review decision`
7. `Failure case / uncertain case`
8. `Conclusion`

Remove from the live notebook:
- `!pip install ...`
- live training
- repeated sentence blocks
- repeated visualization functions
- any `wandb` interaction

Code-level changes to make in the training notebooks before any future rerun:
- set `report_to="none"` in `TrainingArguments`
- keep `eval_strategy="epoch"` and remove deprecated `evaluation_strategy`
- call both `trainer.save_model(...)` and `tokenizer.save_pretrained(...)`
- save the best live-demo checkpoint to `presentation_demo_pack/checkpoints/roberta_best`

### `visualize_the_original_and_preprocessed_JNLPBA_dataset.ipynb`

Keep only 2 or 3 visuals:
- one token/tag example
- one tokenizer alignment visual
- one compact dataset distribution visual

Move the rest to backup material. The current notebook is too large for a live demo.

### All Model Training Notebooks

Standardize each notebook with:
- a short opening markdown cell
- fixed seed
- explicit model name
- one final metrics cell
- one final conclusion markdown cell

Do not use these notebooks live unless an examiner asks for detail.

## Safe Advancements To Add

These fit your thesis theme and improve the credibility of the demo:

1. Confidence-based abstention
Route low-confidence entities to `human review` instead of pretending the prediction is certain.

2. Public, non-patient demo inputs
Use only public biomedical sentences. Do not demo on real clinical text.

3. Reproducibility settings
Set a fixed seed and remove all package installs from the notebook body.

4. Local checkpoint loading
Load a pre-saved fine-tuned model checkpoint. Do not retrain during the demo.

5. Offline-first setup
Cache the tokenizer and model on the presentation machine before the viva.

6. Explicit demo boundary
State that the system is a research prototype for biomedical NER, not a clinical decision system.

7. Human-in-the-loop review lane
Show a simple rule:
- confidence `>= threshold`: accept
- confidence `< threshold`: review

8. One known limitation example
Show one sentence where the model is uncertain or misses an entity. That makes the demo more credible, not weaker.

## Recommended Demo Flow

Target runtime: `4 to 6 minutes`

1. One slide on the problem and dataset.
2. One slide on model comparison.
3. One slide on why RoBERTa was selected.
4. Live demo:
   - load checkpoint
   - run 3 fixed public sentences
   - show extracted entities
   - show confidence and review flags
5. Final slide on limitations and safe human oversight.

## Operational Risks To Remove Before Presenting

Fix these before using the notebooks live:
- `wandb` login prompt
- package installation cells
- deprecated `evaluation_strategy` usage where present
- duplicated code cells
- encoding artifacts such as `TNF-Î±`
- training inside the demo notebook

## Files In This Presentation Pack

- `extract_notebook_metrics.py`
- `model_results_summary.csv`
- `model_results_summary.md`
- `biomedical_ner_safe_demo.py`
- `biomedical_demo_sentences.json`

## Suggested Spoken Framing

Use language close to this:

`I compared several transformer variants for biomedical named entity recognition on JNLPBA. For the live demonstration I use the strongest saved RoBERTa run, then I apply a simple safety layer that flags uncertain outputs for human review instead of overclaiming reliability.`

## Final Preparation Checklist

- Export the best fine-tuned checkpoint to `presentation_demo_pack/checkpoints/roberta_best`
- Run the demo script once on the exact machine you will present from
- Prepare one offline backup screenshot of the demo output
- Keep the comparison table and the dataset visuals as PDF or slide images
- Use fixed demo sentences only
