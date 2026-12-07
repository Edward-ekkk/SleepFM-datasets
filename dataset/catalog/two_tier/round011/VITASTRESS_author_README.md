# VitaStress: Multimodal Vital Signs for Stress Detection

VitaStress is a multimodal wearable dataset for automated stress recognition. It contains physiological signals, motion data, annotations, labels, and self-reports collected during a controlled laboratory experiment with neutral, physical, cognitive-stress, and socio-evaluative-stress conditions.

The dataset is intended for research in affective computing, human-computer interaction, wearable sensing, physiological time-series analysis, and machine learning-based stress detection.

## Dataset overview

VitaStress was created to support the development and evaluation of stress-recognition systems based on wearable sensor data. The dataset contains recordings from 21 participants and includes both processed physiological parameters and raw sensor data captured with a wrist-worn wearable device.

The experimental protocol includes four main conditions:

1. **Neutral baseline**
   A non-stressful reference condition used as baseline.

2. **Physical activity**
   A movement-related condition included to distinguish physiological changes caused by physical exertion from stress-related responses.

3. **Cognitive stress**
   A mentally demanding task designed to induce cognitive load and stress.

4. **Socio-evaluative stress**
   A socially evaluative task designed to elicit stress through performance pressure and evaluation.

Each phase is annotated to support reconstruction of the experiment and precise labeling of the physiological recordings.

## Included data

The dataset contains multimodal wearable data, including:

* Heart rate-related parameters
* RR-interval-related parameters
* Respiration-related information
* Skin temperature
* Electrodermal activity / skin conductance
* Photoplethysmography
* Three-axis accelerometer data
* Activity-related information
* Experimental annotations
* Self-reported affective states

The data can be used for binary stress detection, multiclass classification, multimodal sensor fusion, feature extraction, missing-data analysis, and subject-independent evaluation.

## Repository structure

The dataset is organized by participant. Each participant folder contains the corresponding physiological recordings, raw sensor files, annotations, and self-report files:

The specific structure is as follows:

```text
VitaStress/
├── <subject_id>/
│   ├── <subject_id>.zip
│   ├── annotation_<subject_id>.csv
│   ├── selfreport_<subject_id>.csv
│   └── corsano_<subject_id>
│   │   ├── acc.csv
│   │   ├── activity.csv
│   │   ├── bioz.csv
│   │   ├── emography.csv
│   │   ├── heat_flux_sensor_temperature.csv
│   │   ├── ppg2_green_6.csv
│   │   ├── ppg2_infra_red_22.csv
│   │   ├── ppg2_red_182.csv
│   │   ├── ppg3.csv
│   │   ├── rr_interval.csv
│   │   └── temperature.csv
└── ...
├── README.md
```

## File descriptions

### Processed  data

```text
activity.csv, emography.csv, rr_interval.csv
```

These files contain processed physiological and activity-related parameters exported from the wearable system. Depending on signal availability, these may include heart rate-related parameters, RR-interval measures, respiration-related values, temperature, skin conductance, and activity information.

### Raw sensor data

```text
acc.csv, bioz.csv, heat_flux_sensor_temperature.csv, ppg2_green_6.csv, ppg2_infra_red_22.csv, ppg2_red_182.csv, ppg3.csv, temperature.csv
```

The raw sensor files contain data obtained directly from the wearable sensors. These files may include raw photoplethysmography, electrodermal activity/skin conductance, and three-axis accelerometer signals.

### Annotation data

```text
annotation_<subject_id>.csv
```

The annotation file contains metadata describing the experimental timeline. It can be used to assign labels to the physiological and motion data.

Typical annotation information includes:

* Start and end of experimental phases
* Neutral baseline
* Physical activity
* Cognitive stress
* Socio-evaluative stress
* Rest phases
* Body position
* Location
* Comments and contextual notes

The annotation file is intended to support detailed reconstruction of each experiment.

### Self-report data

```text
selfreport_<subject_id>.csv
```

The self-report file contains participants’ subjective affective assessments after the experimental conditions. The self-reports describe affective dimensions such as:

* Arousal
* Valence
* Dominance

These values can be used to compare physiological responses with subjective affective states.

## Labels and experimental conditions

The main labels are:

| Label                     | Description                               |
| ------------------------- | ----------------------------------------- |
| `neutral`                 | Baseline condition without induced stress |
| `physical`                | Physical activity / exertion condition    |
| `cognitive_stress`        | Cognitive stress condition                |
| `socio_evaluative_stress` | Socio-evaluative stress condition         |

