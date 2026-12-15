# RML 睡眠分期与仅含头部的 EDF

## 原件下载

[项目主页](<https://github.com/ananyac9/osa-dh307>) · [作者说明](<https://raw.githubusercontent.com/ananyac9/osa-dh307/HEAD/README.md>) · [已查目录](<https://api.github.com/repos/ananyac9/osa-dh307/git/trees/8b5453a0ebc80f450230892a7b0c3849b0e9bf16?recursive=1>)

[user.rml](<https://raw.githubusercontent.com/ananyac9/osa-dh307/8b5453a0ebc80f450230892a7b0c3849b0e9bf16/user.rml>) · [user336.rml](<https://raw.githubusercontent.com/ananyac9/osa-dh307/8b5453a0ebc80f450230892a7b0c3849b0e9bf16/user336.rml>) · [combined.edf](<https://raw.githubusercontent.com/ananyac9/osa-dh307/8b5453a0ebc80f450230892a7b0c3849b0e9bf16/combined.edf>)

文件头有 33 路，其中 Flow Patient 重名三次，另列胸、腹和血氧。EDF 共 8,704 字节，全部为头部，有效时长 0 秒。两份 RML 中 User 各有 90 和 134 项阶段变化，Machine 各有 478 和 333 项。不能当作呼吸事件计数。

[核查结果](<../../catalog/two_tier/round095/rml_checks.json>) · [读取代码](<../../catalog/two_tier/round095/signals.py>)

## 判定与范围

EDF 仅有文件头，两份 RML 的睡眠阶段不能提供人工呼吸事件。

目前未建立同夜实测气流、胸带、腹带、血氧与人工呼吸事件的完整配对。未生成监督窗口，未通过完整训练集去重，严格新增 0 条。请按上游许可使用。

[来源核查](<../../catalog/two_tier/round095/repository_checks.json>) · [文件摘要](<../../catalog/two_tier/round095/receipts.json>)

[历史来源登记](metadata.json) · [本批复核](../../catalog/two_tier/round095/README.md) · [返回部分符合目录](../README.md)
