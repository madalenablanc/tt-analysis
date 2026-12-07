#!/usr/bin/env bash
# Generate the complete valid 2018 Tau NanoAOD file list from CMS DAS.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT="${SCRIPT_DIR}/Tau_2018_UL.txt"
OVERWRITE=0

if [[ "${1:-}" == "--overwrite" ]]; then
    OVERWRITE=1
elif (($#)); then
    echo "Usage: $(basename "$0") [--overwrite]" >&2
    exit 2
fi

if ! command -v dasgoclient >/dev/null 2>&1; then
    echo "ERROR: dasgoclient is unavailable. Run this script on lxplus." >&2
    exit 1
fi

if [[ -e "${OUTPUT}" && ${OVERWRITE} -eq 0 ]]; then
    echo "ERROR: ${OUTPUT} already exists; use --overwrite to regenerate it." >&2
    exit 1
fi

TEMPORARY="${OUTPUT}.part.$$"
trap 'rm -f "${TEMPORARY}"' EXIT
: > "${TEMPORARY}"

for era in A B C D; do
    query="dataset dataset=/Tau/Run2018${era}-UL2018_MiniAODv2_NanoAODv9-v*/NANOAOD status=VALID"
    mapfile -t datasets < <(dasgoclient -query="${query}" | sort -u)

    if ((${#datasets[@]} != 1)); then
        echo "ERROR: expected one valid Tau NanoAOD dataset for Run2018${era}, found ${#datasets[@]}." >&2
        printf '  %s\n' "${datasets[@]}" >&2
        exit 1
    fi

    dataset="${datasets[0]}"
    echo "Resolved Run2018${era}: ${dataset}"
    echo "# ${dataset}" >> "${TEMPORARY}"
    dasgoclient -query="file dataset=${dataset}" | sort >> "${TEMPORARY}"
done

file_count="$(awk 'NF && $1 !~ /^#/ {count++} END {print count+0}' "${TEMPORARY}")"
duplicate_count="$(awk 'NF && $1 !~ /^#/ {print}' "${TEMPORARY}" | sort | uniq -d | wc -l | tr -d ' ')"

if ((file_count == 0)); then
    echo "ERROR: DAS returned no Tau files." >&2
    exit 1
fi
if ((duplicate_count != 0)); then
    echo "ERROR: generated list contains ${duplicate_count} duplicate files." >&2
    exit 1
fi

mv "${TEMPORARY}" "${OUTPUT}"
trap - EXIT
echo "Wrote ${file_count} Tau NanoAOD files to ${OUTPUT}"
