#!/usr/bin/env bash
set -euo pipefail

SEED="${1:-42}"
CONFIG="${2:-configs/base.yaml}"

echo "Running single-seed pipeline (seed=${SEED}, config=${CONFIG})..."
python -m src.training.train_defender --config "${CONFIG}" --seed "${SEED}"
python -m src.evaluation.evaluate --config "${CONFIG}" --seed "${SEED}" --opponents bline \
    --raw-out "results/raw/ppo_seed_${SEED}.csv" \
    --table-out "results/tables/ppo_seed_${SEED}.csv" \
    --md-out "results/tables/ppo_seed_${SEED}.md"
