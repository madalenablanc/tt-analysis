#!/usr/bin/env bash
#
# Merge the TauTau phase-1 chunks into one ROOT file per sample.
# The phase-0 and phase-1 chunk files are read-only inputs and are never removed.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE="/eos/user/m/mblancco/samples_2018_tautau"
OUTPUT_DIR="${BASE}/final_samples"
OVERWRITE=0

usage() {
    cat <<EOF
Usage: $(basename "$0") [--overwrite] [data|qcd|dy|ttjets|dy_cr|ttjets_cr ...]

With no sample arguments, all four samples are merged.
Existing merged files are protected unless --overwrite is supplied.
EOF
}

samples=()
while (($#)); do
    case "$1" in
        --overwrite)
            OVERWRITE=1
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        data|qcd|dy|ttjets|dy_cr|ttjets_cr)
            samples+=("$1")
            ;;
        *)
            echo "ERROR: unknown argument: $1" >&2
            usage >&2
            exit 2
            ;;
    esac
    shift
done

if ((${#samples[@]} == 0)); then
    samples=(data qcd dy ttjets)
fi

if ! command -v hadd >/dev/null 2>&1; then
    echo "ERROR: hadd is not available. Set up ROOT before running this script." >&2
    exit 1
fi

mkdir -p "${OUTPUT_DIR}"

sample_prefix() {
    case "$1" in
        data) echo "DadosTauPD_2018_UL_skimmed_TauTau_cuts_" ;;
        qcd) echo "QCDTauPD_2018_UL_skimmed_TauTau_cuts_" ;;
        dy) echo "DYTauSel_2018_UL_skimmed_TauTau_cuts_" ;;
        ttjets) echo "ttJets_2018_UL_skimmed_TauTau_cuts_" ;;
        dy_cr) echo "DY_2018_UL_TauTau_CR_all_" ;;
        ttjets_cr) echo "ttJets_2018_UL_TauTau_CR_all_" ;;
    esac
}

sample_source_dir() {
    case "$1" in
        dy_cr|ttjets_cr) echo "${BASE}/fase1_cr_rdf" ;;
        *) echo "${BASE}/fase1_rdf" ;;
    esac
}

sample_list() {
    case "$1" in
        data|qcd) echo "${SCRIPT_DIR}/Tau_2018_UL.txt" ;;
        dy) echo "${SCRIPT_DIR}/DY_2018_UL.txt" ;;
        ttjets) echo "${SCRIPT_DIR}/ttJets_2018_UL.txt" ;;
        dy_cr) echo "${SCRIPT_DIR}/DY_2018_UL.txt" ;;
        ttjets_cr) echo "${SCRIPT_DIR}/ttJets_2018_UL.txt" ;;
    esac
}

sample_output() {
    case "$1" in
        data) echo "${OUTPUT_DIR}/Data_2018_UL_TauTau_TauPD_merged.root" ;;
        qcd) echo "${OUTPUT_DIR}/QCD_2018_UL_TauTau_TauPD_merged.root" ;;
        dy) echo "${OUTPUT_DIR}/DY_2018_UL_TauTau_TauSel_merged.root" ;;
        ttjets) echo "${OUTPUT_DIR}/ttjets_2018_UL_TauTau_merged.root" ;;
        dy_cr) echo "${OUTPUT_DIR}/DY_2018_UL_TauTau_CR_all_merged.root" ;;
        ttjets_cr) echo "${OUTPUT_DIR}/ttjets_2018_UL_TauTau_CR_all_merged.root" ;;
    esac
}

count_inputs() {
    awk 'NF && $1 !~ /^#/ {count++} END {print count+0}' "$1"
}

for sample in "${samples[@]}"; do
    prefix="$(sample_prefix "${sample}")"
    source_dir="$(sample_source_dir "${sample}")"
    list_file="$(sample_list "${sample}")"
    output_file="$(sample_output "${sample}")"

    if [[ ! -s "${list_file}" ]]; then
        echo "ERROR: input list is missing or empty: ${list_file}" >&2
        if [[ "${sample}" == "data" || "${sample}" == "qcd" ]]; then
            echo "Run ./generate_tau_data_filelist.sh before processing Tau data/QCD." >&2
        fi
        exit 1
    fi

    expected="$(count_inputs "${list_file}")"
    input_files=()
    missing=()

    for ((index = 0; index < expected; index++)); do
        input_file="${source_dir}/${prefix}${index}.root"
        if [[ -s "${input_file}" ]]; then
            input_files+=("${input_file}")
        else
            missing+=("${input_file}")
        fi
    done

    echo "=== ${sample} ==="
    echo "Expected phase-1 chunks: ${expected}"
    echo "Available phase-1 chunks: ${#input_files[@]}"

    if ((${#missing[@]} > 0)); then
        echo "WARNING: ignoring ${#missing[@]} missing or empty phase-1 chunks." >&2
        printf '  %s\n' "${missing[@]:0:20}" >&2
        if ((${#missing[@]} > 20)); then
            echo "  ... and $((${#missing[@]} - 20)) more" >&2
        fi
    fi

    if ((${#input_files[@]} == 0)); then
        echo "ERROR: no usable phase-1 chunks are available for ${sample}." >&2
        exit 1
    fi

    if [[ -e "${output_file}" && ${OVERWRITE} -eq 0 ]]; then
        echo "ERROR: output already exists: ${output_file}" >&2
        echo "Use --overwrite only if you intentionally want to replace it." >&2
        exit 1
    fi

    temporary_file="${output_file%.root}.part.$$.root"
    trap 'rm -f "${temporary_file:-}"' EXIT

    echo "Merging into: ${output_file}"
    hadd -f "${temporary_file}" "${input_files[@]}"
    mv -f "${temporary_file}" "${output_file}"
    trap - EXIT
    echo "Completed: ${output_file}"
done
