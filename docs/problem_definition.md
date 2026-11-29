# Problem Definition

> **Status**: Finalized in **Step 3** prior to baseline evaluation and RL training.

---

## 1. MDP Formulation

| Element | Definition |
| :--- | :--- |
| **Agent** | Autonomous Blue defender (`PPO` policy or baseline controller) |
| **Environment** | `MiniCAGE` (`SimplifiedCAGE` from `alan-turing-institute/CybORG_plus_plus`, CAGE Challenge 2 enterprise scenario) |
| **Observations** | Continuous vector $o_t \in \mathbb{R}^{78}$ ($6 \times 13$ features across 13 hosts: recent scan/exploit activity, safety/compromise indicators, scan history $\{0, 1, 2\}$, and remaining decoy counts per host) |
| **Actions** | Discrete(53): `0` (`sleep`), `1..13` (`analyse_<host>`), `14..26` (`decoy_<host>`), `27..39` (`remove_<host>`), `40..52` (`restore_<host>`, with index `48` `restore_user0` masked out by the simulator) |
| **Reward** | $R_t = R_t^{\text{access}} + R_t^{\text{impact}} + R_t^{\text{restore}}$, where $R_t^{\text{restore}} = -c_{\text{restore}} \cdot \mathbb{I}[\text{valid restore executed}]$ via `MiniCAGEBlueEnv` |
| **Episode** | Fixed horizon $H = 100$ timesteps (`H = 20` for fast `tiny` pipeline smoke tests) |
| **Metrics** | Cumulative reward, compromised hosts, operational service availability, healthy host ratio, valid restore count, time to first compromise, Blue action distribution, and multi-seed IQM / 95% bootstrap CI |

---

## 2. Network Topology & Reward Weights (`MiniCAGE`)

The simulator models a 13-host, 3-subnet enterprise network (`HOSTS` in `mini_CAGE/minimal.py`):

| Subnet | Host Indices | Host Names | Priority / Access Penalty per Step | Notes |
| :--- | :---: | :--- | :---: | :--- |
| **Subnet 0 (`Enterprise`)** | `0..3` | `def`, `ent0`, `ent1`, `ent2` | Priority `2` (`-1.0` / step) | `ent0`/`ent1` pivot toward `ent2` and `opserv` |
| **Subnet 1 (`Operational`)** | `4..6` | `ophost0`, `ophost1`, `ophost2` | Priority `1` (`-0.1` / step) | Operational workstations |
| **Subnet 1 (`OpServer`)** | `7` | `opserv` | Priority `3` (`-1.0` access, **`-10.0` / step if impacted**) | Primary Red objective |
| **Subnet 2 (`User`)** | `8` | `user0` | Masked (`0.0`) | Red's permanent foothold (`restore_user0` disabled) |
| **Subnet 2 (`User`)** | `9..12` | `user1`, `user2`, `user3`, `user4` | Priority `1` (`-0.1` / step) | Initial entry targets |

