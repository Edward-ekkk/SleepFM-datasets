OSASUD: full public-data decoding and event-only experimental adapter

Source: Nicola Saccomanno, Andrea Brunello, Andrea Bernardini,
Gian Luigi Gigli, Angelo Montanari.
Dataset DOI: 10.6084/m9.figshare.19214289.v1
Paper DOI: 10.1038/s41597-022-01272-y
Official data-component license: CC0 1.0.
Attribution/official API evidence: attribution_license.json.

Decoded coverage
30 source patients, 961,357 consecutive one-second rows, 9 waveform columns.
365,315,660 waveform values decoded and checked. All native channel arrays have
fixed per-second lengths. No padding was added; original NaNs are retained.
Source event names: NONE, HYPOPNEA, APNEA-CENTRAL, APNEA-OBSTRUCTIVE,
APNEA-MIXED. The event names and source anomaly flag agree for every second.
Do not infer current AASM scoring equivalence from these original labels.

Native frequencies
ECG I/II/III and plethysmography: 80 Hz.
PSG Flow: 20 Hz. PSG Thorax/Abdomen/Position/Snore: 10 Hz.
SpO2 and other numeric vital-sign fields: one scalar per second.
The source dataset already contains its own processed values. This conversion
preserves those values; it does not reconstruct unpublished original recordings.

Published HDF5 layout
processed/OSASUD_native/patient_<id>.h5
  waveforms/<source_column>/values: seconds x native samples per second, float64
  waveforms/<source_column>/valid: finite-value mask, same shape
  waveforms/<source_column>/source_row_length: native source length per row
  scalar/<column> and scalar_valid/<column>
  labels/event: original UTF-8 event strings
  time_since_record_start_ns: elapsed ns from the beginning of this record
  source_row_index: original row ordering
  project_event_auxiliary: 1-second event codes/masks and 80-second window indexes

Mixed integer/float source arrays are promoted to float64. The finite integer
sensor range is 0..254, exactly representable; source NaNs remain NaN.
SpO2 validity requires finite values >0 and <=100. There are 132,580 invalid
SpO2 seconds. Other waveform masks mark nonfinite values only; device-specific
clipping, motion and artifact rules have not been independently established.
Native data values are not filled or normalized inside HDF5.
Published files do not contain absolute acquisition dates. Publication HDF5
containers are newly created, preserving every signal, label, mask and window
value, and retaining time gaps exactly. The local frozen source adapters keep
their original timestamp_ns for provenance; these source files are not the
publication payload. The SHA256 mapping identifies both versions unambiguously.

Project event-only loader
Add scripts/ to sys.path, then:
    from osasud_loader import load_context, load_native
    x = load_context('1', 0, root=dataset_root, profile='strict_inference')
    native = load_native('1', 0, 80, root=dataset_root)

load_native returns time_since_record_start_ns with an explicit record-relative
reference; it never returns Unix/calendar time, including when pointed at the
original local adapter. The public loader also supports the original time axis
for reproducibility by subtracting its first value in memory.

load_context returns [Flow, SpO2, Thor, Abdo], shape 4 x 2560 at 32 Hz,
with one-second event targets for context seconds [40,50). Windows stride 10s,
and exclude the first and last 900s. Flow and belts use polyphase resampling;
SpO2 is held from its native 1-Hz scalar. This does not create new resolution.
Respiratory channels use record robust95: retain the 95% closest to the initial
mean, then selected mean and sample SD (ddof=1, floor 1e-6). Statistics use only
jointly valid signal samples inside [900,duration-900), without label selection.
SpO2 is divided by 100 and clipped to [0,1]. normalize=False returns source-scale
resampled values. Invalid samples remain NaN unless fill_invalid is explicit;
the returned validity mask must always accompany filled data.

30 patients each have at least one strict inference context; 76,685 total.
Strict contexts require all four channels valid over the entire 80s, independent
of event labels. A separate masked_event_auxiliary profile has 78,213 windows:
at least 80% context signal-valid seconds and at least one valid target second.
This masked auxiliary profile is explicit and must not be silently substituted
for the original model's strict inference coverage.

There are no sleep-stage, sleep/wake or TST labels. The loader returns sleep/wake
targets as unknown (-1) and false masks, and joint-target masks as false.
This dataset supports event auxiliary experiments, not joint sleep supervision.
Event runs per recording hour are NOT clinical AHI; the original notebook's
recording-duration rate must not be treated as a sleep-duration denominator.
No model has been trained and no clinical AHI has been validated here.

Safe reproducibility
Dependencies: Python, NumPy, SciPy, pandas, h5py. No global packages installed.
Raw pickle must not be loaded with ordinary pickle.load. The provided pipeline
statically audits the complete opcode stream, scans actually referenced memo
IDs, then uses a restricted 15-global constructor whitelist and disk-spooled
numeric payloads. The source notebook is read only, never executed.

Run scripts in order from any current directory:
    python scripts/audit_osasud_pickle.py
    python scripts/scan_osasud_memo_refs.py
    python scripts/osasud_safe_stream.py
    python scripts/finalize_osasud_adapter.py
    python scripts/validate_osasud_adapter.py
    python scripts/sanitize_osasud_publication.py
Each script resolves its dataset root from its own path. Keep the original raw
file and audit outputs. The compact checkpoint permits export to resume without
unpickling again. scratch/OSASUD is an intermediate, not a training input.

QC evidence
qc_summary.json: complete counts and scientific limitations.
patient_signal_label_qc.jsonl: every patient, channel, missingness, hash, windows.
static_pickle_audit.json and memo_scan_summary.json: complete static audit.
safe_deserialization_summary.json and decoded_schema.json: decoded structure.
adapter_full_validation.json: every HDF5 value/mask reread; source-payload probes,
all scalar/label/time comparisons, local-vs-full resampling and loader checks.
publication_privacy_validation.json: fresh-container publication audit, full
non-time value equality, exact relative gaps, and equivalent loader outputs.
catalog/OSASUD_publication_map.jsonl: frozen source SHA256 to publication SHA256.
No train/validation split is provided; experiments must split by patient.
