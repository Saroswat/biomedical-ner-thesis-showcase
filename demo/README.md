# Demo Application

This folder contains the local website and automation scripts used to present the thesis work as a controlled live demo.

## Contents

- `run_thesis_demo_anywhere.ps1`
  - one-command setup and launch script
- `start_demo_site.ps1`
  - starts the local website server
- `thesis_demo_server.py`
  - serves the local website and API endpoints
- `biomedical_ner_safe_demo.py`
  - inference helper with confidence-based review flags
- `download_public_fallback_model.py`
  - caches the public fallback biomedical NER model locally
- `extract_notebook_metrics.py`
  - extracts model metrics from `../notebooks/` into `../results/`
- `site/`
  - frontend assets for the local website

## Quick Start

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File ".\demo\run_thesis_demo_anywhere.ps1"
```

## Runtime Modes

The website can run in two modes:

1. `fine_tuned_checkpoint`
   - uses your own thesis checkpoint from `demo/checkpoints/roberta_best`
2. `public_demo_fallback`
   - uses a downloaded public JNLPBA-trained biomedical NER model if the thesis checkpoint is absent

The site status endpoint reports which mode is active.

## Manual Commands

Regenerate results:

```powershell
& ".\demo\.venv\Scripts\python.exe" ".\demo\extract_notebook_metrics.py"
```

Download fallback model:

```powershell
& ".\demo\.venv\Scripts\python.exe" ".\demo\download_public_fallback_model.py"
```

Start only the site:

```powershell
powershell -ExecutionPolicy Bypass -File ".\demo\start_demo_site.ps1"
```
