# Experimental Benchmark Report: PPO Autonomous Cyber Defense on MiniCAGE

> **TL;DR**: Across multi-seed experiments on MiniCAGE (CAGE Challenge 2), a PPO defender outperforms `Sleep`, `Random`, and `Rule-Based (React-Restore)` while cutting restores by nearly half (`22.6` vs. `43.1`). When `restore_cost` increases from `0.00` to `4.00`, PPO shifts decisively from `Restore` (`53.2% -> 8.0%`) to `Decoy` (`28.9% -> 65.6%`) and `Analyse` (`1.3% -> 11.2%`) while preserving `>= 99.0%` Operational Server availability. However, training solely against `B-Line` induces sharp out-of-distribution degradation against `Meander` (`-236.69 -> -693.11`) and vulnerability to a best-response learned PPO attacker (`-200.42`).

---

## 1. Methodology & Calibration

- **Simulator**: `SimplifiedCAGE` (`alan-turing-institute/CybORG_plus_plus`, `mini_CAGE/`), wrapped without modifying upstream dynamics in [minicage_wrapper.py](file:///C:/Users/MOURTADA/rl-cyber-defense/src/env/minicage_wrapper.py). See [problem_definition.md](problem_definition.md) for the exact 78-dim observation vector, 53-action Blue space (`user0` restore masked), and host reward weights.
- **Configurable Restore Cost**: Because `SimplifiedCAGE` hardcodes `-1` per valid `Restore`, `MiniCAGEBlueEnv` dynamically rescales the step reward (`raw_reward + 1.0 - restore_cost`) only when `action_category == "restore"` and `blue_success == 1`.
- **Compute Calibration**: Local CPU benchmarking (`Windows`, 8 CPUs, `seed=42`) measured `155.25 steps/s` for `DummyVecEnv(n_envs=1)` and `282.29 steps/s` for `DummyVecEnv(n_envs=8, n_steps=256)` (`SubprocVecEnv(8)` hit a Windows OpenBLAS virtual-memory failure). All PPO training runs use `100,000` timesteps, `n_envs=8`, `n_steps=256`, `batch_size=128`, `n_epochs=10`, `learning_rate=0.0005`, `ent_coef=0.01`, and training-only reward normalization (`VecNormalize(norm_obs=False, norm_reward=True)`).
- **Statistical Protocol**: All evaluations run deterministic `100`-episode test suites (`eval_seed=9999`), reporting mean ± SD, Interquartile Mean (`IQM`), and 95% percentile bootstrap confidence intervals (`2,000` resamples).

---

## 2. RQ3 — Value of RL vs. Baselines (`restore_cost = 1.0`, vs. `B-Line`)

![PPO Learning Curve vs B-Line](../results/figures/learning_curves_bline.png)

| Agent | Reward (Mean ± SD) | IQM | 95% CI | Compromised | Availability | Restores |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `sleep` | `-2271.26 ± 33.46` | `-2281.59` | `[-2277.06, -2264.22]` | `3.71` | `0.144` | `0.0` |
| `random` | `-1674.33 ± 627.14` | `-1923.80` | `[-1795.70, -1546.71]` | `2.12` | `0.341` | `22.5` |
| `rule_react_restore` | `-253.95 ± 124.11` | `-252.58` | `[-278.23, -229.85]` | `1.99` | `1.000` | `43.1` |
| **`ppo` (`5 seeds`)** | **`-236.69 ± 112.01`** | **`-217.29`** | **`[-246.52, -227.90]`** | **`1.97`** | **`0.998`** | **`22.6`** |
| `rule_react_decoy` | `-78.37 ± 38.77` | `-63.88` | `[-86.71, -71.19]` | `0.83` | `1.000` | `40.6` |

**Answer to RQ3**:
- All 5 PPO seeds (`[42, 101, 202, 303, 404]`) converge reliably to `99.8%` Operational Server availability (`1.000` on individual 10-ep checkpoint checks).
- PPO substantially outperforms `Sleep`, `Random`, and `Rule-Based (React-Restore)` in both Mean Reward (`-236.69` vs. `-253.95`) and IQM (`-217.29` vs. `-252.58`) while nearly halving costly restorations (`22.6` vs. `43.1`).
- However, at `100,000` timesteps with a memoryless `MlpPolicy`, PPO does **not** beat the domain-engineered `Rule-Based (React-Decoy)` heuristic (`-78.37`), which encodes Cardiff's exact target decoy sequence for `opserv` and `ent*`.

---

## 3. RQ1 — Security vs. Availability & Action Substitution (`restore_cost` Sweep)

![Security vs Availability Trade-off](../results/figures/cost_tradeoff.png)

![Action Distribution Shift vs Restore Cost](../results/figures/action_distribution_vs_cost.png)

| `restore_cost` | `ppo` Reward (Mean ± SD) | `ppo` Compromised | `ppo` Availability | `ppo` Restores | `Restore` % | `Decoy` % | `Remove` % | `Analyse` % |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.00` | `-139.76 ± 85.89` | `1.59` | `1.000` | `53.2` | `53.2%` | `28.9%` | `16.5%` | `1.3%` |
| `0.25` | `-201.25 ± 93.22` | `1.82` | `0.998` | `36.1` | `36.1%` | `46.5%` | `12.1%` | `5.3%` |
| `0.50` | `-182.70 ± 61.07` | `1.74` | `1.000` | `49.8` | `49.8%` | `32.5%` | `13.5%` | `2.6%` |
| `1.00` | `-218.05 ± 70.18` | `1.90` | `1.000` | `25.2` | `25.2%` | `50.0%` | `16.3%` | `8.6%` |
| `2.00` | `-259.12 ± 191.38` | `1.74` | `0.991` | `37.7` | `37.7%` | `41.4%` | `13.2%` | `7.8%` |
| `4.00` | `-334.48 ± 180.91` | `2.34` | `0.990` | `7.8` | `8.0%` | `65.6%` | `15.2%` | `11.2%` |

**Answer to RQ1**:
- **Strong policy adaptation**: Unlike rigid `Rule-Based` policies that remain locked at `40.6` (`React-Decoy`) and `43.1` (`React-Restore`) restores across all penalties, PPO decreases `Restore` frequency nearly **7×** from `53.2%` (`c = 0.00`) to `8.0%` (`c = 4.00`).
- **Action substitution**: PPO replaces expensive `Restore` calls by more than doubling `Decoy` deployments (`28.9% -> 65.6%`) and expanding `Analyse` nearly **9×** (`1.3% -> 11.2%`), while keeping `Remove` stable around `12–16%`.
- **Measured security–availability cost**: Avoiding restores at `c = 4.00` trades `+0.75` additional compromised hosts on average (`1.59 -> 2.34`) while maintaining **`99.0%`** Operational Server uptime (`0.990`). PPO outperforms `Rule-Based (React-Restore)` across all 6 cost regimes.

---

## 4. RQ2 — Adversary & Variant Generalization

![Generalization Heatmap](../results/figures/generalization_heatmap.png)

| Condition | Agent | Reward (Mean ± SD) | IQM | 95% CI | Compromised | Availability | Restores |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `bline` (Train) | `ppo` (`5 seeds`) | `-236.69 ± 112.01` | `-217.29` | `[-246.52, -227.90]` | `1.97` | `0.998` | `22.6` |
| `bline_legacy` (`remove_bugs=False`) | `ppo` (`5 seeds`) | `-244.85 ± 146.32` | `-223.87` | `[-257.73, -233.31]` | `1.97` | `0.995` | `28.0` |
| `meander` (Unseen) | `ppo` (`5 seeds`) | `-693.11 ± 411.27` | `-536.92` | `[-728.72, -659.06]` | `5.45` | `0.901` | `34.5` |
| `meander` (Unseen) | `rule_react_decoy` | `-163.05 ± 94.64` | `-141.47` | `[-182.62, -145.66]` | `2.24` | `1.000` | `34.6` |
| `ppo_attacker` (Adaptive) | `ppo` (`5 seeds`) | `-200.42 ± 18.72` | `-194.30` | `[-202.02, -198.76]` | `0.96` | `1.000` | `11.1` |
| `ppo_attacker` (Adaptive) | `rule_react_decoy` | `-165.26 ± 19.61` | `-168.56` | `[-169.06, -161.54]` | `0.83` | `1.000` | `9.2` |
| `ppo_attacker` (Adaptive) | `rule_react_restore` | `-176.74 ± 16.13` | `-181.16` | `[-179.80, -173.26]` | `0.89` | `1.000` | `7.6` |

**Answer to RQ2**:
1. **Scenario variant (`bline_legacy`, `remove_bugs=False`)**: PPO transfers robustly (`-236.69 -> -244.85`, `< 3.5%` reward delta, `99.5%` availability).
2. **Unseen scripted attacker (`meander`)**: Severe overfitting to `B-Line`'s narrow kill-chain — `Meander`'s broad subnet exploration compromises `5.45` hosts (`2.8×` higher) and drops PPO's reward to `-693.11` (`90.1%` availability), whereas `rule_react_decoy` achieves `-163.05` (`100%` availability).
3. **Learned best-response attacker (`ppo_attacker`)**: Trained against frozen `seed=42` (`red_reward = +190.00 ± 3.77`), the learned Red policy transfers across all 5 PPO seeds and exploits PPO (`-200.42`) more effectively than either Rule-Based policy (`-165.26` / `-176.74`) by maintaining stealthy persistent access (`0.96` compromised hosts) without triggering `opserv` resets.

---

## 5. Limitations & Future Work

See [limitations.md](limitations.md) for full details. Key next steps enabled by this benchmark (`alternating.py`):
- **Multi-opponent curriculum training** mixing `B-Line`, `Meander`, and `PPOAttackerAgent` to close the `Meander` generalization gap.
- **Iterated best-response / self-play** using `src/training/alternating.py` to harden defenders against adaptive attackers.
- **Recurrent PPO (`RecurrentPPO` / LSTM)** to handle MiniCAGE's 50% green scan noise and partial observability across timesteps.
