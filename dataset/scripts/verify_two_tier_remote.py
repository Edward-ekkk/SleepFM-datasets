"""Stream selected full LFS bodies from the public repository and verify SHA256."""
import argparse,concurrent.futures,hashlib,json
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request,urlopen
from stage_two_tier_payloads import REPO,dump

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--file',action='append',dest='files',help='SOURCE_FOLDER:filename suffix');parser.add_argument('--ref',default='main');parser.add_argument('--output',default='dataset/catalog/two_tier/round002/public_body_readback.json');a=parser.parse_args()
    output=(REPO/a.output).resolve();output.relative_to(REPO.resolve())
    root=REPO/'dataset/partially_compatible';selected=[]
    choices=[s.split(':',1) for s in a.files] if a.files else [('BOAS','sub-103_task-Sleep_acq-psg_eeg.edf'),('DC-6ec1703b13bd','bidmc01.dat'),('CPAP_CIRCUMFERENCE30','CPAP2022_Subjecct1_0cmH2O_norm.csv'),('SIM_APNOEA','Subject1_0cmH2O_normal.csv'),('UCDDB','ucddb002.rec')]
    for folder,ending in choices:
        rows=json.loads((root/folder/'PAYLOADS.json').read_text('utf8'))['files'];candidates=[r for r in rows if r['path'].endswith('/'+ending)]
        if not candidates and folder=='UCDDB':candidates=[r for r in rows if r['path'].endswith('.rec')][:1]
        assert len(candidates)==1,(folder,len(candidates));selected.append(candidates[0])
    def one(item):
        url='https://media.githubusercontent.com/media/Edward-ekkk/SleepFM-datasets/'+quote(a.ref,safe='')+'/'+quote(item['path'],safe='/')
        h=hashlib.sha256();size=0
        with urlopen(Request(url,headers={'User-Agent':'SleepFM-public-readback/1.0'}),timeout=60) as response:
            if response.status!=200:raise ValueError('Expected complete public body')
            for b in iter(lambda:response.read(4*1024*1024),b''):h.update(b);size+=len(b)
        assert size==item['bytes'] and h.hexdigest()==item['sha256'],item['path']
        return {'path':item['path'],'bytes':size,'sha256':h.hexdigest(),'unauthenticated_public_body_verified':True}
    result=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for value in pool.map(one,selected):result.append(value);print(json.dumps({'public_body_verified':value['path']}),flush=True);dump(output,{'status':'RUNNING' if len(result)<len(selected) else 'PASS_SELECTED_FULL_BODIES','ref':a.ref,'files':result,'scope':'Full body readback for selected files only; LFS push verifies upload of remaining objects.'})

if __name__=='__main__':main()
