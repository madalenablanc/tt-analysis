#!/bin/bash
# Run the full TauTau BDT -> shapes -> datacard -> Combine chain once.
# See BDT_COMBINE_FLOW.md for what each step does.
#
# Usage: bash run_bdt_combine.sh [OPTIONS] [TAG]
#   TAG               Combine -n tag / output file prefix (default: TauTau)
#   --through-shapes  Stop after building the shape ROOT file
#   --combine-only    Run only workspace + Combine steps using existing inputs
#
# Must be run from the TauTau_Channel directory. Requires `root`, `g++` and a
# sourced combine environment (`text2workspace.py`, `combine`) on PATH unless
# --through-shapes is used. In --combine-only mode only the Combine tools are required.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

STOP_AFTER_SHAPES=0
COMBINE_ONLY=0
TAG="TauTau"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --through-shapes)
            STOP_AFTER_SHAPES=1
            shift
            ;;
        --combine-only)
            COMBINE_ONLY=1
            shift
            ;;
        -h|--help)
            echo "Usage: bash run_bdt_combine.sh [OPTIONS] [TAG]"
            echo ""
            echo "Options:"
            echo "  --through-shapes  Run build + train + application + shape production, then stop"
            echo "  --combine-only    Run only workspace + Combine using existing datacard/shapes"
            echo "  -h, --help        Show this help message"
            echo ""
            echo "Examples:"
            echo "  bash run_bdt_combine.sh"
            echo "  bash run_bdt_combine.sh MyTag"
            echo "  bash run_bdt_combine.sh --through-shapes"
            echo "  bash run_bdt_combine.sh --through-shapes MyTag"
            echo "  bash run_bdt_combine.sh --combine-only"
            echo "  bash run_bdt_combine.sh --combine-only MyTag"
            exit 0
            ;;
        -*)
            echo "ERROR: unknown option '$1'"
            exit 1
            ;;
        *)
            TAG="$1"
            shift
            ;;
    esac
done

DATACARD="datacards/tautau_bdt_shape.txt"
SHAPES_FILE="TauTau_shapes.root"

if [[ "$STOP_AFTER_SHAPES" -eq 1 && "$COMBINE_ONLY" -eq 1 ]]; then
    echo "ERROR: --through-shapes and --combine-only cannot be used together"
    exit 1
fi

echo "============================================"
echo "  TauTau BDT + Combine pipeline (tag: ${TAG})"
echo "============================================"

if [[ "$COMBINE_ONLY" -eq 0 ]]; then
    for cmd in root g++ python3; do
        command -v "$cmd" >/dev/null 2>&1 || {
            echo "ERROR: '$cmd' not found on PATH. Source your CMSSW/combine environment first."
            exit 1
        }
    done
fi

if [[ "$STOP_AFTER_SHAPES" -eq 0 || "$COMBINE_ONLY" -eq 1 ]]; then
    for cmd in text2workspace.py combine; do
        command -v "$cmd" >/dev/null 2>&1 || {
            echo "ERROR: '$cmd' not found on PATH. Source your CMSSW/combine environment first."
            exit 1
        }
    done
    [ -f "$DATACARD" ] || { echo "ERROR: datacard not found: $DATACARD"; exit 1; }
fi

if [[ "$COMBINE_ONLY" -eq 0 ]]; then
    echo ""
    echo "--- 1. Building BDT executables ---"
    make -B core

    echo ""
    echo "--- 2. Training BDT ---"
    ./TMVAClassification 2>&1 | tee train_${TAG}.log
    AUC=$(grep -o "ROC-integ.*: [0-9.]*" train_${TAG}.log | tail -1 | awk '{print $NF}')
    [ -z "$AUC" ] && AUC="N/A"
    echo "  AUC = $AUC"

    echo ""
    echo "--- 3. Applying BDT to all samples ---"
    python3 apply_bdt.py

    # apply_bdt.py also writes bdt_output.png/pdf using physical event weights.
    # plot_bdt_norm is a separate legacy training diagnostic.

    echo ""
    echo "--- 5. Building Combine shapes (save_shapes) ---"
    make -B save_shapes
    ./save_shapes

    if [[ "$STOP_AFTER_SHAPES" -eq 1 ]]; then
        echo ""
        echo "============================================"
        echo "  Stopped after shape production"
        echo "============================================"
        echo "Created TauTau_shapes.root via save_shapes and skipped workspace/combine steps."
        exit 0
    fi
else
    AUC="N/A"
    echo ""
    echo "--- Combine-only mode: using existing datacard/shapes ---"
    if [[ ! -f "$SHAPES_FILE" ]]; then
        echo "ERROR: required shapes file not found: $SCRIPT_DIR/$SHAPES_FILE"
        echo "Run 'bash run_bdt_combine.sh --through-shapes' first to create it."
        exit 1
    fi
fi

echo ""
echo "--- 6. Building workspace ---"
text2workspace.py "$DATACARD" -o "datacards/ws_${TAG}.root" -m 120

echo ""
echo "--- 7. AsymptoticLimits ---"
combine -M AsymptoticLimits "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" --cl 0.95 \
    > combine_${TAG}.log 2>&1
cat combine_${TAG}.log

echo ""
echo "--- 8. FitDiagnostics (best-fit signal strength) ---"
combine -M FitDiagnostics "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" --saveShapes --saveWithUncertainties \
    --rMin 0 --rMax 1000 \
    > fitdiag_${TAG}.log 2>&1
cat fitdiag_${TAG}.log

echo ""
echo "--- 9. Significance (observed) ---"
combine -M Significance "datacards/ws_${TAG}.root" \
    -m 120 -n "$TAG" \
    > sig_obs_${TAG}.log 2>&1
cat sig_obs_${TAG}.log

echo ""
echo "--- 10. Significance (expected, Asimov) ---"
combine -M Significance "datacards/ws_${TAG}.root" \
    -m 120 -n "${TAG}_exp" -t -1 --expectSignal=1 \
    > sig_exp_${TAG}.log 2>&1
cat sig_exp_${TAG}.log

echo ""
echo "--- 11. Collecting results ---"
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
if [[ "$COMBINE_ONLY" -eq 0 ]]; then
    echo "Plots: bdt_output.png, bdt_output.pdf; audit: bdt_yields.json"
    echo ""
    echo "Logs: train_${TAG}.log, combine_${TAG}.log, fitdiag_${TAG}.log, sig_obs_${TAG}.log, sig_exp_${TAG}.log"
else
    echo "Logs: combine_${TAG}.log, fitdiag_${TAG}.log, sig_obs_${TAG}.log, sig_exp_${TAG}.log"
fi
echo "Workspace: datacards/ws_${TAG}.root"
