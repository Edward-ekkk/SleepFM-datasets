# 从葡萄牙语机构数据目录找到 PSG 汇总原表

在西班牙马德里、加泰罗尼亚、葡萄牙米尼奥及巴西坎皮纳斯大学的 4 个 Dataverse 目录执行 16 次本地语言与英文关键词组合检索。4 个目录均通过公开对照查询，检索结果按 DOI 合并后留下 2 项。SciELO Data 和挪威 Dataverse 的接口对对照查询返回 403，两者未计入完成检索的目录。[检索式、对照与结果](catalogues.json)

- [巴西 FOSQ-10](../../../partially_compatible/UNICAMP_FOSQ10_PSG182/README.md) 是新增来源。182 人均有整夜 AHI、暂停和低通气指数。已经从大学的整包接口取得原 XLSX，并与发布方 MD5 核对。47 列临床变量中没有原始波形或逐事件时间戳。
- [巴西 Viva Bem](../../../partially_compatible/DC-ee5846df5137/README.md) 已在目录中。大学当前文件清单仍只有一份 310,201 字节的数据管理计划 PDF，完整记录需另行申请。

新增部分符合来源 1 个，Viva Bem 与 DualSleep 两个旧来源完成目录复核，已有夜修复 0，严格新增 0。未开展新的模型评估。[原表与变量字典校验](file_checks.json) · [上批设备对照](../round049/README.md)
两个返回 403 的目录已改从 DataCite 补查，分别用实际发布的 DOI 核实登记机构。6 次检索在挪威找到既有 [DualSleep](../../../partially_compatible/DUALSLEEP/README.md)，其 29 人公开记录含加速度、温度和 PSG 睡眠分期；SciELO 机构索引的这三组检索没有命中。此结果限于 DataCite 已索引元数据。[机构和查询回执](datacite.json)
