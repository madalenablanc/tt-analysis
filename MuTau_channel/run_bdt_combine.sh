#!/bin/bash
# Run the full MuTau BDT -> shapes -> datacard -> Combine chain once (no scanning).
# See BDT_COMBINE_FLOW.md for what each step does.
#
# Usage: bash run_bdt_combine.sh [TAG]
#   TAG   Combine -n tag / output file prefix (default: MuTau)
#
# Must be run from the MuTau_channel directory. Requires `root` and a sourced
# combine environment (`text2workspace.py`, `combine`) on PATH.

set -e

TAG="${1:-MuTau}"
DATACARD="datacards/mutau_bdt_shape.txt"

echo "============================================"
echo "  MuTau BDT + Combine pipeline (tag: ${TAG})"
echo "============================================"

for cmd in root text2workspace.py combine; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "ERROR: '$cmd' not found on PATH. Source your CMSSW/combine environment first."
        exit 1
    }
done
[ -f "$DATACARD" ] || { echo "ERROR: datacard not found: $DATACARD"; exit 1; }

echo ""
echo "--- 1. Training BDT ---"
root -l -b -q TMVAClassification.C 2>&1 | tee train_${TAG}.log
AUC=$(grep -o "ROC-integ.*: [0-9.]*" train_${TAG}.log | tail -1 | awk '{print $NF}')
[ -z "$AUC" ] && AUC="N/A"
echo "  AUC = $AUC"

echo ""
echo "--- 2. Applying BDT to all samples ---"
bash run_bdt_all.sh

echo ""
echo "--- 3. Building shape histograms ---"
root -l -b -q save_shapes.cpp

echo ""
echo "--- 4. Building workspace ---"
text2workspace.py "$DATACARD" -o "datacards/ws_${TAG}.root" -m 120

echo ""
echo "--- 5. AsymptoticLimits ---"
combine -M AsymptoticLimits "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" --cl 0.95 \
    > combine_${TAG}.log 2>&1
cat combine_${TAG}.log

echo ""
echo "--- 6. FitDiagnostics (best-fit signal strength) ---"
combine -M FitDiagnostics "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" --saveShapes --saveWithUncertainties \
    --rMin -1 --rMax 1000 \
    > fitdiag_${TAG}.log 2>&1
cat fitdiag_${TAG}.log

echo ""
echo "--- 7. Significance (observed) ---"
combine -M Significance "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" \
    > sig_obs_${TAG}.log 2>&1
cat sig_obs_${TAG}.log

echo ""
echo "--- 8. Significance (expected, Asimov) ---"
combine -M Significance "datacards/ws_${TAG}.root" \
    -m 120 -n "${TAG}_exp" -t -1 --expectSignal=1 \
    > sig_exp_${TAG}.log 2>&1
cat sig_exp_${TAG}.log

echo ""
echo "--- 9. Collecting results ---"
M2=$(grep  "Expected  2.5%" combine_${TAG}.log | awk '{print $NF}')
M1=$(grep  "Expected 16.0%" combine_${TAG}.log | awk '{print $NF}')
MED=$(grep "Expected 50.0%" combine_${TAG}.log | awk '{print $NF}')
P1=$(grep  "Expected 84.0%" combine_${TAG}.log | awk '{print $NF}')
P2=$(grep  "Expected 97.5%" combine_${TAG}.log | awk '{print $NF}')
OBS=$(grep "Observed Limit" combine_${TAG}.log | awk '{print $NF}')
SIG_OBS=$(grep "Significance:" sig_obs_${TAG}.log | awk '{print $NF}')
SIG_EXP=$(grep "Significance:" sig_exp_${TAG}.log | awk '{print $NF}')
MU_HAT=$(grep "Best fit r:" fitdiag_${TAG}.log | awk '{print $4}')

RESULTS="results_${TAG}.txt"
printf "%-8s | %-12s | %-12s | %-12s | %-12s | %-12s | %-12s | %-10s | %-10s | %-10s\n" \
    "AUC" "-2sigma" "-1sigma" "Expected" "+1sigma" "+2sigma" "Observed" "SigObs" "SigExp" "mu_hat" > "$RESULTS"
echo "---------+--------------+--------------+--------------+--------------+--------------+--------------+------------+------------+-----------" >> "$RESULTS"
printf "%-8s | %-12s | %-12s | %-12s | %-12s | %-12s | %-12s | %-10s | %-10s | %-10s\n" \
    "$AUC" "$M2" "$M1" "$MED" "$P1" "$P2" "$OBS" "$SIG_OBS" "$SIG_EXP" "$MU_HAT" >> "$RESULTS"

echo ""
echo "============================================"
echo "  Done. Summary:"
echo "============================================"
cat "$RESULTS"
echo ""
echo "Logs: train_${TAG}.log, combine_${TAG}.log, fitdiag_${TAG}.log, sig_obs_${TAG}.log, sig_exp_${TAG}.log"
echo "Workspace: datacards/ws_${TAG}.root"
