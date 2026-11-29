# rl-cyber-defense

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Environment: MiniCAGE](https://img.shields.io/badge/Env-MiniCAGE%20(CybORG%2B%2B)-green.svg)](https://github.com/alan-turing-institute/CybORG_plus_plus)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230.svg)](pyproject.toml)

A reproducible reinforcement learning benchmark that trains a **PPO Blue defender** in **MiniCAGE (`CybORG++`)**, studies the **security vs. availability trade-off** by varying the restore cost, and evaluates robustness against **unseen attackers** (`B-Line`, `Meander`, and a learned PPO attacker).

> **Full Research Report**: See [docs/report.md](docs/report.md) for the complete analysis, methodology, and tables.

---

## Key Findings

- **RQ1 (Security–Availability Trade-off)**: As `restore_cost` scales from `0.00` to `4.00`, PPO slashes `Restore` actions nearly **7×** (`53.2% -> 8.0%`) by substituting `Decoy` (`28.9% -> 65.6%`) and `Analyse` (`1.3% -> 11.2%`), maintaining **`>= 99.0%` OpServer availability** with a modest rise in compromised hosts (`1.59 -> 2.34`).
- **RQ2 (Generalization & Exploitability)**: A `B-Line`-trained PPO defender transfers robustly to the `remove_bugs=False` legacy variant (`-244.85`, `99.5%` uptime), but degrades sharply against unseen `Meander` (`-693.11`, `5.45` compromised hosts) and is exploited more effectively by a best-response learned PPO attacker (`-200.42`) than static `Rule-Based` heuristics (`-165.26`).
- **RQ3 (Value of RL)**: Against `B-Line` (`restore_cost=1.0`, `5` seeds × `100` episodes), PPO (`-236.69`, IQM `-217.29`, `99.8%` uptime) beats `Sleep` (`-2271.26`), `Random` (`-1674.33`), and `Rule-Based React-Restore` (`-253.95`) while cutting restores nearly in half (`22.6` vs. `43.1`), though domain-engineered `Rule-Based React-Decoy` (`-78.37`) remains stronger at `100k` steps.

---

## Visual Results Gallery

| Learning Curves (5 Seeds vs. `B-Line`) | Security–Availability Trade-off (`restore_cost` Sweep) |
| :---: | :---: |
| ![Learning Curves](results/figures/learning_curves_bline.png) | ![Cost Trade-off](results/figures/cost_tradeoff.png) |

| Action Distribution Shift vs. `restore_cost` | Zero-Shot & Adaptive Generalization (RQ2) |
| :---: | :---: |
| ![Action Distribution](results/figures/action_distribution_vs_cost.png) | ![Generalization Heatmap](results/figures/generalization_heatmap.png) |

---

## Research Questions

| ID | Theme | Question |
| :--- | :--- | :--- |
| **RQ1** | **Security–Availability Trade-off** | As `restore_cost` increases, does PPO shift from `Restore` toward `Analyse`, `Decoy`, or `Remove`, and at what cost in compromised hosts? |
| **RQ2** | **Adversary Generalization** | Does a defender trained against `B-Line` remain effective against `Meander`, a learned PPO attacker trained as a best response, or scenario variants? |
| **RQ3** | **Value of RL** | Does a learned PPO policy outperform simple baselines (`Sleep`, `Random`, `Rule-Based`) across multi-seed evaluation? |

---

## Experimental Pipeline

```mermaid
flowchart LR
    CFG["YAML Configs<br/>(configs/*.yaml)"] --> ENV["MiniCAGE Wrapper<br/>(Gymnasium + restore_cost)"]
    ENV --> BASE["Baselines<br/>(Sleep / Random / Rule-Based)"]
    ENV --> PPO["PPO Defender &<br/>PPO Attacker"]
    BASE --> EVAL["Multi-Seed Evaluation<br/>(5 seeds, Bootstrap 95% CI, IQM)"]
    PPO --> EVAL
    EVAL --> RAW["Raw Logs<br/>(results/raw/*.csv)"]
    RAW --> VIZ["Publication Figures<br/>(results/figures/)"]
```

---

## Simulator Integration Notes (`MiniCAGE / CybORG++`)

This project uses the existing [`alan-turing-institute/CybORG_plus_plus`](https://github.com/alan-turing-institute/CybORG_plus_plus) simulator (`mini_CAGE/`) without modifying or re-implementing its dynamics:

1. **Configurable Restore Cost**: `SimplifiedCAGE` hardcodes a `-1` reward penalty inside `update_blue()` for valid `Restore` actions (`user0` restores are masked). Our Gymnasium wrapper (`src/env/minicage_wrapper.py`) dynamically re-weights this penalty (`reward + 1.0 - restore_cost`) only when a valid restore actually executes (`blue_success == 1`).
2. **Scripted Attackers (`B-Line` & `Meander`)**: Both `B_line_minimal` and `Meander_minimal` are provided by `mini_CAGE`. Because `Meander_minimal` is stateless and omits a `.reset()` method in `mini_CAGE/test_agent.py`, our loader safely guards resets across attackers.
3. **Topology**: `SimplifiedCAGE` models the 13-host, 3-subnet CAGE 2 enterprise network; short-horizon smoke tests (`episode_length: 20`) are used for fast pipeline validation.
4. **Calibrated Timesteps**: `configs/base.yaml` is calibrated from local Step 2 measurements (`282.3 steps/s` with `DummyVecEnv`, `n_envs=8`, `n_steps=256` on CPU -> `total_timesteps: 100,000`, `~5.9 min/seed`).

---

## Quickstart

### 1. Create Environment & Install Dependencies (Step 0)

```bash
conda create -n rl-cyber python=3.11 -y
conda activate rl-cyber

pip install -r requirements.txt
pip install -e .
```

Verify the installation, config schemas, and benchmark CLI:

```bash
ruff check .
pytest -v
python scripts/benchmark_speed.py --config configs/base.yaml --steps 50000 --seed 42 --dry-run
```

### 2. Install MiniCAGE Simulator (Step 1)

```bash
# Linux / macOS / WSL
bash scripts/setup_minicage.sh

# Windows PowerShell
powershell -ExecutionPolicy Bypass -File scripts/setup_minicage.ps1
```

### 3. Benchmark Local Speed (Step 2)

```bash
bash scripts/benchmark_speed.sh
# or on Windows PowerShell:
powershell -ExecutionPolicy Bypass -File scripts/benchmark_speed.ps1
```

Measured local PPO throughput (`Windows`, `8` CPUs, `seed=42`, `cpu`):

| Setup | Actual Steps | Wall-Clock Time | Throughput | Projected 5 Seeds (`100k` steps) |
| :--- | :---: | :---: | :---: | :---: |
| `DummyVecEnv` (`n_envs=1`, `n_steps=2048`) | `51,200` | `329.80 s` | `155.25 steps/s` | `~53.7 min` |
| `DummyVecEnv` (`n_envs=8`, `n_steps=256`) | `51,200` | `181.38 s` | `282.29 steps/s` | `~29.5 min` |

### 4. Launch the Real-Time Interactive Web Interface

Explore live episodes interactively (select any trained PPO checkpoint, baseline heuristic, or Manual human control, switch attackers between `B-Line`, `Meander`, `Random`, or `PPO Attacker`, adjust `restore_cost`, inspect the 13-host CAGE 2 topology live, and browse benchmark figures and CSV tables):

```bash
python -m src.web.server --open-browser
# Linux / macOS:
bash scripts/run_web.sh
# Windows PowerShell:
powershell -ExecutionPolicy Bypass -File scripts/run_web.ps1
```

Then open `http://127.0.0.1:8080/` in your browser.

---

Every evaluation script exports episode-level and seed-aggregated metrics to `results/raw/` and `results/tables/`:

- **Cumulative Episode Reward** (mean, std, IQM, 95% bootstrap CI across seeds)
- **Compromised Hosts** (mean and peak compromised host count per episode)
- **Service Availability** (operational server uptime / non-impacted step fraction)
- **Restore Count** (total valid `Restore` actions per episode)
- **Time to First Compromise** (steps before first host compromise)
- **Action Distribution** (`Sleep`, `Analyse`, `Decoy`, `Remove`, `Restore` proportions)

---

## Repository Structure

| Path | Role |
| :--- | :--- |
| `configs/` | All environment, PPO, cost-sweep, and seed parameters in YAML (never hardcoded) |
| `src/env/` | Gymnasium wrapper around `mini_CAGE` (`restore_cost` hook) and scenario loader |
| `src/agents/` | PPO defender, PPO attacker, and `Sleep` / `Random` / `Rule-Based` baselines |
| `src/training/` | Multi-seed PPO defender, best-response PPO attacker, and alternating training |
| `src/evaluation/` | Multi-seed evaluation, restore-cost sweep, generalization, and CI/IQM metrics |
| `src/viz/` | Learning curves, generalization heatmap, cost trade-off, and action distribution plots |
| `src/web/` | Local interactive HTTP server and single-page web UI for real-time episode visualization |
| `src/utils/` | Shared YAML config merging/validation and deterministic global seeding |
| `scripts/` | Cross-platform setup, speed benchmark, single-seed, and full reproduction runners (`run_all.sh` / `.ps1`) |
| `results/` | Raw CSV outputs (git-ignored), summary Markdown tables, and publication PNG figures |
| `docs/` | Problem formulation (`problem_definition.md`), limitations (`limitations.md`), and report (`report.md`) |
| `tests/` | Automated unit and config validation tests (`pytest`) |

---

## Roadmap

- [x] **Step 0**: Repository structure, `README.md`, MIT `LICENSE`, `CITATION.cff`, `requirements.txt`, YAML configs, CI, and benchmark CLI
- [x] **Step 1**: Clone `CybORG_plus_plus` (`mini_CAGE`) and run random-agent smoke test
- [x] **Step 2**: Measure local 50,000-step PPO speed benchmark and calibrate training timesteps
- [x] **Step 3**: Finalize `docs/problem_definition.md` and `docs/limitations.md`
- [x] **Step 4**: Implement and evaluate baselines (`Sleep`, `Random`, `Rule-Based`)
- [x] **Step 5**: Train PPO defender against `B-Line` across 5 seeds and plot learning curves
- [x] **Step 6**: Evaluate zero-shot generalization (`Meander`) and train best-response PPO attacker
- [x] **Step 7**: Run `restore_cost` sweep and plot security–availability trade-off
- [x] **Step 8**: Plot action distribution shift across `restore_cost`
- [x] **Step 9**: Finalize documentation, reproducible tables, and repository release

---

## Initial Benchmark Results (`restore_cost = 1.0`, `eval_seed = 9999`)

> Baselines: `100` episodes per pair. PPO Defender: `5` seeds (`[42, 101, 202, 303, 404]`, `100k` timesteps each) × `100` episodes = `500` episodes.

| Opponent | Agent | Reward (Mean ± SD) | IQM | 95% CI | Compromised | Availability | Restores | 1st Comp. |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `bline` | `sleep` | `-2271.26 ± 33.46` | `-2281.59` | `[-2277.06, -2264.22]` | `3.71` | `0.144` | `0.0` | `3.0` |
| `bline` | `random` | `-1674.33 ± 627.14` | `-1923.80` | `[-1795.70, -1546.71]` | `2.12` | `0.341` | `22.5` | `3.1` |
| `bline` | `rule_react_restore` | `-253.95 ± 124.11` | `-252.58` | `[-278.23, -229.85]` | `1.99` | `1.000` | `43.1` | `3.0` |
| `bline` | `ppo` (`5 seeds`) | `-236.69 ± 112.01` | `-217.29` | `[-246.52, -227.90]` | `1.97` | `0.998` | `22.6` | `3.0` |
| `bline` | `rule_react_decoy` | `-78.37 ± 38.77` | `-63.88` | `[-86.71, -71.19]` | `0.83` | `1.000` | `40.6` | `3.0` |
| `meander` | `sleep` | `-2122.79 ± 45.95` | `-2136.22` | `[-2132.21, -2114.08]` | `6.24` | `0.269` | `0.0` | `7.0` |
| `meander` | `random` | `-1665.25 ± 207.79` | `-1692.04` | `[-1705.67, -1624.58]` | `4.03` | `0.400` | `22.5` | `7.1` |
| `meander` | `rule_react_restore` | `-211.40 ± 91.90` | `-208.10` | `[-230.59, -193.51]` | `2.35` | `1.000` | `40.0` | `7.0` |
| `meander` | `rule_react_decoy` | `-163.05 ± 94.64` | `-141.47` | `[-182.62, -145.66]` | `2.24` | `1.000` | `34.6` | `7.0` |

### Generalization Results (RQ2, `restore_cost = 1.0`, `100` Episodes per Seed)

| Condition | Agent | Reward (Mean ± SD) | IQM | 95% CI | Compromised | Availability | Restores |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `meander` (Unseen) | `ppo` (`5 seeds`) | `-693.11 ± 411.27` | `-536.92` | `[-728.72, -659.06]` | `5.45` | `0.901` | `34.5` |
| `bline_legacy` (`remove_bugs=False`) | `ppo` (`5 seeds`) | `-244.85 ± 146.32` | `-223.87` | `[-257.73, -233.31]` | `1.97` | `0.995` | `28.0` |
| `bline_legacy` (`remove_bugs=False`) | `rule_react_decoy` | `-64.59 ± 18.50` | `-57.04` | `[-68.60, -61.10]` | `0.73` | `1.000` | `41.0` |
| `ppo_attacker` (Adaptive) | `ppo` (`5 seeds`) | `-200.42 ± 18.72` | `-194.30` | `[-202.02, -198.76]` | `0.96` | `1.000` | `11.1` |
| `ppo_attacker` (Adaptive) | `rule_react_decoy` | `-165.26 ± 19.61` | `-168.56` | `[-169.06, -161.54]` | `0.83` | `1.000` | `9.2` |
| `ppo_attacker` (Adaptive) | `rule_react_restore` | `-176.74 ± 16.13` | `-181.16` | `[-179.80, -173.26]` | `0.89` | `1.000` | `7.6` |

### Restore-Cost Sweep Results (RQ1, `PPO` `3` Seeds vs. `B-Line`, `100` Episodes/Seed)

| `restore_cost` | `ppo` Reward (Mean ± SD) | `ppo` Compromised | `ppo` Availability | `ppo` Restores | `rule_react_restore` Reward | `rule_react_decoy` Reward |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.00` | `-139.76 ± 85.89` | `1.59` | `1.000` | `53.2` | `-210.86` (`43.1` rest.) | `-37.80` (`40.6` rest.) |
| `0.25` | `-201.25 ± 93.22` | `1.82` | `0.998` | `36.1` | `-221.63` (`43.1` rest.) | `-47.94` (`40.6` rest.) |
| `0.50` | `-182.70 ± 61.07` | `1.74` | `1.000` | `49.8` | `-232.40` (`43.1` rest.) | `-58.09` (`40.6` rest.) |
| `1.00` | `-218.05 ± 70.18` | `1.90` | `1.000` | `25.2` | `-253.95` (`43.1` rest.) | `-78.37` (`40.6` rest.) |
| `2.00` | `-259.12 ± 191.38` | `1.74` | `0.991` | `37.7` | `-297.04` (`43.1` rest.) | `-118.94` (`40.6` rest.) |
| `4.00` | `-334.48 ± 180.91` | `2.34` | `0.990` | `7.8` | `-383.22` (`43.1` rest.) | `-200.08` (`40.6` rest.) |

### PPO Action Distribution Shift Across `restore_cost`

| `restore_cost` | Restore | Decoy | Remove | Analyse | Sleep |
| :---: | :---: | :---: | :---: | :---: | :---: |
| `0.00` | `53.2%` | `28.9%` | `16.5%` | `1.3%` | `0.1%` |
| `0.25` | `36.1%` | `46.5%` | `12.1%` | `5.3%` | `0.0%` |
| `0.50` | `49.8%` | `32.5%` | `13.5%` | `2.6%` | `1.6%` |
| `1.00` | `25.2%` | `50.0%` | `16.3%` | `8.6%` | `0.0%` |
| `2.00` | `37.7%` | `41.4%` | `13.2%` | `7.8%` | `0.0%` |
| `4.00` | `8.0%` | `65.6%` | `15.2%` | `11.2%` | `0.0%` |

---

## Citation

If you build upon this benchmark or use `MiniCAGE`, please cite:

```bibtex
@article{emerson2024cyborgplusplus,
  title   = {Cyborg++: An Enhanced Gym for the Development of Autonomous Cyber Agents},
  author  = {Emerson, Harry and Bates, Liz and Hicks, Chris and Mavroudis, Vasilios},
  journal = {arXiv preprint arXiv:2410.16324},
  year    = {2024}
}
```

## License

Released under the [MIT License](LICENSE).
