"""Summarize a fixed-history replay without a benchmark installation."""
import csv, io, json, sys
from pathlib import Path
from collections import Counter
branches=('baseline','pending','nonempty','both')

def check(test,reason):
    if not test:raise ValueError(reason)

def build(source):
    rows=source['cases']
    keys={(r['file'],r['task'],r['trial']) for r in rows}
    check(len(rows)==len(keys)==1824 and len(source['files'])==4,'archive coverage')
    check(keys=={(f,t,j) for f in range(4) for t in range(114) for j in range(4)},'archive index')
    diff=io.StringIO()
    writer=csv.writer(diff,lineterminator='\n')
    writer.writerow(['file_index','task','trial','baseline','pending_only','nonempty_only','both'])
    cells={b:Counter() for b in branches}
    by_file={str(i):Counter() for i in range(4)}
    interactions=0
    overlaps=0
    for r in rows:
        check(r['stored']==r['baseline'],'baseline mismatch')
        base,pending,nonempty,both=[r[b][2] for b in branches]
        for b in branches:
            db,comm,full=r[b]
            check(comm==r['stored'][1] and all(k in (0,1) for k in (db,comm,full)) and db*comm==full,'rubric')
            cells[b][str(base)+str(full)]+=1
            by_file[str(r['file'])][b]+=full
        interactions+=int(both-pending-nonempty+base!=0)
        overlaps+=int(pending!=base and nonempty!=base)
        if len({base,pending,nonempty,both})>1:
            writer.writerow([r['file'],r['task'],r['trial'],base,pending,nonempty,both])
    summary=dict(n=len(rows),files=source['files'],pin=source['pin'],overlaps=overlaps,interactions=interactions,
        archive_db=sum(r['baseline'][0] for r in rows),
        by_file=by_file,totals={b:c['11']+c['01'] for b,c in cells.items()},
        transitions={b:{key:c[key] for key in ['00','01','10','11']} for b,c in cells.items() if b!='baseline'})
    for field in ['totals','transitions','interactions']:
        check(summary[field]==source[field],field)
    return summary,diff.getvalue()

if __name__=='__main__':
    src=Path(sys.argv[1] if len(sys.argv)>1 else 'results.json')
    report,changes=build(json.loads(src.read_bytes()))
    if '--csv' in sys.argv:sys.stdout.write(changes)
    else:print(json.dumps(report,sort_keys=True,indent=2))
