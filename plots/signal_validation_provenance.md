# Preliminary signal central/PPS validation

The new script `plot_signal_central_vs_pps_validation.py` reads the actual stored
event pairs with uproot and draws one marker per TTree entry with Matplotlib.
It requires NumPy, uproot and Matplotlib, and does not require CMSSW or PyROOT.
Existing analysis files are untouched. The script refuses to overwrite outputs.

## Inputs and recovered selection

Local sample directory: `/Users/utilizador/cernbox/samples_2018_tautau/fase0_2/`.

| Sample | File | Tree | Entries | Mass Pearson rho | Rapidity Pearson rho |
| --- | --- | --- | ---: | ---: | ---: |
| No pileup protons | `ttJetscode_GammaGammaTauTau_SignalMC_SM_18UL_23k_NANOAODSIM_fase0_no_pileups.root` | `tree` | 127 | 0.5444835937 | 0.7401804578 |
| With pileup protons | `ttJetsCode_GammaGammaTauTau_SignalMC_SM_18UL_23k_NANOAODSIM_fase0.root` | `tree` | 294 | 0.0665411348 | 0.2062201548 |

All four branches are verified scalar `double` branches in both input TTrees:

- x mass: `invariant_mass_tt_pair`
- y mass: `p_invariant_mass`
- x rapidity: `tt_rapidity`
- y rapidity: `p_rapidity`

`plots/comparisons_new.py` explicitly reads the no-pileup skim and loops over every
entry of `tree` without cuts or weights. `plots/plots2.py` identifies both skim
filenames and also loops over every entry. The currently saved
`plots/corrs_matrix.py` has been repurposed for a background file; it has no
additional selection, but its current input cannot establish the historical
signal heatmap input by itself. The original heatmap-specific script revision
is not present. The sample identification comes from the surviving signal
plotting scripts, skim producer, variable lists and written plot notes.

`fase0_code/ttJets_fase0.cpp` implements the producer selection:

1. At least two entries in `Tau_pt`.
2. `HLT_DoubleMediumChargedIsoPFTauHPS40_Trk1_eta2p1_Reg == 1`.
3. Choose the largest `Proton_multiRP_xi` in each `Proton_multiRP_arm` (0, 1),
   and require both chosen xi values to be positive.

The producer uses tau indices 0 and 1. There are no additional tau ID, charge,
pT, eta, acoplanarity or proton-acceptance cuts in this producer. These upstream
requirements are already applied in the skims; the new script uses all entries
without reapplying them. The trigger and complete raw proton arrays are not
stored in these skims, so their upstream application cannot be independently
rechecked from the skim alone.

The stored central mass uses the producer's massless visible-tau formula,
`sqrt(2*pt0*pt1*(cosh(eta1-eta0)-cos(delta_phi)))`; it is not the full
`sist_mass` branch. The stored central rapidity is the massive visible tau-pair
four-vector rapidity. Stored mass matches the producer formula to 1.14e-13 GeV
and stored `tt_rapidity` equals `sist_rap` in both samples. These checks are
validation only: the plots use the original branch values directly. The PPS
definitions in the producer are `13000*sqrt(xi0*xi1)` and
`0.5*log(xi0/xi1)`. The producer shadows the output xi variables with local
variables; the new script therefore does not use the `proton_xi1/2` branches
to recalculate or select events.

## Count discrepancy and interpretation

The requested 294-event no-pileup reference is not reproduced: the identified
no-pileup skim has 127 entries. `documentation/plots.pdf`, slide 3, explicitly
records “23k -> 294 events” and “127 for no pileup protons”. These counts agree
with the real local files, assigning 294 to the sample with pileup protons.
An older `updates/25_02_02.pdf` records 700/508; the current producer uses a
25k `NoPileupProtons` source despite the 23k output filename. These are different
historical versions; no counts have been forced. Only textual provenance was
read from the PDFs; no numerical plot data were digitized or reconstructed.

Both current samples have finite values for all four branches and at least two
taus. The comparison shows lower mass and rapidity correlations in the sample
with pileup protons. The samples have different sizes and source productions,
and lack stored event identifiers, so this is a comparison between selected
samples rather than a paired experiment on identical central events. No new
pileup mixing or artificial combinations were generated. Existing largest-xi
pairing is preserved.

## Rendering and outputs

`plots/signal_validation/` contains all four PNG/PDF pairs and
`signal_validation_summary.json` with input SHA-256 hashes, branch types, counts,
Pearson coefficients, data ranges, common plot ranges and output paths.
PDFs preserve vector markers and embedded fonts; PNGs are 300 dpi. All panels
use the same physical axis ranges for each observable across both samples,
include every event, and show CMS / Work in progress / Simulation (13 TeV).
There is no fit, normalization, rescaling or identity line. Pearson coefficients
are calculated directly from the unbinned, unweighted event arrays.

## Run from the analysis directory

The environment used for this run is `/private/tmp/tau-validation-venv`:

```sh
/private/tmp/tau-validation-venv/bin/python plots/plot_signal_central_vs_pps_validation.py \
  --pileup-input ../samples_2018_tautau/fase0_2/ttJetsCode_GammaGammaTauTau_SignalMC_SM_18UL_23k_NANOAODSIM_fase0.root \
  --output-dir plots/signal_validation_rerun
```

Use a fresh output directory on each run. Omit `--pileup-input` to produce only
the no-pileup plots. Use `--inspect-only` to print verified branches, counts and
coefficients without creating plots. Override `--input` if the no-pileup skim
is located elsewhere. On another machine, create a virtual environment and
install `uproot numpy matplotlib` before running the script.
