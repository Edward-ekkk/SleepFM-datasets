# 睡眠呼吸声音降噪项目的分类特征表

## 原件下载

[下载分类特征 ZIP，47.85 MB](<https://raw.githubusercontent.com/Solomon-Nderit/Evaluating-Noise-Reduction-Techniques/74be30cf90cd8ff261b0f164623ca009ba800601/data/datasets/poc_dataset_2.zip>) · [发布者分类示例](<https://github.com/Solomon-Nderit/Evaluating-Noise-Reduction-Techniques/blob/74be30cf90cd8ff261b0f164623ca009ba800601/notebooks/older/Latest_Classifier.ipynb>)

## 实际内容

完整读取 ZIP 内唯一的 CSV。342,722 行、18 列，包括均方根、过零率、频谱质心、13 列梅尔频率倒谱系数、记录标识和二分类标签。标识列有 20 种不同取值。没有四通道原波形、逐行起止时钟和可追溯的临床评分版本，不能把这些行数或标识数算作独立原始夜。项目目录下的另外 13 张 CSV 只核对表头，未发现目标四路原始信号列。

## 身份与读取范围

项目另放的 RML 文件有 221 行带起点和持续时间的呼吸标记。完整文件大小与 SHA-256 和[雅典 PSG-Audio](../PSG_AUDIO/README.md)的 A001 原评分相同。不能据此把 20 个特征标识都归为雅典记录，也不能把该 RML 当作这张表的逐行标签。

仅作声音特征格式研究。训练集去重、整夜有效时长与监督窗无法从表格推定。未确认原件的再分发许可，仅保留固定版本的下载地址。读取程序先验证两份公开文件的散列，只输出汇总，不导出临床字段。

[读取程序](../../catalog/two_tier/round090/check_publication.py) · [内容和完整散列](../../catalog/two_tier/round090/publication.json)

## 实验用途

**部分符合。** 声学特征表没有原始四通道或逐行绝对时钟。另附的示例评分文件与已有雅典 A001 重复。 本次新增严格准入 0 夜。

[发布方说明](<https://github.com/Solomon-Nderit/Evaluating-Noise-Reduction-Techniques/tree/74be30cf90cd8ff261b0f164623ca009ba800601/data/datasets>) · [核查证据与开放范围](<../../catalog/two_tier/round090/discovery.json>) · [本批汇总](../../catalog/two_tier/round090/README.md) · [返回来源目录](../README.md)
