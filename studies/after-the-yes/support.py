"""Offline support for the pinned retail fixture. Contains no archived dialogue."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

PIN = '9daa383b5fe51615248e320759c86a9e100ba5fa'
ADDR, ITEM, PAY = ('modify_pending_order_' + x for x in ('address', 'items', 'payment'))
WRITES = {ADDR, ITEM, PAY, 'cancel_pending_order', 'modify_user_address',
          'return_delivered_order_items','exchange_delivered_order_items'}


def check(ok, tag):
    if not ok:
        raise ValueError(tag)


def init(root):
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
    check(git('rev-parse','HEAD') == PIN, 'wrong revision')
    check(not git('status','--porcelain','--','src/tau2','data/tau2/domains/retail'), 'dirty checkout')
    src = (root/'src/tau2/domains/retail/tools.py').read_text()
    check(src.count('if not self._is_pending_order(order):') == 2, 'guard count')
    names = [s for s in git('ls-tree','-r','--name-only',PIN,'data/tau2/results/final').splitlines()
             if '_retail_' in s and s.endswith('_4trials.json')]
    check(len(names)==4,'archives')
    sys.path.insert(0, str(root/'src'))
    os.environ.update(TAU2_DATA_DIR=str(root/'data'), LITELLM_LOCAL_MODEL_COST_MAP='True')
    def offline(event,args):
        if event in ('socket.connect','socket.getaddrinfo','socket.sendto'):
            raise RuntimeError('unexpected networking')
    sys.addaudithook(offline)
    return names


def logs(root,name):
    path = root/name
    b = path.read_bytes()
    oid = subprocess.check_output(['git','-C',str(root),'rev-parse',PIN+':'+name],text=True).strip()
    check(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==oid,'source changed')
    data = json.loads(b)['simulations']
    check(len(data)==456 and len({(r['task_id'],r['trial']) for r in data})==456,'coverage')
    return data


