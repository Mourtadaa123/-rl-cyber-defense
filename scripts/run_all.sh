#!/usr/bin/env bash
set -euo pipefail

export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"

echo "Running full reproducible benchmark suite..."
python -m src.evaluation.evaluate --config configs/base.yaml --seeds-config configs/seeds.yaml --baselines-only --opponents bline meander
python -m src.training.train_defender --config configs/base.yaml --seeds-config configs/seeds.yaml --eval-freq 10000 --eval-episodes 10 --overwrite-curves
python -m src.evaluation.evaluate --config configs/base.yaml --seeds-config configs/seeds.yaml --opponents bline --raw-out results/raw/ppo_bline_eval.csv --table-out results/tables/ppo_bline_summary.csv --md-out results/tables/ppo_bline_summary.md
python -m src.training.train_attacker --config configs/attacker.yaml --seeds-config configs/seeds.yaml --seed 42 --overwrite-curves
python -m src.evaluation.generalization --config configs/base.yaml --seeds-config configs/seeds.yaml
python -m src.evaluation.cost_sweep --config configs/base.yaml --sweep-config configs/cost_sweep.yaml --seeds-config configs/seeds.yaml
python -m src.viz.plot_learning_curves
python -m src.viz.plot_generalization_heatmap
python -m src.viz.plot_cost_tradeoff
python -m src.viz.plot_action_distribution
echo "All experiments and figures completed."
