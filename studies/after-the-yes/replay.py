"""Offline 2 × 2 sensitivity test of the retail scorer on fixed histories."""
import argparse, collections, importlib.util, json, sys, tempfile
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from support import check,init,logs,PIN,WRITES

BRANCHES=('baseline','pending','nonempty','both')
def build(root):
    source=(root/'src/tau2/domains/retail/tools.py').read_text()
    old='return "pending" in order.status'
    point='        all_item_ids = [item.item_id for item in order.items]'
    check(source.count(old)==1 and source.count(point)==3,'unexpected retail source')
    with tempfile.TemporaryDirectory() as tmp:
        versions={}
        for branch in BRANCHES[1:]:
            code=source
            if branch in ('pending','both'):
                code=code.replace(old,'return order.status == "pending"')
            if branch in ('nonempty','both'):
                code=code.replace(point,'        if not item_ids:\n            raise ValueError("At least one item is required")\n'+point)
            out=Path(tmp)/(branch+'.py')
            out.write_text(code)
            spec=importlib.util.spec_from_file_location('retail_'+branch,out)
            mod=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            versions[branch]=mod.RetailTools
        return versions

def worker(job):
    root,i,part,nparts,mode=job
    names=init(root)
    from loguru import logger
    logger.remove()
    from tau2.domains.retail import environment as E
    from tau2.data_model.simulation import SimulationRun
    from tau2.evaluator.evaluator import EvaluationType,evaluate_simulation
    from tau2.data_model.semantic_communication import CommunicateScoring
    classes=build(root)
    classes['baseline']=E.RetailTools
    records=logs(root,names[i])
    snapshot=json.loads((root/names[i]).read_bytes())
    T=type(E.get_tasks(None)[0])
    tasks={int(t['id']):T.model_validate(t) for t in snapshot['tasks']}
    check(len(tasks)==114,'tasks')
    rows=[]
    for r in records:
        tid=int(r['task_id'])
        if tid%nparts!=part or (mode=='example' and (i,tid,r['trial'])!=(2,12,3)): continue
        task=tasks[tid]
        rules=task.evaluation_criteria
        check({b.value for b in rules.reward_basis}=={'DB','COMMUNICATE'} and not rules.env_assertions and not task.initial_state,'task type')
        check(r['termination_reason']=='user_stop','termination')
        saved=r['reward_info']
        row=dict(file=i,task=tid,trial=r['trial'],stored=[int(saved['reward_breakdown'][k]) for k in ('DB','COMMUNICATE')]+[int(saved['reward'])])
        for branch in BRANCHES:
            sim=SimulationRun.model_validate({**r,'reward_info':None})
            ms=sim.messages
            with patch.object(E,'RetailTools',classes[branch]):
                # Stock strict replay consumes actual saved results. For each intervention,
                # refresh mutating replies, then make the scorer re-execute them strictly.
                writes=[]
                if branch!='baseline' or mode=='example':
                    env=E.get_environment()
                    for j,m in enumerate(ms):
                        for k,c in enumerate(getattr(m,'tool_calls',None) or []):
                            if c.name not in WRITES: continue
                            reply=ms[j+k+1]
                            check(reply.id==c.id,'call and reply alignment')
                            if reply.execution_status=='rejected':continue
                            fresh=env.get_response(c)
                            if branch!='baseline':ms[j+k+1]=fresh
                            if mode=='example':
                                writes.append(dict(action=c.name,n_items=len(c.arguments['item_ids']),accepted=not fresh.error))
                result=evaluate_simulation(sim,task,EvaluationType.ALL,solo_mode=False,domain='retail',strict_replay=True,
                                           communicate_scoring=CommunicateScoring(scorer='substring'))
                rb={k.value:v for k,v in result.reward_breakdown.items()}
                check(set(rb)=={'DB','COMMUNICATE'} and all(v in (0,1) for v in rb.values()),'basis')
                row[branch]=[int(rb['DB']),int(rb['COMMUNICATE']),int(result.reward)]
                check(row[branch][0]*row[branch][1]==row[branch][2],'score combination')
                if mode=='example':row[branch+'_writes']=writes
        rows.append(row)
    return rows

def report(rows,files):
    def compare(name):
        return {a+b:sum((r['baseline'][2],r[name][2])==(int(a),int(b)) for r in rows)
                for a in '01' for b in '01'}
    def same(r):return r['both'][2]-r['nonempty'][2]-r['pending'][2]+r['baseline'][2]==0
    return dict(pin=PIN,files=files,order=['DB','COMMUNICATE','total'],n=len(rows),
        totals={b:sum(r[b][2] for r in rows) for b in BRANCHES},
        transitions={b:compare(b) for b in BRANCHES[1:]},
        baseline_mismatches=sum(r['stored']!=r['baseline'] for r in rows),
        communication_changes=sum(any(r['baseline'][1]!=r[b][1] for b in BRANCHES[1:]) for r in rows),
        interactions=sum(not same(r) for r in rows),cases=rows)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout',type=Path)
    p.add_argument('--example',action='store_true')
    p.add_argument('--workers',type=int,choices=[1,2,4,8],default=4)
    args=p.parse_args()
    root=args.checkout.resolve()
    if args.example: rows=worker((root,2,0,1,'example'))
    else:
        parts=max(1,args.workers//4)
        jobs=[(root,i,j,parts,'all') for i in range(4) for j in range(parts)]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows=[r for result in pool.map(worker,jobs) for r in result]
    rows.sort(key=lambda r:(r['file'],r['task'],r['trial']))
    check(len(rows)==(1 if args.example else 1824),'row count')
    result=report(rows,init(root))
    print(json.dumps(result,sort_keys=True,separators=(',',':')))
    if result['baseline_mismatches']:sys.exit('HOLD baseline mismatch')
