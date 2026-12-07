# 第31轮：两种EIT来源、原生时轴与导出版本去重

两份Infivision测量文件、六份Dräger导出共118,273,360字节通过官方MD5、SHA256和全数值独立解码。Dräger跨午夜v120/v130完整影像及时间一致，作为同一组；原时轴保留，午夜回零另给诊断结果。标准气流字段全缺失，压力pod与呼吸不配对，均归“部分符合”，严格准入、新TimeBase推理和旧1475条修复均为0。

17份既有大文本原件使用NTFS透明压缩，压缩后的全部SHA256与清单一致，未修改原始字节。一项未展开的旧LFS指针在操作前被校验拦下，未压缩，也不是数据损坏。剩余容量仍须为下载、LFS副本和1GiB底线预算。

[Infivision](../../../partially_compatible/INFIVISION_EIT_18363391/README.md) · [Dräger](../../../partially_compatible/EITPROCESSING_TEST_17423608/README.md) · [压缩核查](NTFS_COMPRESSION_RECOVERY_CHECK.json) · [计数](SUMMARY.json) · [下一轮](../round032/WORKLIST.json)
