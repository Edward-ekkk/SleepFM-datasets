# 数据来源、署名与许可

本目录的数据分别适用来源许可，不以项目代码的许可替代数据许可。原作者未对本项目的QC、去标识、重采样、标签映射或实验结论作出背书。

| 数据 | 原作者 / 提供者 | 原始版本 | 数据许可 |
|---|---|---|---|
| [MIT-BIH Polysomnographic Database](https://physionet.org/content/slpdb/1.0.0/) | George Moody | [DOI](https://doi.org/10.13026/C23K5S) | [ODC-By-1.0](https://physionet.org/content/slpdb/view-license/1.0.0/) |
| [St. Vincent's University Hospital / University College Dublin Sleep Apnea Database](https://physionet.org/content/ucddb/1.0.0/) | Walter McNicholas, Liam Doherty, Silke Ryan, John Garvey, Patricia Boyle, Eric Chua | [DOI](https://doi.org/10.13026/C26C7D) | [ODC-By-1.0](https://physionet.org/content/ucddb/view-license/1.0.0/) |
| [Apnea-ECG Database](https://physionet.org/content/apnea-ecg/1.0.0/) | George Moody, Roger Mark | [DOI](https://doi.org/10.13026/C23W2R) | [ODC-By-1.0](https://physionet.org/content/apnea-ecg/view-license/1.0.0/) |
| [PSG-IPA: A PolySomnoGraphic Inter-scorer Performance Assessment database](https://physionet.org/content/psg-ipa/1.0.0/) | Diego Alvarez-Estevez | [DOI](https://doi.org/10.13026/esx0-nw71) | [CC-BY-4.0](https://physionet.org/content/psg-ipa/view-license/1.0.0/) |
| [APNIWAVE: A Dataset Collected Using a Radar-Based Sleep-Apnea Screening Device for Use at Home](https://zenodo.org/records/7703322) | Dimitris Uzunidis, Dimitris Liapis, Panagiotis Kasnesis, Christos Ferles, Evangelos Margaritis, Charalampos Z. Patrikakis, Georgios Tzanis, Simos Symeonidis, Stelios A. Mitilineos | [DOI](https://doi.org/10.5281/zenodo.7703322) | [CC-BY-NC-SA-4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| [Polysomnography Dataset for Sleep Analysis in Ischemic Stroke Patients](https://figshare.com/articles/dataset/iSLEEPS_Polysomnography_Dataset_for_Sleep_Analysis_in_Indian_Ischemic_Stroke_Patients/29253068/2) | Suvadeep Maiti | [DOI](https://doi.org/10.6084/m9.figshare.29253068.v2) | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [APNEA HRV+SPO2 DATASET](https://data.mendeley.com/datasets/cdxs63gdzc/1) | Gabriel Juliá-Serdá, Javier Navarro-Esteva, Antonio G. Ravelo-García | [DOI](https://doi.org/10.17632/cdxs63gdzc.1) | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Cardiorespiratory polysomnography recordings of neonates with Robin sequence](https://zenodo.org/records/7711137) | Julius Vetter, Kathleen Lim, Tjeerd M. H. Dijkstra, Peter A. Dargaville, Oliver Kohlbacher, Jakob H. Macke, Christian F. Poets | [DOI](https://doi.org/10.5281/zenodo.7711137) | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Development of a Python Based Diagnostic Pipeline for Analyzing Polysomnographic Data in Neonates and Young Children](https://zenodo.org/records/23222498) | Akbari Lor, Mohammadreza, Patel, Jainil Anilkumar, Chen, Shiyuan, Andrew Li, Manoylova-Vedder, Alessandra, Welker, Blake, Dominic, Alexis, Khan, Shaian, Ehsan, Zarmina, Al-Shawwa, Baha, Noel-MacDonnell, Janelle, Sands, Scott, Dahl, John, Shyu, Mei-Ling, Chen, Shu-Ching | [DOI](https://doi.org/10.5281/zenodo.23222498) | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Respiration in insomnia: fully night-time respiratory signals in sleep state misperception and psycho-physiological](https://data.mendeley.com/datasets/zt4rgyf5yf/2) | Mohammad Rezaei, Habibolah Khazaie | [DOI](https://doi.org/10.17632/zt4rgyf5yf.2) | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |
| [Obstructive Sleep Apnea Stroke Unit Dataset: Main dataset file](https://springernature.figshare.com/articles/dataset/Main_dataset_file/19214289) | Nicola Saccomanno, Andrea Brunello, Andrea Bernardini, Gian Luigi Gigli, Angelo Montanari | [DOI](https://doi.org/10.6084/m9.figshare.19214289.v1) | [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| [RichSleep](https://data.mendeley.com/datasets/35dp3db8yj/1) | zhi liu, Qinhan Zhang, Sixin Luo, Meiqiao Qin, Xu Lei | [DOI](https://doi.org/10.17632/35dp3db8yj.1) | [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/) |

每个版本的原文推荐引用、作者证据及平台引用见 [机器可读署名索引](catalog/source_attributions_release.json)。PhysioNet数据使用时还应引用其 [平台论文](https://doi.org/10.1038/s44360-026-00096-z)。

修改范围：来源raw文件的字节不变；派生数据增加原件SHA256、相对时间、无效掩码或明确的通道/采样率变换。PSG-IPA主EDF只清理身份头，信号payload保持原样；各适配器保留源标签而不改称新的临床评分标准。Robin适配器显式使用作者协议时间轴，原EDF不被静默改写。

APNIWAVE继续适用非商业及相同方式共享要求。两套GitHub原件因数据许可/身份字段问题不再分发；RichSleep原件保留在本地QC隔离区，本轮仅发布去除身份头的四通道相对数值信号，分期/事件监督仍为HOLD。新增重采样、归一化、窗口计划及短事件unknown处理详见 [remaining_v1](experiment_ready/remaining_v1/README.md)。
