# PSG-Audio thermal adaptation of 15 previously held recordings

This immutable source batch contains actual Thermistor, SpO2, thoracic effort and abdominal effort from 15 original PSG-Audio recordings. It preserves the original EDF/RML file identities and original manual respiratory labels. It is an alternate signal representation of existing records, not 15 additional acquisitions.

All 15 pass the unchanged training policy: at least 4 hours of unique supervised targets, 1,440 supervised windows, 80% valid four-channel 80-second contexts, and 80% known target coverage. Combined: 27,185 supervised windows (22,943 negative, 4,242 positive), 75.5138889 hours of unique targets. Each yields 4.0083–6.6889 hours. Inputs are float32 `[4, 2560]` at 32 Hz; targets are the existing 10-second respiratory-event labels.

Full native reconstruction, independent EDF probes, all-window CURRENT consistency, the actual source reader and CPU forward checks passed. The bounded waveform duplicate screen completed against all 5,542 MESA/MrOS recordings and 1,630 public signal representations (1,615 canonical originals); no unresolved duplicate candidate remained. Canonical self-comparisons were skipped only after original-file identity checks. SHHS coverage remains the earlier 8,020 container-hash check, not a full-waveform or participant-identity proof.

Use domain `adult_PSG_Audio_thermal_original_RML_manual_reference` and reference `original_RML_manual_events_v1`. Do not combine the old pressure representation and this thermal representation as two training records or put them in different splits. There is no automatic domain pooling, new split or model training.

The active experiment selection is exclusively [training_ready_v2](../training_ready_v2/README.md). Publication of this source batch alone does not add records to that selection; the bound adaptation revision and anonymous payload verification are required. `final_reader_CPU_validation.json` records staging checks before publication. Raw EDF/RML data are not rehosted in this batch. Origin and collection details: [PSG-Audio dataset documentation](../datasets/PSG_AUDIO/README.md).
