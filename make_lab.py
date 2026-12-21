"""Rebuild the single-file replay from the deterministic schedule sweep."""
import json
from pathlib import Path
import run
def render():
    grid=run.main_grid()
    reference=json.loads(Path('expected.json').read_text())
    for mode,item in grid.items():
        assert all(reference[mode][k]==v for k,v in item['summary'].items())
    pack={}
    for idx,row in enumerate(grid['scoped']['cases']):
        dest=pack.setdefault(row['change'],{})
        out=[]
        for k,data in grid.items():
            result=data['cases'][idx]
            assert result['schedule']==row['schedule'] and result['change']==row['change']
            out.append([result['statuses'],result['effects']])
        dest[row['schedule']]=[row['eligible'],out]
    return Path('template.html').read_text().replace('/*GRID*/null',json.dumps(pack,separators=(',',':'))).replace('/*TOTAL*/null',json.dumps(reference,separators=(',',':')))
if __name__=='__main__':
    Path('lab.html').write_text(render())
