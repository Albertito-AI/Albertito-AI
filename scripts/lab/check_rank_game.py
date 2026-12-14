"""Check every position with independent integer column elimination.

Run python3 scripts/lab/check_rank_game.py [PATH_TO_RANK_DIRECTORY] with Node 18+ on PATH.
"""
from itertools import combinations, product
from math import prod
from pathlib import Path
import json
import subprocess
import sys

CHECK = """
import {rounds,game,score} from './engine.mjs';
const reports = rounds.map((_,i)=>{
 const g=game(i);
 const positions=[];
 for(let mask=0; mask<2**g.cards.length; mask++){
   const chosen=g.cards.flatMap((card,k)=>mask&(1<<k)?[k]:[]);
   if(chosen.length<=g.limit){
     const {rank,status}=score(g,chosen);
     positions.push([mask,rank,status.map(s=>s[0]).join('')]);
   }
 }
 return {g,positions};
});
console.log(JSON.stringify(reports))
"""

def check(actual,expected):
    if actual != expected:
        raise ValueError((actual,expected))

def independent(ds,tiles):
    """Rebuild basis entries directly from indices and unordered pairs."""
    words=list(product(*(range(d) for d in ds)))
    ns=[list(combinations(range(d),2)) for d in ds]
    entries=[]
    for tile in tiles:
        codes=tile['label'].split(' · ')
        pairs=[tuple(map(int,p)) for p in codes]
        code=0
        for options,pair in zip(ns,pairs,strict=True):
            code=code*len(options)+options.index(pair)
        check(code,tile['id'])
        mat=[[prod((u==x)*(v==y)-(u==y)*(v==x)
                   for u,v,(x,y) in zip(row,col,pairs))
               for col in words] for row in words]
        check(sorted([i,j,v] for i,r in enumerate(mat) for j,v in enumerate(r) if v),
              sorted(tile['edges']))
        entries.append(mat)
    return entries

def reference(mats,mask,n):
    a=[[0]*n for _ in range(n)]
    for k,m in enumerate(mats):
        if (mask>>k)&1:
            for i,row in enumerate(m):
                for j,x in enumerate(row):
                    if x:
                        a[i][j]+=x
    # Performing column operations preserves the dependence of each row on
    # previous rows. Each new pivot goes into the next free column.
    rank=0
    state=[]
    for row in a:
        if not any(row):
            state.append('e')
            continue
        p=next((k for k in range(rank,n) if row[k]),None)
        if p is None:
            state.append('d')
            continue
        for r in a:
            r[p],r[rank]=r[rank],r[p]
        lead=row[rank]
        for j in range(rank+1,n):
            c=row[j]
            if c:
                for r in a:
                    r[j]=lead*r[j]-c*r[rank]
        rank+=1
        state.append('i')
    return rank,''.join(state)

def main(path):
    data=json.loads(subprocess.check_output(
        ['node','--input-type=module','-e',CHECK],cwd=path,text=True))
    check(len(data),3)
    for info,(ds,target,limit) in zip(data,[([3,3],9,3),([3,4],12,4),([3,3,3],24,6)]):
        g=info['g']
        check((g['dims'],g['target'],g['limit']),(ds,target,limit))
        mats=independent(ds,g['cards'])
        expected={m for m in range(1<<len(mats)) if m.bit_count()<=limit}
        check({r[0] for r in info['positions']},expected)
        winner=0
        route=sum(1<<g['hand'].index(t) for t in g['route'])
        shortest=limit+1
        for mask,rank,state in info['positions']:
            check((rank,state),reference(mats,mask,prod(ds)))
            if mask==route:
                check(rank,target)
            if rank>=target:
                winner+=1
                shortest=min(shortest,mask.bit_count())
        check(shortest,5 if target==24 else limit)
        print(ds,len(expected),'states,',winner,'winning, minimum',shortest)
if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2] / 'site' / 'math-arcade' / 'rank')
