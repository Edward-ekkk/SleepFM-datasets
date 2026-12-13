# Respiration and swallowing — Xu et al. 2024 supplements

## 原件下载

[S1 呼吸与吞咽研究参数表（PDF）](<https://ndownloader.figshare.com/files/48294823>)

作者附件是两份 PDF 参数表，不含连续波形或睡眠呼吸事件。

[Figshare 作者发布元数据](<https://api.figshare.com/v2/articles/26524717/versions/1>) · [发布方原始记录（可能需要浏览器打开）](<https://asha.figshare.com/articles/dataset/Coordination_between_respiration_and_swallowing_Xu_et_al_2024_/26524717/1>) · [项目文件清单或核查记录](<PAYLOADS.json>)

<!-- task-usability-current -->
**用途排查（2026-12-07）：仅参数表、汇总表或派生数据。**

吞咽与呼吸研究的两份PDF参数表；不是65条连续波形或睡眠事件记录。

正式训练终审仍未通过；以下用途仅限已核子集和既有实验条件。[本来源用途清单](USABILITY.json) · [全部来源与统计口径](../../catalog/two_tier/usability_audit_20261207/README.md)
<!-- /task-usability-current -->

**部分符合、参数表附件：两份作者原始 PDF 已取得并核验，没有可读取的连续呼吸信号或临床睡眠事件时间轴。**

[ASHA 官方 Figshare](https://asha.figshare.com/articles/dataset/26524717) · [论文](https://doi.org/10.1044/2024_AJSLP-24-00135)，Xuluan Xu 等，CC-BY-4.0。

论文研究颈段脊髓损伤后的吞咽与呼吸协调，描述了鼻部热电偶等采集方式；论文有这种传感器不代表附件发布了它的原始波形。

| 附件 | 实际内容 | 计数边界 |
|---|---|---|
| S1，1页 | 32 名吞咽困难患者的床旁评估勾选表 | SpO2 列是勾选项，不是连续血氧数据 |
| S2，2页 | 65 名患者的临床特征及吞咽/呼吸参数；前32人为吞咽困难，后33人为非吞咽困难 | 前32人与S1重合，不能相加为97人；论文另述30名健康对照，不在这份表中 |

三页均经文本提取与渲染核对。吞咽暂停时长只有表格数值，没有事件起止、波形对应关系或可独立验证的单位转换；不能据此生成睡眠 apnea 标签。缺模型四路、原始时轴、睡眠分期及临床事件，原始波形条数和严格训练新增均为 0。

两个原件官方 MD5 通过且文件 SHA256 不同。文件不同并不证明人员不重合；人员分组以作者脚注为准，完整训练集去重未完成。

## 文件与阅读

data/ 保留两份原始 PDF，可直接阅读；pypdf 可提取文字，但表格空单元格应按原页核对。本库不提供伪装成 TimeBase 信号的表格转换代码。

[原件清单](PAYLOADS.json) · [逐文件核查](../../catalog/two_tier/round014/SWALLOWING_supplement_audit.json) · [来源身份](metadata.json)
