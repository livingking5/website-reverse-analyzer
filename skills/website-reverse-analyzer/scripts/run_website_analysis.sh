#!/usr/bin/env bash
set -euo pipefail

DEFAULT_REPO=""
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Auto-detect a sibling `website-analyzer/` when this skill lives inside the same mono-repo.
if repo_candidate="$(cd "$script_dir/../../website-analyzer" 2>/dev/null && pwd)"; then
  if [[ -f "$repo_candidate/run.py" ]]; then
    DEFAULT_REPO="$repo_candidate"
  fi
fi

repo="${WEBSITE_ANALYZER_REPO:-$DEFAULT_REPO}"
url=""
mode="full"
output=""
wait_spa=0
delay=""
timeout=""
allow_external_resources=0
mirror=0
mirror_depth=""
export_md=0
verbose=0
dry_run=0

usage() {
  cat <<'EOF'
Run website reverse analysis with the website-analyzer project.

Usage:
  run_website_analysis.sh --url <target_url> --output <save_dir> [options]

Required:
  --url <url>                   Target website URL
  --output <path>               Save directory (required for non-quick modes)

Options:
  --mode <quick|full|download-only|analyze-only>  Analysis mode (default: full)
  --repo <path>                 Path to website-analyzer repo
  (env) WEBSITE_ANALYZER_REPO   Alternative to --repo; points to website-analyzer repo root
  --wait-spa                    Enable SPA wait strategy
  --delay <seconds>             Extra wait after load
  --timeout <ms>                Navigation timeout in milliseconds
  --allow-external-resources    Download external-domain resources
  --mirror                      Rewrite resources for offline mirror
  --mirror-depth <number>       Recursive mirror depth
  --export-md                   Export page content to Markdown
  --verbose                     Enable verbose analyzer logs
  --dry-run                     Validate imports only
  -h, --help                    Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --url)
      url="${2:-}"
      shift 2
      ;;
    --mode)
      mode="${2:-}"
      shift 2
      ;;
    --repo)
      repo="${2:-}"
      shift 2
      ;;
    --output)
      output="${2:-}"
      shift 2
      ;;
    --wait-spa)
      wait_spa=1
      shift
      ;;
    --delay)
      delay="${2:-}"
      shift 2
      ;;
    --timeout)
      timeout="${2:-}"
      shift 2
      ;;
    --allow-external-resources)
      allow_external_resources=1
      shift
      ;;
    --mirror)
      mirror=1
      shift
      ;;
    --mirror-depth)
      mirror_depth="${2:-}"
      shift 2
      ;;
    --export-md)
      export_md=1
      shift
      ;;
    --verbose)
      verbose=1
      shift
      ;;
    --dry-run)
      dry_run=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 1
      ;;
  esac
done

if [[ -z "$url" ]]; then
  echo "Missing required argument: --url" >&2
  usage
  exit 1
fi

if [[ -z "$repo" ]]; then
  echo "Missing website-analyzer repo path." >&2
  echo "Set --repo <path> or export WEBSITE_ANALYZER_REPO=<path>." >&2
  exit 1
fi

if [[ ! -d "$repo" || ! -f "$repo/run.py" ]]; then
  echo "Invalid repository path: $repo" >&2
  echo "Expected to find run.py under the repo root." >&2
  exit 1
fi

if [[ "$mode" != "quick" && "$mode" != "full" && "$mode" != "download-only" && "$mode" != "analyze-only" ]]; then
  echo "Invalid mode: $mode" >&2
  echo "Use one of: quick, full, download-only, analyze-only" >&2
  exit 1
fi

if [[ "$mode" == "quick" ]]; then
  :
elif [[ "$mode" == "analyze-only" ]]; then
  if [[ -z "$output" ]]; then
    echo "--output is required for analyze-only mode." >&2
    exit 1
  fi
  if [[ ! -f "$output/index.html" ]]; then
    echo "analyze-only expects existing $output/index.html" >&2
    exit 1
  fi
else
  if [[ -z "$output" ]]; then
    echo "--output is required for full/download-only modes." >&2
    exit 1
  fi
  mkdir -p "$output"
fi

command=(python3 run.py --url "$url")

case "$mode" in
  quick)
    command+=(--quick-scan)
    ;;
  full)
    command+=(--output "$output")
    ;;
  download-only)
    command+=(--output "$output" --download-only)
    ;;
  analyze-only)
    command+=(--output "$output" --analyze-only)
    ;;
esac

if [[ "$wait_spa" -eq 1 ]]; then
  command+=(--wait-spa)
fi
if [[ -n "$delay" ]]; then
  command+=(--delay "$delay")
fi
if [[ -n "$timeout" ]]; then
  command+=(--timeout "$timeout")
fi
if [[ "$allow_external_resources" -eq 1 ]]; then
  command+=(--allow-external-resources)
fi
if [[ "$mirror" -eq 1 ]]; then
  command+=(--mirror)
fi
if [[ -n "$mirror_depth" ]]; then
  command+=(--mirror-depth "$mirror_depth")
fi
if [[ "$export_md" -eq 1 ]]; then
  command+=(--export-md)
fi
if [[ "$verbose" -eq 1 ]]; then
  command+=(--verbose)
fi
if [[ "$dry_run" -eq 1 ]]; then
  command+=(--dry-run)
fi

echo "Repository: $repo"
echo "URL: $url"
echo "Mode: $mode"
if [[ -n "$output" ]]; then
  echo "Output: $output"
fi
echo "Running: ${command[*]}"

(
  cd "$repo"
  "${command[@]}"
)

if [[ -n "$output" ]]; then
  echo "Done. Output directory: $output"
fi
