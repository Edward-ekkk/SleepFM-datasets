# PREPAIR — physiological references during MRI

**部分符合、访问待核：本轮取得原始呼吸记录为0。** [作者数据集合](https://dataverse.harvard.edu/dataverse/prepair) · [论文](https://doi.org/10.1002/hbm.26152)。David Bancelin等，医学影像采集中的呼吸带和光电容积描记参考。论文描述PMU以400Hz记录生理与触发信号；PPG波形不能当作SpO2浓度。

公开父集合API可见8个子数据项；这不是已下载人数或8个独立队列。固定检查首、中、尾3项元数据均403，再对一项用官方数字ID入口检查仍403，停止同路线重试。未获得原件列表、单文件许可和数值，因此不宣称原始数据已验证、已完成设备时间对齐或训练集去重。

论文讨论松带、饱和等采集问题，但未取得原件时不能把这些背景描述算成已经观察到的本库异常。后续如公开入口可用，优先取呼吸/PPG/触发小文件，避免为了参考信号先下载完整MRI影像。严格准入及新模型实验为0。

[父集合记录](../../catalog/two_tier/round018/PREPAIR_primary.json) · [访问证据](../../catalog/two_tier/round018/PREPAIR_access_check.json) · [来源身份](metadata.json)
