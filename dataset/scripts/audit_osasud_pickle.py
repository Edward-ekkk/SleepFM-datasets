"""Static opcode/global audit only. Never unpickles or executes data code."""
import collections,json,pickletools,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PATH=ROOT/'raw/OSASUD/dataset_OSAS.pickle';OUT=ROOT/'qc/OSASUD';OUT.mkdir(parents=True,exist_ok=True)
UNKNOWN=object();MARK=object()
def symbol(v):return isinstance(v,str) or (isinstance(v,tuple) and len(v)==3 and v[0]=='GLOBAL')
def main():
    stack=[];memo={};memoindex=0;globals_=collections.Counter();unresolved=[];ops=collections.Counter();calls=collections.Counter();big=0;n=0;started=time.monotonic();last=started
    def mark_values():
        idx=len(stack)-1
        while idx>=0 and stack[idx] is not MARK:idx-=1
        if idx<0:raise ValueError('No MARK at opcode '+str(n))
        values=stack[idx+1:];del stack[idx:];return values
    with PATH.open('rb') as f:
        for op,arg,pos in pickletools.genops(f):
            n+=1;name=op.name;ops[name]+=1
            if name in ['SHORT_BINUNICODE','BINUNICODE','UNICODE','BINUNICODE8','STRING']:stack.append(arg)
            elif name in ['BINBYTES','SHORT_BINBYTES','BINBYTES8','BYTEARRAY8','BINSTRING','SHORT_BINSTRING']:
                big=max(big,len(arg));stack.append(UNKNOWN)
            elif name=='GLOBAL':
                module,cls=arg.split(' ',1);globals_[(module,cls)]+=1;stack.append(('GLOBAL',module,cls))
            elif name=='STACK_GLOBAL':
                cls=stack.pop();module=stack.pop()
                if isinstance(cls,str) and isinstance(module,str):globals_[(module,cls)]+=1;stack.append(('GLOBAL',module,cls))
                else:unresolved.append(pos);stack.append(UNKNOWN)
            elif name=='MARK':stack.append(MARK)
            elif name in ['EMPTY_TUPLE','EMPTY_LIST','EMPTY_DICT','EMPTY_SET']:stack.append(UNKNOWN)
            elif name in ['TUPLE','LIST','DICT','FROZENSET']:mark_values();stack.append(UNKNOWN)
            elif name in ['TUPLE1','TUPLE2','TUPLE3']:
                k=int(name[-1]);del stack[-k:];stack.append(UNKNOWN)
            elif name in ['APPENDS','SETITEMS','ADDITEMS']:mark_values()
            elif name=='APPEND':stack.pop()
            elif name=='SETITEM':stack.pop();stack.pop()
            elif name=='BUILD':stack.pop()
            elif name=='REDUCE':
                stack.pop();func=stack.pop()
                if isinstance(func,tuple) and len(func)==3 and func[0]=='GLOBAL':calls[(func[1],func[2])]+=1
                stack.append(UNKNOWN)
            elif name=='NEWOBJ':stack.pop();stack.pop();stack.append(UNKNOWN)
            elif name=='NEWOBJ_EX':stack.pop();stack.pop();stack.pop();stack.append(UNKNOWN)
            elif name=='MEMOIZE':
                if symbol(stack[-1]):memo[memoindex]=stack[-1]
                memoindex+=1
            elif name in ['BINPUT','LONG_BINPUT','PUT']:
                if symbol(stack[-1]):memo[int(arg)]=stack[-1]
                memoindex=max(memoindex,int(arg)+1)
            elif name in ['BINGET','LONG_BINGET','GET']:stack.append(memo.get(int(arg),UNKNOWN))
            elif name=='POP':stack.pop()
            elif name=='POP_MARK':mark_values()
            elif name=='DUP':stack.append(stack[-1])
            elif name in ['PROTO','FRAME']:pass
            elif name=='STOP':break
            elif name in ['EXT1','EXT2','EXT4','PERSID','BINPERSID','INST','OBJ','NEXT_BUFFER','READONLY_BUFFER']:raise ValueError('Unsupported/special object opcode '+name)
            else:stack.append(UNKNOWN)
            if time.monotonic()-last>20:print(json.dumps({'scanned_bytes':f.tell(),'opcodes':n}),flush=True);last=time.monotonic()
    result={'file':str(PATH),'file_bytes':PATH.stat().st_size,'static_audit_complete':not unresolved,'unresolved_stack_globals':unresolved,'globals':[{'module':m,'name':c,'occurrences':n} for (m,c),n in globals_.items()],
            'direct_reduce_globals':[{'module':m,'name':c,'calls':n} for (m,c),n in calls.items()],'opcode_counts':dict(ops),'largest_inline_bytes':big,'total_memo_slots':memoindex,'retained_symbolic_memo_entries':len(memo),'elapsed_s':round(time.monotonic()-started,2),'unpickled':False,'executed_source_code':False}
    (OUT/'static_pickle_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
