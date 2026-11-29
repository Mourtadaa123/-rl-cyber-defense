#!/usr/bin/env bash
set -euo pipefail

python scripts/benchmark_speed.py --config configs/base.yaml --steps 50000 --seed 42 "$@"
