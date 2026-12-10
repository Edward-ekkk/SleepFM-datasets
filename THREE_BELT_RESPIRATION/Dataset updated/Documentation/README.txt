
Respiratory Dataset from Three Different Wearable Belt Sensors Across Five Breathing Activities.
==================================================================================

DATASET OVERVIEW
----------------
This Dataset was collected for thesis titled "Machine Learning–Based Breathing Pattern Recognition and Tidal Volume Estimation with Calibration-Free Wearable Belt Sensors"
This dataset contains respiratory signals collected using three wearable belt-based sensing modalities:

1. Respiratory Inductance Plethysmography (RIP)
2. Piezoelectric (PZT) Respiration Belt
3. Force-Based Respiration Belt

Data were collected from 104 adult participants, including:
- 53 asymptomatic volunteers
- 51 Clinical cohort volunteers undergoing respiratory assessment

The dataset was acquired during five respiratory activities and includes synchronised spirometry reference measurements.

PARTICIPANT INFORMATION
-----------------------
Total Participants: 104

Participant Groups:
- Asymptomatic volunteers (n = 53)
- Clinical cohort volunteers (n = 51)

Available Metadata:
- Participant ID
- Age
- Gender
- Ethnicity
- Hearing problems
- Visual problems 
- Communication needs
- English first language (Y/N)
- Height
- Weight
- BMI
- Smoking status
- Alcohol intake
- Spirometry results
- Potential_Respiratory_Pattern_Based_on_Spirometric_Thresholds


RESPIRATORY ACTIVITIES
----------------------
1. Normal Breathing
2. Controlled Breathing
3. Reading Task (Rainbow Passage)
4. Walking Task
5. Spirometry Manoeuvre


SENSORS
-------
RIP Sensor:
Respiratory Inductance Plethysmography belt measuring thoracic/abdominal expansion.

PZT Sensor:
Piezoelectric belt measuring chest-wall deformation during respiration.

Force Sensor:
Force-based respiration belt measuring strap tension caused by breathing effort.

Reference System:
Hospital Spirometer and portable EasyOne PC Spirometer providing reference lung-volume measurements.


DATA CONTENTS
-------------
Dataset/
│
├── Clinical_cohort_Participant_Raw_Data/
├── Asymptomatic_Participant_Raw_Data/
├── Clinical_cohort_Metadata/MATLAB_Code/
├── MATLAB_Code/
└── README.txt


DATA FORMAT
-----------
Sampling Rate: 10 Hz

Typical xisx and CSV structure:


LABELS
------
Participant Groups:
0 = Asymptomatic
1 = Clinical_cohort


CODE AND SCRIPTS
----------------
The MATLAB_Code folder includes:

- Raw_Data_Inspection.mlx - it inspects specific participant raw Data.

- Befor_And_After_PreprocessData.mlx - it inspects specific participant Data to compare raw data vs preprocessed.

- Plot_Clean_Data.mlx - it inspects all participant Data after Signal preprocessing and cleaning.


ETHICAL APPROVAL
----------------
The study received ethical approval from:

- University of Southampton Ethics Committee (ERGO II 99663)
- Health Research Authority (IRAS 349993)

All participant data have been anonymised prior to release.

POTENTIAL APPLICATIONS
----------------------
Potential applications of this dataset include:

• Development and evaluation of breathing-pattern recognition algorithms.
• Tidal-volume estimation and other respiratory parameter estimation methods.
• Comparative assessment of RIP, PZT, and force-based wearable respiratory sensing technologies.
• Investigation of calibration-free respiratory monitoring approaches.
• Development and benchmarking of machine learning and artificial intelligence models for respiratory analysis.
• Analysis of respiratory behaviour during both quiet and dynamic activities.
• Detection and classification of normal, abnormal, obstructive, and restrictive breathing patterns.
• Estimation of lung-function and respiratory parameters using wearable sensors with spirometry reference measurements.
• Validation of signal-processing, feature-extraction, and multimodal data-fusion techniques.
• Research into remote patient monitoring, telehealth, and digital health applications.
• Development of wearable technologies for pulmonary rehabilitation and long-term respiratory monitoring.

CITATION
--------
If you use this dataset, please cite the associated publication and dataset repository.

CONTACT
-------
Corresponding Author:
Reem Alsagri - raja1u19@soton.ac.uk - reellaa1993@hotmail.com

Institution:
University of Southampton

For questions regarding the dataset, please contact the corresponding author.
