---
name: website-reverse-analyzer
description: Run local website reverse analysis and save results to a user-specified directory. Use when users ask to reverse or inspect a website frontend, extract tech stack/API endpoints, identify reconstructed page components, and get a beginner-friendly explanation in the user's language.
---

# Website Reverse Analyzer

## Overview

Keep the interaction minimal.
Ask only for target website URL and save directory, then run one command.

## Minimal Workflow

1. Ask for `URL` and `output path`.
2. Run:
   ```bash
   ./scripts/run_website_analysis.sh --url <URL> --output <SAVE_DIR>
   ```
3. Run:
   ```bash
   python3 ./scripts/explain_reverse_result.py --output-dir <SAVE_DIR> --lang auto --user-text "<original user request>"
   ```
4. Return core findings and output file paths.

## Default Behavior

- Default mode is `full`.
- Save directory is required in non-quick modes.
- Typical outputs in `<SAVE_DIR>`:
  - `report.md`
  - `data.json`
  - `index.html`
  - `network_data.json`
  - `manifest.json`
  - `reverse_explained.md`

## Optional Modes

- Quick scan:
  ```bash
  ./scripts/run_website_analysis.sh --url <URL> --mode quick
  ```
- Existing folder re-analysis:
  ```bash
  ./scripts/run_website_analysis.sh --url <URL> --mode analyze-only --output <SAVE_DIR>
  ```

## Environment Check

```bash
cd <REPO_ROOT>/website-analyzer
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

## Response Template

After run, report:
- URL and save path.
- Technical stack and API endpoint count.
- Reconstructed page components (what was detected on the page structure).
- A beginner-friendly explanation of what was reversed and what that means.
- Generated file paths, especially `reverse_explained.md`.
- Error fixes if failed.

## Language Rule

- Detect response language from the user's own message.
- If the user writes mainly Chinese, respond in Chinese.
- If the user writes mainly English, respond in English.
- Keep technical terms with simple plain-language explanations.
