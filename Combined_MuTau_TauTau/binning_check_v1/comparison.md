# MuTau binning comparison

Only MuTau binning varies; TauTau shapes and nuisance definitions stay fixed.
Fit-valid is a diagnostic flag, not a physics-model validation.

| Variant | Channel | Expected limit | Observed limit | Obs. significance | Best-fit r | Fit valid | Boundary parameters |
|---|---|---:|---:|---:|---:|---|---|
| baseline | mutau | 95 | 281.551 | 2.41418 | 99.5369 | True |  |
| baseline | combined | 24.875 | 52.9978 | 1.05861 | 14.5228 | False | beta_qcd_tautau,beta_tt_tautau |
| merge2 | mutau | 98 | 312.567 | 2.64256 | 114.66 | True |  |
| merge2 | combined | 25.25 | 56.5156 | 1.21854 | 16.1651 | False | beta_qcd_tautau,beta_tt_tautau |
| merge4 | mutau | 123.5 | 282.749 | 1.6803 | 81.5762 | True |  |
| merge4 | combined | 244.25 | 41.6902 | 0.375244 | 5.33537 | False | beta_qcd_mutau,beta_qcd_tautau,beta_tt_tautau |
| supported | mutau | 189 | 364.446 | 1.71905 | 122.22 | True |  |
| supported | combined | 29 | 39.8685 | 0 | 0.00171822 | False | beta_qcd_tautau,beta_tt_tautau |
