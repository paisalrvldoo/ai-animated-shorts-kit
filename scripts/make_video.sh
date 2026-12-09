#!/usr/bin/env bash
# Run make_video without installing: ./scripts/make_video.sh plan stories/manul-chick/story.yaml
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}" exec "${PYTHON:-python3}" -m shorts.cli "$@"
