"""Read-only validation of the assembled repository copy, independent of cwd."""
import ast,json,re,sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

def main():
    scripts=ROOT/'scripts';sys.path.insert(0,str(scripts))
    parsed=[]
    for p in ROOT.rglob('*.py'):
        ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p));parsed.append(p.relative_to(ROOT).as_posix())
    broken=[]
    for name in ['README.md','ATTRIBUTION.md']:
        for target in re.findall(r'\]\(([^)]+)\)',(ROOT/name).read_text(encoding='utf-8')):
            if not target.startswith(('http:','https:','#')) and not (ROOT/target.split('#')[0]).exists():broken.append(target)
    assert not broken,broken
    from load_ucddb_windows import load_window
    from load_isleeps_windows import ISleepsWindows
    from respiration_insomnia_loader import load_context as load_resp
    from osasud_loader import load_context as load_osas,load_native
    u=load_window('ucddb002',root=ROOT)
    i=ISleepsWindows(ROOT/'catalog/records_isleeps_combined.jsonl',person_ids=['SN3'])[0]
    r=load_resp('normal_01',root=ROOT,profile='strict_inference')
    o=load_osas('1',root=ROOT,profile='strict_inference')
    native=load_native('1',root=ROOT)
    assert native['time_since_record_start_ns'][0]==0 and 'timestamp_ns' not in native
    for x in [u['x'],i['x'],r['signals'],o['signals']]:assert x.shape==(4,2560) and np.isfinite(x).all()
    assert not o['target_sleepwake_mask'].any() and not o['target_joint_mask'].any()
    sys.path.insert(0,str(ROOT/'prepared/PSG_IPA'))
    from load_psg_ipa_windows import PSGIPA80s
    p=PSGIPA80s(ROOT/'prepared/PSG_IPA/respiration_32hz/SN1_Respiration.npz',setting='manual',scorer_id=1)
    assert len(p)==181 and p[0]['x'].shape==(4,2560)
    from load_neonatal_robin import load_channel as load_robin,load_labels
    nr=ROOT/'derived/neonatal_robin_author_native/robin001.npz'
    values,times=load_robin(nr,0,0,5);assert len(values)==len(times) and np.isfinite(values).all();load_labels(nr)
    from load_pediatric_psg9_native import load_channel as load_pediatric,load_stages
    pr=sorted((ROOT/'derived/pediatric_psg9_native').glob('*.npz'))[0]
    with np.load(pr,allow_pickle=False) as z:index=int(np.flatnonzero(z['calibration_valid_mask'])[0])
    values,times=load_pediatric(pr,index,0,5);assert len(values)==len(times) and np.isfinite(values).all();load_stages(pr)
    # Published OSASUD hashes must describe the relative-time files, not the
    # separately frozen local export containing absolute timestamps.
    payloads={r['path']:r for r in map(json.loads,(ROOT/'catalog/payloads.jsonl').read_text(encoding='utf-8').splitlines())}
    osas=list(map(json.loads,(ROOT/'catalog/records_OSASUD.jsonl').read_text(encoding='utf-8').splitlines()))
    assert len(osas)==30
    for row in osas:assert row['sha256']==payloads['dataset/'+row['path']]['sha256']
    report={'python_scripts_parsed':len(parsed),'readme_links_all_exist':True,'cohort_loaders_checked':['UCDDB','iSLEEPS','respiration_insomnia','OSASUD','PSG_IPA','neonatal_robin','pediatric_psg9'],'four_channel_example_shapes_correct':True,'OSASUD_relative_time_and_unknown_sleep_checked':True,'OSASUD_published_manifest_sha_bindings_checked':30,'all_passed':True}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return report

if __name__=='__main__':main()
