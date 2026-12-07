# Combined MuTau + TauTau notes

## Current combined result

Using:
- `../MuTau_channel/MuTau_shapes.root`
- `../TauTau_Channel/TauTau_shapes.root`
- `datacards/mutau_tautau_bdt_combined.txt`

Current combined output for tag `MuTauTauTau`:

| Quantity | Value |
|---|---:|
| Expected 2.5% | 24.1699 |
| Expected 16.0% | 34.9468 |
| Expected 50.0% | 56.2500 |
| Expected 84.0% | 96.1603 |
| Expected 97.5% | 158.7618 |
| Observed | 125.0066 |
| Observed significance | 2.21353 |
| Expected significance | 0.0935608 |
| Best-fit `r` | 45.3257 |

Interpretation:
- The combination improves the median expected limit relative to either single channel alone.
- The observed excess remains driven mainly by MuTau.
- TauTau does not add a strong observed excess, so the combined observed significance is below the MuTau-only observed significance.

## Nuisance model

Correlated across MuTau and TauTau:
- `Luminosity`
  Same integrated-luminosity calibration enters both channels.
- `tau_idVSjet`
- `tau_idVSe`
- `tau_idVSmu`
  These are tau-identification systematics from the same tau objects and calibrations.
- `xiProton`
  The proton-tagging / xi-related uncertainty comes from the same detector-side modeling, so it should move both channels coherently.

Decorrelated between MuTau and TauTau:
- `Mu_trig`
- `Mu_idiso`
- `Mu_reco`
  Muon-specific systematics only affect MuTau.
- `tau_trig`
  TauTau trigger treatment is channel-specific and should not be forced to track MuTau muon-trigger behavior.
- `mutau_dy_norm`, `mutau_ttjets_norm`, `mutau_qcd_norm`
- `tautau_dy_norm`, `tautau_ttjets_norm`, `tautau_qcd_norm`
  Background normalizations come from channel-specific control assumptions and should float independently.
- `beta_dy_mutau`, `beta_tt_mutau`, `beta_qcd_mutau`
- `beta_dy_tautau`, `beta_tt_tautau`, `beta_qcd_tautau`
  These `rateParam`s are intentionally channel-local nuisance degrees of freedom.

## Practical rule

Keep a nuisance correlated only if the same underlying calibration, efficiency measurement, or detector model is reused in both channels.

Keep it decorrelated if:
- it is derived in a channel-specific control region,
- it only applies to one final state,
- or it absorbs residual normalization mismodeling independently in each channel.
