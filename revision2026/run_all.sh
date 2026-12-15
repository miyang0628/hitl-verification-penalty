#!/usr/bin/env bash
# Reproduce all 2026 revision experiments. Run from revision2026/.
set -e
cd "$(dirname "$0")/scripts"
echo "[1/7] baseline check";       python3 model_core.py
echo "[2/7] service-level (A)";    python3 exp_A_servicelevel.py
echo "[3/7] stage migration (B)";  python3 exp_B_stages.py
echo "[4/7] policy-in-sim (C)";    python3 exp_C_sim.py
echo "[5/7] D/E/F experiments";    python3 exp_DEF.py
echo "[6/7] production scale (G)";  python3 exp_G_production.py
echo "[7/7] figures";              python3 make_figures.py; python3 make_fig_G.py
echo "Done. Results in ../results, figures in ../figures."
