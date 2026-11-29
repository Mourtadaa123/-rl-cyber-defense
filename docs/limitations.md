# Methodological Limitations

> **Status**: Finalized in **Step 3** prior to baseline evaluation and RL training.

---

## 1. Simulator & Modeling Limitations

1. **Abstracted State-Transition Fidelity**:
   `MiniCAGE` (`SimplifiedCAGE` in `third_party/CybORG_plus_plus/mini_CAGE/minimal.py`) replaces packet-level emulation, service logs, and realistic OS processes with a compact vectorized transition table over 13 hosts. Findings measure algorithmic trade-offs in CAGE 2 rather than real enterprise SOC telemetry.

2. **Fixed 13-Host Network Topology**:
   `SimplifiedCAGE` hardcodes the 13-host, 3-subnet CAGE 2 enterprise graph (`# TODO: need to make compatible with different architectures` in `minimal.py`). Consequently:
   - The `"tiny"` configuration tests a shortened horizon (`episode_length: 20` vs `100`) rather than a smaller graph.
   - Structural generalization tests in RQ2 must evaluate exploit/decoy dynamics variants (e.g., `remove_bugs=False`) or wrapper-level perturbations unless the slower `Debugged_CybORG` backend is introduced.

3. **Wrapper-Level Restore Cost & Clean-Host Restore Penalty**:
   `SimplifiedCAGE.update_blue()` hardcodes `action_reward[valid] -= 1` for every valid `Restore` action (all hosts except masked `user0`), even when executed on an uncompromised host. [minicage_wrapper.py](file:///C:/Users/MOURTADA/rl-cyber-defense/src/env/minicage_wrapper.py) rescales this penalty (`raw_reward + 1.0 - restore_cost`) whenever `blue_success == 1` without modifying `mini_CAGE`. Because clean-host restores still incur `-restore_cost`, overly aggressive policies are penalized symmetrically.

4. **Partial Observability & Memoryless MLP Policy**:
   Green traffic triggers random scans on 50% of steps (`_process_state` in `minimal.py`), creating false-positive scan signals, while `Remove` has a 5% stochastic failure rate and fails against privileged Red sessions. Standard feedforward `MlpPolicy` PPO lacks recurrence (LSTM/GRU), limiting its ability to track long-horizon host state across steps where `Analyse` was not recently called.

5. **Best-Response Exploitability vs. Game-Theoretic Equilibrium**:
   Training `PPOAttackerAgent` against a frozen PPO defender measures worst-case best-response exploitability against a fixed policy. Unless iterated to convergence via multi-round alternating play (`alternating.py`), it does not represent a Nash equilibrium.

---

## 2. Computational & Reproducibility Constraints

6. **CPU Throughput & Budget Calibration**:
   Local Step 2 benchmarking (`Windows`, 8 CPUs, `seed=42`) measured `155.25 steps/s` with `DummyVecEnv(n_envs=1)` and `282.29 steps/s` with `DummyVecEnv(n_envs=8, n_steps=256)`. Parallel `SubprocVecEnv(8)` on Windows failed with `OpenBLAS error: Memory allocation still failed after 10 retries` when spawning 8 worker processes. Based on measured throughput, [base.yaml](file:///C:/Users/MOURTADA/rl-cyber-defense/configs/base.yaml) is calibrated to `100,000` timesteps (`~5.90 min/seed`, `~29.5 min` for 5 seeds). Asymptotic performance at `1M+` timesteps (as used in upstream `SB3_blue_training.py`) could differ if `100k` steps have not fully plateaued.

7. **Deterministic RNG Caveat in `SimplifiedCAGE`**:
   `SimplifiedCAGE` and `Meander_minimal` call global `np.random` (`np.random.choice`, `np.random.rand`) rather than per-instance `np.random.Generator` objects. While [seeding.py](file:///C:/Users/MOURTADA/rl-cyber-defense/src/utils/seeding.py) and `MiniCAGEBlueEnv.reset(seed=...)` control global RNG state at episode boundaries, any interleaved external `np.random` call inside the same process can alter stochastic outcomes.

8. **Upstream `remove_bugs=True` List Mutation**:
   In `mini_CAGE/minimal.py`, `default_host_exploits(remove_bug=True)` appends `'SQL'` to the module-level `HOST_EXPLOITS[11]` list on instantiation. The resulting exploit matrix assignment remains idempotent (`= 1`), so gameplay is unaffected, though running both `remove_bugs=True` and `remove_bugs=False` in the same Python process would contaminate `HOST_EXPLOITS[11]` unless executed in separate runs.
