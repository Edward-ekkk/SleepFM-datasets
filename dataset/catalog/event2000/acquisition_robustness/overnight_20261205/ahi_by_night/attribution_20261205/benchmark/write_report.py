"""Write a compact Chinese report from checked aggregate artifacts."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(name):return json.loads((HERE/name).read_bytes())
def pct(v):return f'{100*v:.2f}%'
def cell(g,key):
    r=g['readouts'][key];ci=r['accuracy_cluster_bootstrap_95ci']
    return f"{r['correct']}/{g['official_reference_nights']}（{pct(r['accuracy_fixed_roster'])}；95% CI {pct(ci[0])}–{pct(ci[1])}）"

def main():
    d=read('benchmark_attribution.json');identity=read('identity_audit.json');audit=read('adjusted_label_audit.json')
    lines=['# SHHS 开发参照与 MESA/MrOS 基准核查','',
      '本轮复用既有冻结预测，没有训练、调阈值或新 GPU 推理。逐夜校验旧预测文件、人工标签、窗口位置及来源哈希，重放原自动和人工睡眠结果。',
      '', '## SHHS 的身份必须单列','',
      '目前找到的 SHHS 结果来自 VAL_SELECT 开发组，795 夜、552 人，参与检查点选择；其自动 ACC 为 75.09%。虽与训练参与者不重叠，仍不能称为独立测试。CURRENT 的 independent_test_certified 为 false。本次未开启受保护校准/评估人群的结局。SHHS 独立测试 ACC 保留为空。',
      '', 'MESA/MrOS 是冻结模型已有的外部评估，既往已经检查过，不能称为本次全新盲测。MrOS 两次访视可能属于同一人；置信区间按参与者整组重采样。',
      '', '## 对照官方 AHI 的结果','',
      '“人工窗口＋原读出”将已登记的 adjusted HDF 人工呼吸窗口标签和人工睡眠直接送入原窗口合并函数。它是诊断对照，不是可部署模型效果或理论上限。',
      '', '| 队列 | 身份 | 全自动 | 人工睡眠＋模型事件 | HDF 人工窗口＋原读出 |',
      '|---|---|---|---|---|']
    labels=[('SHHS_development','SHHS','开发组'),('mesa','MESA','既有外部组'),('mros1','MrOS 访视 1','既有外部组'),('mros2','MrOS 访视 2','既有外部组')]
    for key,name,role in labels:
        g=d['groups'][key];lines.append(f'| {name} | {role} | {cell(g,"original_auto")} | {cell(g,"manual_sleep")} | {cell(g,"hdf_window_oracle")} |')
    lines += ['', '上述 CI 为 2,000 次参与者聚类 bootstrap 的百分位区间。名单保持固定，已知官方参考但未出分的夜按未分对计入 ACC；缺官方参考的夜另列。所有有符号 ACC 变化均依赖替换顺序，不相加解释为独立原因贡献。',
      '', '睡眠对照的完整顺序为 `original_auto → auto_stage_known → denominator_only → manual_sleep`。部分夜有未知人工分期窗口，必须先单列限制到分期已知时段造成的变化，再比较只替换分母，不能把两步混称为睡眠时长误差。完整分数和配对区间见 JSON 与 `stage_known_scope_audit.json`。',
      '', '## 官方 AHI 与原 XML 事件重建不可混用','',
      '实际官方字段为 SHHS `ahi_a0h3a`、MESA 与 MrOS1 `nsrr_ahi_hp3r_aasm15`、MrOS2 `poahi3a`。它们属于相近定义家族，但逐事件评分等价性没有得到证明。',
      '', '这里的原 XML 重建只统计明确命名的呼吸暂停和低通气，除以完整人工睡眠时长，不把 Unsure 擅自加入，也不重新按血氧/觉醒筛选。下表用于显示参考口径差异，不能直接称作官方 AHI 重建误差。',
      '', '| 队列 | 有官方参考夜数 | 可完成原 XML 对照 | 原 XML 重建与官方等级一致 | 人工睡眠有效覆盖 | HDF/原 XML 窗口标签不一致 |',
      '|---|---:|---:|---|---|---|']
    for key,name,_ in labels:
        g=d['groups'][key];r=g['raw_xml_diagnostic']
        lines.append(f"| {name} | {g['official_reference_nights']} | {r['eligible']} | {r['official_vs_raw_reference_grade_agree']}/{r['eligible']}（{pct(r['official_vs_raw_reference_grade_agreement'])}） | {pct(r['exact_sleep_coverage'])} | {pct(r['hdf_vs_raw_disagreement_fraction'])} |")
    lines += ['', 'JSON 中分别保留 `raw_reference_readouts`（对照原 XML 重建参考）和 `same_raw_readouts_against_official`（相同读出对照官方参考）。不能把两套分数串成无缝因果分解。',
      '', '## 标签差异已追到文件级证据','',
      '预先固定 SHHS1、SHHS2、MESA、MrOS1、MrOS2 各按冻结名单排序的前 2 夜，共 10 夜。在这些夜，现存 adjusted XML 经冻结 HDF 生成器重新栅格化后，12,238,752 个样点与实际 HDF 标签全部相同，差异为 0。转换器 SHA 与模型 SOURCE_RELEASE 中绑定的 SHA 相同。',
      '', '原 XML 中命名的 A/H 共 1,178 次，adjusted XML 为 771 次。具体为删除 622 次原低通气，并将 215 次原 Unsure 转为低通气。没有删除原暂停，没有产生新的陌生起止区间。固定样本的历史逐事件筛选回执与 adjusted XML 的低通气成员也完全一致。',
      '', '当前生成器的规则包含与非清醒重叠，以及项目计算的 ≥3 个百分点血氧下降或觉醒关联。其降氧取事件内最大有效 SpO₂ 与结束后 45 秒内最小 SpO₂ 之差；觉醒窗口延至事件结束后 5 秒。目录名中的 AASM/3% 不足以证明与官方逐事件评分完全相同。',
      '', '生成器历史执行版本和完整调用回执尚未恢复；上述逐点与历史决定核对只证明固定 10 夜的链路。已证明标签定义存在差异，尚未量化它造成了多少新增中心 ACC 差距。',
      '', '## 病例等级比例的描述性对照','',
      '| 将既有 MESA/MrOS 每级召回率按下列比例加权 | 官方参考分支 ACC（95% CI） | 原命名 A/H 重建参考分支 ACC（95% CI） |',
      '|---|---|---|']
    for key,label in [('Athens_observed','雅典实际等级比例'),('MGH_observed','MGH 实际等级比例'),('uniform_severity','四级等权')]:
        v=d['case_mix_standardization'][key];ci=v['cluster_bootstrap_95ci'];raw=d['case_mix_standardization_raw_reference'][key];rci=raw['cluster_bootstrap_95ci']
        lines.append(f'| {label} | {pct(v["expected_accuracy"])}（{pct(ci[0])}–{pct(ci[1])}） | {pct(raw["expected_accuracy"])}（{pct(rci[0])}–{pct(rci[1])}） |')
    lines += ['', '此项只重加权既有基准召回率，不改变预测，也不能当作另一个中心应达到的因果预期。原命名 A/H 重建仍不等于各中心逐事件临床评分标准已经统一；不能据此宣称模型泛化差距消失。',
      '', '[完整统计与混淆矩阵](benchmark_attribution.json) · [身份与官方字段](identity_audit.json) · [固定样本标签重建](adjusted_label_audit.json) · [历史筛选回执](adjustment_receipt_audit.json) · [来源哈希](SOURCE_RELEASE.json)',
      '', '私有逐夜结果保存在授权服务器的本任务 `benchmark/private/`。本地及公开目录只交付聚合结果与代码。']
    (HERE/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':main()
