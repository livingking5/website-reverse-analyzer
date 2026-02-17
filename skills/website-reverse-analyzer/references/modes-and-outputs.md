# Modes And Outputs

## Mode Selection

- `quick`: Use for fast reconnaissance without downloading resources.
- `full`: Use for end-to-end analysis with reports and resource downloads.
- `download-only`: Use to archive fetched assets without analysis reports.
- `analyze-only`: Use to regenerate reports from an existing output directory.

## Common Flags

- `--wait-spa`: Wait for dynamic frontend rendering (React/Vue/Angular).
- `--delay`: Add fixed wait after page load for lazy content.
- `--timeout`: Increase for heavy sites or unstable network.
- `--allow-external-resources`: Include third-party CDN resources.
- `--mirror` + `--mirror-depth`: Build offline-restorable output.
- `--export-md`: Save rendered page as Markdown (`page.md`).

## Expected Output Files

- `report.md`: Human-readable reverse analysis report.
- `data.json`: Structured analysis output.
- `index.html`: Captured page HTML.
- `network_data.json`: Raw network requests/responses.
- `manifest.json`: Downloaded resource inventory.
- `page.md`: Optional Markdown export when enabled.
- `reverse_explained.md`: Beginner-friendly summary with inferred page components.

## Beginner Summary Generation

After analysis, generate the explanation file:

`python3 ./scripts/explain_reverse_result.py --output-dir <SAVE_DIR> --lang auto --user-text "<user request>"`

Key behavior:

- Auto-detect language from the user text (Chinese or English).
- Explain reverse-analysis results in plain language.
- Infer likely page components from `index.html` structure.
- Split APIs into likely business APIs vs telemetry/tracking APIs.

## Troubleshooting

- If Playwright browser fails to launch, run:
  `playwright install chromium`
- If import errors occur, run:
  `python3 -m pip install -r requirements.txt`
- If no framework is detected on SPA pages, re-run with:
  `--wait-spa --delay 3 --timeout 60000`
