# Website Reverse Analyzer (Skill + Analyzer)

This repo contains:

- `website-analyzer/`: a Python CLI that downloads a site's frontend assets and produces reports.
- `skills/website-reverse-analyzer/`: a Codex skill wrapper that runs the analyzer and generates a beginner-friendly summary.

## Quickstart (Analyzer)

```bash
cd website-analyzer
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium

python3 run.py --url https://example.com --output ../output
```

## Quickstart (Skill scripts)

```bash
./skills/website-reverse-analyzer/scripts/run_website_analysis.sh --url https://example.com --output ./output
python3 ./skills/website-reverse-analyzer/scripts/explain_reverse_result.py --output-dir ./output --lang auto --user-text "reverse this site"
```

If you keep the mono-repo layout, `run_website_analysis.sh` auto-detects the sibling `website-analyzer/`.
Otherwise, set `WEBSITE_ANALYZER_REPO` or pass `--repo`.
