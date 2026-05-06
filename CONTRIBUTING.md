# Contributing

This repository is primarily a thesis showcase and reproducibility package, so contributions should stay tightly aligned with that scope.

## Good Contributions

- documentation fixes
- repository organization improvements
- local demo usability improvements
- reproducibility fixes for scripts and setup
- bug fixes that preserve the thesis record

## Please Avoid

- rewriting the thesis claims without evidence
- replacing notebooks with incompatible workflows
- committing large model checkpoints
- committing virtual environments, caches, or temporary outputs
- mixing unrelated biomedical datasets into the existing results tables without clearly labeling them

## Repository Conventions

- keep the original experiment logic recognizable
- prefer adding documentation or wrapper scripts over rewriting the thesis notebooks
- treat `results/model_results_summary.*` as generated outputs from `demo/extract_notebook_metrics.py`
- keep checkpoint directories local only under `demo/checkpoints/`

## Local Workflow

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File ".\demo\run_thesis_demo_anywhere.ps1" -SetupOnly
```

If you edit result extraction logic, regenerate:

```powershell
& ".\demo\.venv\Scripts\python.exe" ".\demo\extract_notebook_metrics.py"
```

## Pull Request Guidance

- explain what changed
- explain why the change helps the repository
- call out whether the change affects thesis interpretation, demo behavior, or only presentation/docs
