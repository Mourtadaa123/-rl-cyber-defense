$ErrorActionPreference = "Stop"

$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"

Write-Host "Running full reproducible benchmark suite..."
python -m src.evaluation.evaluate --config configs/base.yaml --seeds-config configs/seeds.yaml --baselines-only --opponents bline meander
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.training.train_defender --config configs/base.yaml --seeds-config configs/seeds.yaml --eval-freq 10000 --eval-episodes 10 --overwrite-curves
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.evaluation.evaluate --config configs/base.yaml --seeds-config configs/seeds.yaml --opponents bline --raw-out results/raw/ppo_bline_eval.csv --table-out results/tables/ppo_bline_summary.csv --md-out results/tables/ppo_bline_summary.md
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.training.train_attacker --config configs/attacker.yaml --seeds-config configs/seeds.yaml --seed 42 --overwrite-curves
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.evaluation.generalization --config configs/base.yaml --seeds-config configs/seeds.yaml
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.evaluation.cost_sweep --config configs/base.yaml --sweep-config configs/cost_sweep.yaml --seeds-config configs/seeds.yaml
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.viz.plot_learning_curves
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.viz.plot_generalization_heatmap
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.viz.plot_cost_tradeoff
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

python -m src.viz.plot_action_distribution
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "All experiments and figures completed."
