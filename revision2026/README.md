# Revision 2026 — additional experiments

Experiments added for the JORS major revision (submission 265369507). Each script is
portable (resolves data and output paths relative to its own location) and uses fixed
random seeds. Run `exp_A_servicelevel.py` first; `exp_B_stages.py` and `exp_C_sim.py`
read its output.

## Referee comment → evidence map

| Referee point | Issue | Script | Result | Figure |
|---|---|---|---|---|
| R1.1 / R2.2 | 99.87% utilisation; need service level | exp_A_servicelevel.py | results/exp_A_servicelevel.json | figures/R1 |
| R1.4 / R2.1 | System-level bottleneck migration | exp_B_stages.py | results/exp_B_stages.json | figures/R2 |
| R1.6 / R2.3 | Optimised policy not in simulation | exp_C_sim.py | results/exp_C_sim.json | figures/R3 |
| R1.3 / R2.4 | Error-reduction function unjustified | exp_DEF.py | results/exp_D_errorfuncs.json | figures/R4 |
| R2.5 | Policy comparison needed | exp_DEF.py | results/exp_E_policy_compare.json | (manuscript Table 7) |
| R1.5 | Grid resolution + 12-reviewer scale | exp_DEF.py | results/exp_F_grid_scale.json | — |
| R2.6 | Strict stability + reproducibility | exp_A_servicelevel.py (staffing rule) | all | — |
| R1.5 / R2.2 | Production-scale (12-reviewer) full re-optimisation + sensitivity | exp_G_production.py | results/exp_G_production.json | figures/R5 |

## What each script does

- **model_core.py** — shared model; reproduces the published baseline exactly
  (f*=5.40, c*=2, E[S]=6.658, rho=0.9987) and the continuous task-level closed form.
- **exp_A_servicelevel.py** — replaces the stability-only staffing rule with a
  service-level rule (utilisation ceiling / waiting-time target) using an Allen–Cunneen
  M/G/c waiting approximation; re-optimises (x, c, f) under three service-level
  specifications. Guarantees strict stability (rho < rho_max < 1), answering R2.6.
- **exp_B_stages.py** — builds an explicit 8-stage pipeline and computes stage
  utilisations pre-AI, post-AI, and post-friction, showing the bottleneck migrates to
  Stage 6 and is fixed there. The bottleneck ratio is reviewer-count invariant.
- **exp_C_sim.py** — injects each optimised policy's implied E[S]* into the discrete-event
  M/G/c simulation (40 replications, 95% CI) and checks agreement with the analytic value.
- **exp_DEF.py** — (D) re-solves under four error-reduction forms; (E) compares five
  policies on common measures; (F) finer delegation grid, continuous closed form, and
  production scale (lambda=1.8 -> c*=12).
- **exp_G_production.py** — re-solves the full service-level joint program at the
  production load (lambda=1.8 -> c*=13 under rho<=0.85, 12 under rho<=0.90), sweeps the
  arrival rate, and runs a production-scale sensitivity analysis. Confirms the structural
  conclusions are scale-invariant (delegation-loss tasks stay human at both scales).
- **make_fig_G.py** — regenerates figure R5 (production scale).
- **make_figures.py** — regenerates figures R1–R4 from the result JSONs.

## Reproduce

```bash
pip install -r ../requirements.txt
python3 scripts/model_core.py
python3 scripts/exp_A_servicelevel.py
python3 scripts/exp_B_stages.py
python3 scripts/exp_C_sim.py
python3 scripts/exp_DEF.py
python3 scripts/make_figures.py
```

Or use the runner: `bash run_all.sh` from this directory.