### Blue Action Mechanics
- **`Sleep` (`0`)**: No-op (`0` direct action penalty).
- **`Analyse` (`1..13`)**: Reveals privileged Red compromises on the target host in Blue's safety features (`[1, 1]`).
- **`Decoy` (`14..26`)**: Deploys the highest-priority remaining decoy service on the target host (blocking compatible Red exploits until reset by a `Restore`).
- **`Remove` (`27..39`)**: Attempts to clear user-level Red sessions (5% stochastic failure rate); fails whenever Red already holds privileged access.
- **`Restore` (`40..52`, except `48`)**: Re-images the host, removing both user and privileged access, resetting `impacted`, and resetting host decoys. `SimplifiedCAGE` hardcodes `-1.0` in `update_blue()`; [minicage_wrapper.py](file:///C:/Users/MOURTADA/rl-cyber-defense/src/env/minicage_wrapper.py) re-scales this to `-restore_cost` whenever `blue_success == 1`.

---

## 3. Threat Models (Red Agents)

1. **`B-Line` (`B_line_minimal`)**: Scripted attacker taking a direct path (`user` -> `ent0/1` -> `ent2` -> `opserv`) to impact the Operational Server in minimal steps.
2. **`Meander` (`Meander_minimal`)**: Scripted attacker methodically scanning and compromising broader subnets before escalating toward `opserv`.
3. **`Random` (`RandomRedAgent`)**: Unstructured stochastic Red baseline sampling uniformly across all 56 Red action indices.
4. **Learned PPO Attacker (`PPOAttackerAgent`, Step 6)**: Best-response RL attacker trained directly against a frozen trained PPO Blue defender to test adversarial exploitability.

---

## 4. Research Questions & Testable Hypotheses

| ID | Research Question | Experimental Protocol | Falsifiable Hypothesis |
| :--- | :--- | :--- | :--- |
| **RQ1** | **Security–Availability Trade-off**: When `restore_cost` increases, does PPO replace `Restore` with `Analyse`, `Decoy`, or `Remove`, and at what cost in compromises? | Sweep `restore_cost` across `[0.0, 0.25, 0.5, 1.0, 2.0, 4.0]` ([cost_sweep.yaml](file:///C:/Users/MOURTADA/rl-cyber-defense/configs/cost_sweep.yaml)) across multiple seeds | Low cost favors frequent `Restore`; high cost reduces `Restore` share and increases `Decoy`/`Remove`/`Analyse` share, trading higher compromised-host duration for fewer disruption penalties. |
| **RQ2** | **Adversary & Variant Generalization**: Does a PPO defender trained against `B-Line` hold up against `Meander`, a learned PPO attacker, or a network/bug variant (`remove_bugs=False`)? | Zero-shot evaluation of `B-Line`-trained PPO defenders (`5` seeds) against `Meander`, `Random`, `remove_bugs=False`, and best-response `PPOAttackerAgent` | `B-Line`-trained policies degrade under `Meander` (broader lateral movement) and drop sharply against a best-response `PPOAttackerAgent` that exploits blind spots. |
| **RQ3** | **Value of RL over Simple Rules**: Does PPO outperform `Sleep`, `Random`, and `Rule-Based` baselines? | Evaluate all 3 baselines + 5-seed PPO under identical `eval_seed` (`100` episodes) using IQM and 95% bootstrap CIs | PPO outperforms `Sleep` and `Random` across all regimes, and beats or matches a fixed `Rule-Based` heuristic most clearly when `restore_cost != 1.0` where static rules cannot adapt. |

---

## 5. Exact Metric Definitions

For an episode $e$ of horizon $H$:
- **Cumulative Reward**: $G_e = \sum_{t=1}^{H} R_t$
- **Mean Compromised Hosts**: $\bar{C}_e = \frac{1}{H}\sum_{t=1}^{H} C_t$, where $C_t \in \{0, \dots, 12\}$ counts non-`user0` hosts with user or privileged Red access.
- **Operational Service Availability**: $A_e = \frac{1}{H}\sum_{t=1}^{H} (1 - \mathbb{I}[\text{impacted}_t[\text{opserv}] > 0]) \in [0, 1]$.
- **Healthy Host Fraction**: $\frac{1}{H}\sum_{t=1}^{H} \left(1 - \frac{C_t}{12}\right) \in [0, 1]$.
- **Restore Count**: Total valid `Restore` actions executed (`action_category == "restore"` and `blue_success == 1`).
- **Time to First Compromise**: First step $t \in \{1, \dots, H\}$ where $C_t > 0$ (censored at $H + 1$ if never compromised).
- **Action Distribution**: Normalized frequencies over `{sleep, analyse, decoy, remove, restore}` across episode steps.
- **Cross-Seed Aggregation**: Mean, standard deviation, median, Interquartile Mean (`IQM`), and 95% percentile bootstrap confidence intervals (`2000` resamples) via [metrics.py](file:///C:/Users/MOURTADA/rl-cyber-defense/src/evaluation/metrics.py).
