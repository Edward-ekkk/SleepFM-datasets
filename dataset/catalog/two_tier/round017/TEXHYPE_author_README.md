

***

# TexHype Breath Rate Dataset

This repository contains the **TexHype Dataset**, a collection of respiratory signals acquired using a textile-integrated embroidered strain-gauge sensor. The data was used to develop and evaluate Tiny Machine Learning (TinyML) models for real-time, on-device Respiratory Rate (RR) estimation [citation: pending].

## Project Overview
Respiratory rate is a critical physiological indicator, yet continuous monitoring in daily life remains a challenge. This project utilizes a "Tex-Hype BR sensor" consisting of:
* An embroidered meander-pattern strain gauge integrated directly into fabric.
* An analog readout circuit to capture thoracic expansion and contraction.
* An STM32L4 microcontroller for on-device signal processing and inference.

## Dataset Description
The **TexHype Dataset** consists of raw and processed respiratory waveforms collected from human subjects.

### Data Acquisition
* **Participants**: 5 volunteers aged 20–40 years.
* **Postures**: Data was recorded in both **sitting** and **standing** positions to capture natural breathing variability and movement artifacts.
* **Hardware**: The TexHype BR sensor was positioned around the lower chest.
* **Sampling Rate**: 10 Hz.
* **Ground Truth**: Subjects pressed an onboard button at each peak inhalation, providing precise timestamps for the respiratory cycles.

### File Structure
The data is provided in structured `.csv` format:
* `raw_data/`: Contains the original recordings after basic cleaning (removal of whitespace and non-numeric characters).
* `processed_segments/`: Contains the 30-second segments (300 samples each) used for model training and validation.

### Preprocessing Pipeline
The following steps were applied to the data to ensure signal quality:
1.  **Filtering**: A 0.1–1 Hz Butterworth bandpass filter was used to isolate respiratory dynamics (6–60 BPM) and remove high-frequency noise and baseline drift.
2.  **Segmentation**: Data was partitioned into 30-second windows.
3.  **Normalization**: Each segment was normalized using min-max scaling to the range [0, 1].

## Usage and TinyML Implementation
This dataset is designed for training regression models to estimate respiratory rates. Two specific architectures were developed using this data:
* **CNN**: Operates on raw respiratory waveforms, achieving high accuracy with a Mean Absolute Error (MAE) of **1.23 BPM**.
* **DNN**: Operates on 56-dimensional wavelet-transformed feature vectors, optimized for extremely low-latency inference on edge devices.

## License
This dataset is provided under the terms and conditions of the **Creative Commons Attribution (CC BY) license** ([https://creativecommons.org/licenses/by/4.0/](https://creativecommons.org/licenses/by/4.0/)).