# 2026-12-10 原件归档第二批

[返回原始文件下载与校验总入口](FINAL.md)

**单独下载一份原件**：在下表点击来源，进入“逐文件下载”后点击文件名。672 条路径中，671 条直接从 GitHub 下载；另 1 条是作者提供的完整 `PressureFlow.rar`，GitHub 保留可重组同一原件的三卷备份。

新增的 661 条逐文件路径完成了匿名整件回读，另外 10 条直接使用已核验的 GitHub 完整资产。归档回执覆盖全部 671 份不同内容，并列出 ZIP 成员或分卷与原件的对应关系。[661 条逐文件回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/original-files-20261210-02/DIRECT_READBACK.json) · [18 个归档资产与 671 份原件回执](https://github.com/Edward-ekkk/SleepFM-datasets/releases/download/originals-20261210-02/PUBLIC_READBACK.json)

此批收录 10 个既有来源的 **671 份不同文件内容、672 条原始路径，共 6,386,135,354 字节**。每份原件按 SHA-256 识别。部分压缩包包含多名受试者的多段记录，评分文件也可能来自同一夜；本页的文件数仅用于下载和核验。[672 条逐文件链接与原始发布位置](direct_files.json) · [归档资产清单](batch02.json) · [归档 Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-02)

| 来源及许可证据 | 恢复用来源 ID | 不同文件内容 | 原始路径 | 原件字节 |
| --- | --- | ---: | ---: | ---: |
| [CAP Sleep Database](../../../partially_compatible/CAP/README.md) | `CAP` | 104 | 104 | 6,946,514 |
| [GUARDIAN 临床环境雷达](../../../partially_compatible/CLINICAL_RADAR_12186516/README.md) | `CLINICAL_RADAR_12186516` | 4 | 4 | 132,474,865 |
| [LLaMAC](../../../partially_compatible/DC-54391ebd3e79/README.md) | `DC-54391ebd3e79` | 3 | 3 | 89,746,096 |
| [MARSH](../../../partially_compatible/DC-f010c851ca7e/README.md) | `DC-f010c851ca7e` | 1 | 1 | 142,835,384 |
| [GUARDIAN 雷达与热敏气流](../../../partially_compatible/FIGSHARE_RADAR_9691544/README.md) | `FIGSHARE_RADAR_9691544` | 1 | 1 | 583,572,264 |
| [HAPP 高原飞行生理监测](../../../partially_compatible/HAPP/README.md) | `HAPP` | 20 | 20 | 6,771,096 |
| [PSG-IPA 多评分员标注](../../../partially_compatible/PSG_IPA/README.md) | `PSG_IPA` | 499 | 500 | 31,969,952 |
| [RichSleep 睡眠分期](../../../partially_compatible/RICHSLEEP/README.md) | `RICHSLEEP` | 33 | 33 | 517,755 |
| [Robin 序列新生儿 PSG](../../../partially_compatible/neonatal_robin/README.md) | `neonatal_robin` | 1 | 1 | 961,250,582 |
| [Respiration in insomnia](../../../partially_compatible/respiration_insomnia/README.md) | `respiration_insomnia` | 5 | 5 | 4,430,050,846 |

PSG-IPA 的 `Sleep_stages/Annotations/auto/SN1_SleepStages_auto.txt` 和 `Sleep_stages/Annotations/semiauto/SN1_SleepStages_semiauto_scorer4.txt` 字节完全相同。清单用一个哈希记录两个原始名称。各来源页面说明具体文件、作者、原始发布和既有模型适配状态。[PSG-IPA 来源说明](../../../partially_compatible/PSG_IPA/README.md)

## 恢复选定的文件

点上表中的来源名称，即可在来源页的“逐文件下载”中打开一份原件。右列标为“作者 ZIP”时，作者提供整包，并在表中标明了所需成员的原始路径。[逐文件链接清单](direct_files.json)

从仓库根目录运行以下命令。读取脚本使用 Python 3.9 或更高版本的标准库。第一条命令只显示路径、字节数与完整 SHA-256。第二条恢复该来源的所有原始路径。第三条只恢复指定文件；可重复传入 `--file`。[恢复脚本](../../../scripts/restore_release_originals.py)

```bash
python dataset/scripts/restore_release_originals.py --source PSG_IPA --list
python dataset/scripts/restore_release_originals.py --source PSG_IPA --output restored
python dataset/scripts/restore_release_originals.py --source HAPP --file 0610b.csv --output restored
```

省略 `--source` 可恢复全部 10 个来源。指定多个来源时，可重复传 `--source`。文件写入 `restored/<来源 ID>/<原始路径>`。中途断开后，使用同一命令即可继续。已存在且匹配哈希的文件会复用，目标路径已有其他内容时会显示错误。

## 核对收到的字节

清单的 `assets` 给出每个 GitHub Release 资产的字节数及 SHA-256，`files` 给出还原后每个原文件的字节数及 SHA-256。小文件共用 ZIP 时，脚本先核验 ZIP，再按登记的成员名读取。分卷原件按 `parts` 的先后顺序拼回文件，再校验整件哈希。作者原本以 ZIP 或 RAR 发布的数据恢复后仍是原始压缩包。

脚本先按原文件名尝试单文件链接，按字节数和 SHA-256 校验；如果入口失效或内容有误，再尝试作者的单文件地址或归档副本。选择 `--archive-only` 可直接使用原有的归档资产。鼻压波形 `PressureFlow.rar` 提供作者的完整原包地址和 GitHub 三卷备份。

归档下载缓存默认放在输出盘的临时目录。空间需同时容纳所选原件及相关 Release 资产。反复恢复同一批资产时，可指定 `--cache <缓存目录>`，复用此前校验过的资产。用 `--file` 单独选中一个别名时，只创建选中的路径。

首批 CAP、EITprocessing、RespDB 和嗅觉气流的 22 个原件另有独立回执。[第一批清单](batch01.json) · [第一批 Release](https://github.com/Edward-ekkk/SleepFM-datasets/releases/tag/originals-20261210-01)
