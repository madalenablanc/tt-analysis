#!/bin/bash
# Run the combined MuTau + TauTau BDT Combine analysis in a separate folder.
#
# Usage: bash run_combined_combine.sh [TAG]
#   TAG   Combine -n tag / output file prefix (default: MuTauTauTau)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

TAG="${1:-MuTauTauTau}"
DATACARD="datacards/mutau_tautau_bdt_combined.txt"
MUTAU_SHAPES="../MuTau_channel/MuTau_shapes.root"
TAUTAU_SHAPES="../TauTau_Channel/TauTau_shapes.root"

echo "=================================================="
echo "  Combined MuTau + TauTau BDT analysis (tag: ${TAG})"
echo "=================================================="

for cmd in text2workspace.py combine; do
    command -v "$cmd" >/dev/null 2>&1 || {
        echo "ERROR: '$cmd' not found on PATH. Source your CMSSW/combine environment first."
        exit 1
    }
done

[ -f "$DATACARD" ] || { echo "ERROR: datacard not found: $DATACARD"; exit 1; }
[ -f "$MUTAU_SHAPES" ] || { echo "ERROR: MuTau shapes not found: $MUTAU_SHAPES"; exit 1; }
[ -f "$TAUTAU_SHAPES" ] || { echo "ERROR: TauTau shapes not found: $TAUTAU_SHAPES"; exit 1; }

echo ""
echo "--- 1. Building combined workspace ---"
text2workspace.py "$DATACARD" -o "datacards/ws_${TAG}.root" -m 120

echo ""
echo "--- 2. AsymptoticLimits ---"
combine -M AsymptoticLimits "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" --cl 0.95 \
    > combine_${TAG}.log 2>&1
cat combine_${TAG}.log

echo ""
echo "--- 3. FitDiagnostics (best-fit signal strength) ---"
combine -M FitDiagnostics "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" --saveShapes --saveWithUncertainties \
    --rMin 0 --rMax 1000 \
    > fitdiag_${TAG}.log 2>&1
cat fitdiag_${TAG}.log

echo ""
echo "--- 4. Significance (observed) ---"
combine -M Significance "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" \
    > sig_obs_${TAG}.log 2>&1
cat sig_obs_${TAG}.log

echo ""
echo "--- 5. Significance (expected, Asimov) ---"
combine -M Significance "datacards/ws_${TAG}.root" \
    -m 120 -n "${TAG}_exp" -t -1 --expectSignal=1 \
    > sig_exp_${TAG}.log 2>&1
cat sig_exp_${TAG}.log

echo ""
echo "--- 6. Collecting results ---"
M2=$(grep  "Expected  2.5%" combine_${TAG}.log | awk '{print $NF}')
M1=$(grep  "Expected 16.0%" combine_${TAG}.log | awk '{print $NF}')
MED=$(grep "Expected 50.0%" combine_${TAG}.log | awk '{print $NF}')
P1=$(grep  "Expected 84.0%" combine_${TAG}.log | awk '{print $NF}')
P2=$(grep  "Expected 97.5%" combine_${TAG}.log | awk '{print $NF}')
OBS=$(grep "Observed Limit" combine_${TAG}.log | awk '{print $NF}')
SIG_OBS=$(grep "Significance:" sig_obs_${TAG}.log | awk '{print $NF}')
SIG_EXP=$(grep "Significance:" sig_exp_${TAG}.log | awk '{print $NF}')
MU_HAT=$(grep "Best fit r:" fitdiag_${TAG}.log | awk '{print $4}')
if [[ -z "$MU_HAT" ]]; then
    if grep -q "Fit failed." fitdiag_${TAG}.log; then
        MU_HAT="FIT_FAILED"
    else
        MU_HAT="N/A"
    fi
fi

RESULTS="results_${TAG}.txt"
printf "%-8s | %-12s | %-12s | %-12s | %-12s | %-12s | %-12s | %-10s | %-10s\n" \
    "-2sigma" "-1sigma" "Expected" "+1sigma" "+2sigma" "Observed" "SigObs" "SigExp" "r_hat" > "$RESULTS"
echo "---------+--------------+--------------+--------------+--------------+--------------+--------------+------------+----------" >> "$RESULTS"
printf "%-8s | %-12s | %-12s | %-12s | %-12s | %-12s | %-12s | %-10s | %-10s\n" \
    "$M2" "$M1" "$MED" "$P1" "$P2" "$OBS" "$SIG_OBS" "$SIG_EXP" "$MU_HAT" >> "$RESULTS"

echo ""
echo "=================================================="
echo "  Done. Summary:"
echo "=================================================="
cat "$RESULTS"
echo ""
echo "Logs: combine_${TAG}.log, fitdiag_${TAG}.log, sig_obs_${TAG}.log, sig_exp_${TAG}.log"
echo "Workspace: datacards/ws_${TAG}.root"