Depending on the research question, these labels can be mapped to different classification tasks.

Example binary mapping:

| Binary class | Included conditions                          |
| ------------ | -------------------------------------------- |
| `no_stress`  | Neutral baseline                             |
| `stress`     | Cognitive stress and socio-evaluative stress |

Example multiclass mapping:

| Multiclass label          | Included condition      |
| ------------------------- | ----------------------- |
| `baseline`                | Neutral baseline        |
| `physical`                | Physical activity       |
| `cognitive_stress`        | Cognitive stress        |
| `socio_evaluative_stress` | Socio-evaluative stress |

For some analyses, physical activity can be treated separately to avoid confusing stress-related physiological activation with exertion-related physiological activation.

## Suggested use cases

VitaStress can be used for:

* Automated stress detection
* Binary stress classification
* Multiclass affective-state recognition
* Wearable physiological signal analysis
* Multimodal sensor fusion
* Feature extraction from physiological time series
* Subject-independent stress-recognition experiments
* Leave-one-subject-out evaluation
* Missing-data analysis in wearable sensor recordings
* Comparison of stress responses across cognitive, socio-evaluative, and physical conditions
* Benchmarking machine learning models for human-centered stress detection

## Recommended preprocessing

Before model development, users should inspect signal quality and missing values. Wearable physiological data may contain artifacts caused by movement, sensor placement, signal loss, or physiological variability.

Recommended preprocessing steps include:

1. Load the participant-level CSV files.
2. Align physiological data with the annotation timeline.
3. Use the annotation file to assign condition labels.
4. Inspect missing values and signal quality.
5. Handle missing data using a documented strategy.
6. Normalize or standardize features where appropriate.
7. Segment time-series data into windows if using window-based machine learning.
8. Keep participant identities separated when performing subject-independent evaluation.
9. Report the label mapping and preprocessing steps clearly.

## Evaluation recommendations

For reproducible stress-recognition research, we recommend reporting:

* Classification task definition
* Included labels and excluded conditions
* Window size and overlap
* Feature extraction method
* Missing-data handling
* Train/test split strategy
* Whether participants overlap between training and test sets
* Model type and hyperparameters
* Evaluation metrics such as accuracy, F1-score, precision, recall, and confusion matrix

For subject-independent evaluation, leave-one-subject-out or grouped cross-validation is recommended.

## Ethical and responsible use

The dataset is intended for scientific and non-commercial research. Users should avoid attempts to re-identify participants. Results should be reported responsibly, especially when discussing stress detection, affective computing, health-related inference, or possible real-world deployment.

Stress-recognition models trained on controlled laboratory data may not generalize directly to uncontrolled real-world settings. Researchers should evaluate generalization carefully and avoid overstating clinical or diagnostic claims.

## License

The VitaStress dataset is licensed under the **Creative Commons Attribution-NonCommercial 4.0 International License (CC BY-NC 4.0)**.

You may use the dataset for scientific and non-commercial purposes, provided that appropriate credit is given to the dataset creators.

## Citation

Please cite the associated publications when using this dataset:

```bibtex
@incollection{schreiber2025vitastress,
  title     = {VitaStress--Multimodal Vital Signs for Stress Detection},
  author    = {Schreiber, Paul and Cinar, Beyza and Mackert, Lennart and Maleshkova, Maria},
  booktitle = {HCI International 2025 Posters},
  pages     = {205--215},
  publisher = {Springer},
  year      = {2025},
  doi       = {10.1007/978-3-031-94162-7_20}
}
```

```bibtex
@inproceedings{schreiber2025vitastressdataset,
  title     = {VitaStress: A Multimodal Dataset for Stress Detection},
  author    = {Schreiber, Paul and Burbach, Simon and Cinar, Beyza and Mackert, Lennart and Maleshkova, Maria},
  booktitle = {Proceedings of the 27th International Conference on Multimodal Interaction},
  pages     = {673--681},
  year      = {2025},
  doi       = {10.1145/3716553.3754337}
}
```

## Keywords

stress recognition; wearable computing; affective computing; physiological signals; multimodal dataset; human-computer interaction; machine learning; photoplethysmography; electrodermal activity; skin conductance; accelerometer; heart rate; RR intervals; respiration; temperature; cognitive stress; socio-evaluative stress; physical activity; wearable health technology; physiological time series
