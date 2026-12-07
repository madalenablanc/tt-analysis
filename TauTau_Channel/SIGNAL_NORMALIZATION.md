# TauTau signal processing and normalization

`sinal.py` processes the exclusive 2018 TauTau signal ntuple directly. It does
not pass through the background phase-0, phase-1, or pileup-proton merger.

## Nominal event weight

For every generated event, the preselection normalization is

```text
signal_normalization = luminosity_pb / generated_events
                     = 54,900 / 4,000,000

weight_sample = signal_normalization * weight_sm[0]

event_weight = weight_sample
             * tau0_id_sf * tau1_id_sf
             * tau0_trigger_sf * tau1_trigger_sf

weight = event_weight * pps_efficiency_weight
```

The `weight` branch is the final nominal weight consumed by `plot_m.py`.
Nominal/up/down Tau ID and ditau-trigger variations are stored separately.

The old fixed `0.000013725` value is not used. The actual normalization
prefactor `54,900 / 4,000,000` is `0.013725`, a factor of 1000 larger. A fixed
prefactor by itself would also discard the event-dependent `weight_sm[0]`
supplied by the signal generator.

## Proton treatment

The signal already contains reconstructed exclusive protons. It therefore
requires at least one proton in each arm, applies the crossing-angle theta-x
and era-dependent track fiducial cuts, and multiplies the event by the PPS
radiation/matching efficiency read from the two pixel-efficiency maps.

The measured TauTau pileup-proton acceptance (`0.26384365`) is only for adding
pileup protons to inclusive DY and TTJets. It is not multiplied into signal;
doing so would double-count the signal's proton acceptance.

## Run

From `TauTau_Channel`:

```bash
python3 sinal.py
```

The default output is `TauTau_sinal_SM_2018_july.root`. Existing output is
protected unless `--overwrite` is passed. For an initial validation run:

```bash
python3 sinal.py --max-events 1000 --output /tmp/TauTau_signal_test.root
```

At completion the script prints unweighted and weighted cutflows, the sum of
input `weight_sm[0]`, the implied preselection cross section, and the final
sum of event weights.
