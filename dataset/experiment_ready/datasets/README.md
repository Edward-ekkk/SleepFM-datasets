# 按数据集组织的当前实验说明

原1,475条逐条复筛后，**1,093条通过，382条未入选**；2,587,309个监督窗口，对应7,186.97小时不重复目标时间。目标2,000条，仍缺907条。

|数据集|当前训练质量准入|历史技术事件|历史信号推理|
|---|---:|---:|---:|
|[PHYSIONET_2018](PHYSIONET_2018/README.md)|978|993|993|
|[PSG_AUDIO](PSG_AUDIO/README.md)|4|278|283|
|[isleeps_combined](isleeps_combined/README.md)|31|88|88|
|[APSAA](APSAA/README.md)|31|32|32|
|[OSASUD](OSASUD/README.md)|24|30|30|
|[UCDDB](UCDDB/README.md)|25|25|25|
|[neonatal_robin](neonatal_robin/README.md)|0|19|19|
|[PSG_IPA](PSG_IPA/README.md)|0|10|20|
|[APNEA_ECG](APNEA_ECG/README.md)|0|0|8|
|[RICHSLEEP](RICHSLEEP/README.md)|0|0|24|
|[pediatric_psg9](pediatric_psg9/README.md)|0|0|9|
|[respiration_insomnia](respiration_insomnia/README.md)|0|0|82|

历史信号推理1,613条包含旧事件池，不能相加或计入2,000目标。四通道不等于完整PSG，未证明所有人群独立或临床AHI等价。

[新标准与完整结果](../training_ready_v2/README.md) · [当前机器索引](../EXPERIMENT_INDEX.json) · [许可](../../ATTRIBUTION.md)
