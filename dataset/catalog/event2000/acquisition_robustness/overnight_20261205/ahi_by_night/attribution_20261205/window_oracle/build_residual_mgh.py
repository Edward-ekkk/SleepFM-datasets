"""Package already-completed MGH residual audits without reading raw signals."""
import json
from pathlib import Path

from window_attribution import sha

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parents[1]/'ahi_deep_20261205'


def main():
    names={
        'cohort':'mgh_cohort.json',
        'overlap_census':'mgh/subgroup_census.json',
        'sampling':'mgh/sample_frame.json',
        'segment_metrics':'mgh/segment_metrics.json',
        'native_spectrum':'mgh/flow_spectrum_aggregate.json',
        'actual_model_input_spectrum':'mgh/model_input_aggregate.json',
        'ai_visual_summary':'visual_summary.json'}
    data={key:json.loads((SOURCE/path).read_bytes()) for key,path in names.items()}
    c=data['cohort']['counts']; s=data['sampling']; graph=data['overlap_census']['overlap_graph']
    assert c['nights']==185 and c['clusters']==40621 and c['extra_no_ah']==16333 and c['rera']==6384
    assert c['split_extra']==graph['split_extra']==164
    assert data['overlap_census']['total']['predicted_no_ah']==s['subgroup_cluster_denominators']['no_ah_overlap']==c['extra_no_ah']
    assert sum(s['subgroup_cluster_denominators'].values())==c['clusters']
    assert s['sampled_nights']==12 and s['sampled_no_ah']==48 and s['sampled_with_ah']==24
    assert graph['prediction_no_overlap']-graph['annotation_no_overlap']+graph['split_extra']-graph['merged_missing']+graph['complex_net']==graph['predicted_clusters']-graph['visible_source_intervals']
    assert data['segment_metrics']['groups']['no_ah']['n']==48
    assert data['segment_metrics']['groups']['ah_overlap_controls']['n']==24
    native=data['native_spectrum']['groups'];inputs=data['actual_model_input_spectrum']['groups']['both']
    assert native['no_ah']['cluster']['power_majority_over_10hz']==11
    assert native['ah_overlap_controls']['cluster']['power_majority_over_10hz']==3
    assert inputs['source_highpower']['n']==14 and inputs['source_highpower']['peak_in_resp_band']==4
    assert inputs['others']['n']==58 and inputs['others']['peak_in_resp_band']==57
    spectral_metadata_file=SOURCE/'mgh/private/flow_spectrum_by_segment.json'
    spectral_metadata=json.loads(spectral_metadata_file.read_bytes())
    high=[row for row in spectral_metadata if row['cluster']['over_10_hz_fraction']>.5]
    assert len(high)==14 and all(abs(row['cluster']['peak_hz']-60)<=.1 for row in high)
    assert data['cohort']['diagnostic_only_grade_counts']['remove_unmatched_rera']==[0,0,67,118]
    data.update(schema='mgh_residual_published_aggregate_v1',status='existing_audit_verified_and_repackaged',
        scope='The original 185 source-moderate/automatic-severe/manual-sleep-severe nights, using the original manually sleep-gated observation scope. No extra registered-known exclusion.',
        source_url='https://physionet.org/content/challenge-2018/1.0.0/',
        new_raw_signal_reads=False,new_waveform_ratings=False,
        clinical_rescoring_performed=False,
        interpretation_limits=[
            'No positive-duration A/H overlap means disagreement with released annotations; it does not independently prove a clinical false positive.',
            'RERA association does not establish the physiological identity of every prediction.',
            'Removing predictions with the aid of human labels is a diagnostic count subtraction, not a deployable model result.',
            'The equal-per-night sample is not an event-weighted sample of all 185 nights.',
            'All sampled segments were model-positive; spectral association cannot estimate the causal effect of interference on false-positive risk.',
            'Visual morphology review and its second reading were performed by AI, not by independent clinical scorers.'],
        source_artifacts={key:dict(relative_path=path,sha256=sha(SOURCE/path)) for key,path in names.items()},
        method_document_sha256=sha(SOURCE/'review_method.md'),packaging_code_sha256=sha(__file__))
    data['private_derived_spectrum_verification']=dict(segments_checked=len(spectral_metadata),
        high_power_segments=len(high),all_high_power_peaks_near_60_hz=True,
        derived_metadata_sha256=sha(spectral_metadata_file),private_segment_ids_exported=False)
    (HERE/'mgh_residual_aggregate.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    text='''# MGH：人工睡眠之后仍把中度判成重度的原因

固定原先的 **185 夜**，它们的人工参考为中度，自动及改用人工睡眠后均被判为重度。以下沿用旧人工睡眠观察范围，不混入本轮额外收紧的“注册标签已知”范围；本次仅核对已有聚合，未重新读取全部波形。

| 原 185 夜的事件对照 | 数量 |
| --- | ---: |
| 模型预测事件簇 | 40,621 |
| 与人工暂停／低通气（A/H）无正时长交叠 | 16,333（占预测簇 40.21%） |
| 上述无 A/H 交叠簇中，与人工 RERA 交叠 | 6,384（39.09%） |
| 单个人工事件被拆分带来的额外预测簇 | 164 |
| 可观察但没有任何预测簇相交的人工 A/H | 2,391 |

多计与漏计同时存在；单纯拆分不能解释大量额外预测。RERA 不进入本次 A/H 参考计数。借助人工标签扣除与 RERA 重叠且无 A/H 重叠的预测簇后，67 夜回到中度、118 夜仍为重度。这是解释性删簇，不能作为模型改进后的 ACC。

已有抽样从这 185 夜中固定随机抽取 12 夜，每夜 4 个无 A/H 重叠簇、2 个有重叠对照，共 **48＋24 段**。原始气流高于 10 Hz 的能量占过半，分别出现在 **11/48、3/24** 段；这 14 段均以约 60 Hz 为主峰。在实际送入模型的 32 Hz 输入里，其中只有 **4/14** 段仍以 0.1–1 Hz 呼吸频段为主峰，其余 58 段中为 **57/58**。这支持部分输入的呼吸成分不突出，但这些样本均来自模型阳性预测，不能据此量化干扰造成了多少误报。

波形形态记录由 **AI 在隐藏源事件标签时查看**，没有独立临床重评分。48 个无 A/H 重叠片段中，14 段可见局部气流减弱、14 段仍有持续呼吸、11 段以扰动／过渡形态为主、9 段不确定。另一次 AI 复看 24 段，15 段分类一致，其余 9 段至少一方不确定。无标注交叠不能直接证明临床误报或人工漏标。

现有证据支持继续检查事件定义差异、RERA 关联和输入干扰；尚不能把剩余差距全部归因于网络架构。[完整聚合与来源哈希](mgh_residual_aggregate.json) · [聚合核对代码](build_residual_mgh.py) · [原始公开数据](https://physionet.org/content/challenge-2018/1.0.0/)
'''
    (HERE/'residual_mgh.md').write_text(text,encoding='utf-8')
    print('Verified existing 185-night census and 72-segment sample; no raw signals read')


if __name__=='__main__':main()
