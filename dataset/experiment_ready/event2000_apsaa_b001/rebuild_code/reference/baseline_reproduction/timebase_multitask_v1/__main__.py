import argparse
import traceback
from pathlib import Path
from .runtime import read,write,now

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--mode',required=True,choices=['bind','cpu','gpu','train','probability-prepare','predict','probability-fit','compare'])
    p.add_argument('--resume',action='store_true')
    args=p.parse_args()
    try:
        if args.mode=='train':
            from .train import train
            train(args.run,args.resume)
        elif args.mode in ('cpu','gpu'):
            from .verify import verify
            verify(args.run,gpu=args.mode=='gpu')
        elif args.mode in ('probability-prepare','probability-fit'):
            from .probability import prepare,fit
            config=read(args.run/'CONFIG.json')
            if args.mode=='probability-prepare':
                prepare(args.run,Path(config['prior_probability_run']),Path(config['probability_run']))
            else:
                fit(Path(config['probability_run']))
        else:
            from .workflow import bind,predict_patients,compare
            {'bind':bind,'predict':predict_patients,'compare':compare}[args.mode](args.run)
    except BaseException as exc:
        write(args.run/'logs/LAST_ERROR.json',dict(time=now(),mode=args.mode,error=repr(exc),traceback=traceback.format_exc()))
        raise

if __name__=='__main__':
    main()
