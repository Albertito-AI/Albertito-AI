/* Each listed word is a Kronecker product of elementary skew matrices.
   A pair ab means E_ab − E_ba. The first digit is the first factor. */
export const rounds = [
  {name:'The square', dims:[3,3], target:9, hand:[0,1,2,3,4,5,6,7,8], route:[0,4,8],
    clue:'Try three tiles with three different first pairs and three different last pairs.'},
  {name:'The stretch', dims:[3,4], target:12, hand:[0,1,3,5,8,9,11,12,14,15,17], route:[0,11,14,15],
    clue:'Look for two tiles that share a first pair but split the four digits in the second position between them.'},
  {name:'The exception', dims:[3,3,3], target:24, hand:[0,2,5,6,7,9,12,13,15,18,20,24], route:[0,5,7,13,15,20],
    clue:'The rank of this skew matrix is even. Aim to leave at most three rows empty. Then check for dependence.'}
];
function words(groups) {
  return groups.reduce((vs,g)=>vs.flatMap(v=>g.map(a=>[...v,a])),[[]]);
}
export function game(level) {
  const round=rounds[level];
  const letters=round.dims.map(n=>Array.from({length:n},(_,i)=>i));
  const rows=words(letters);
  const basis=words(letters.map(ns=>ns.flatMap(i=>ns.slice(i+1).map(j=>[i,j]))));
  const cards=round.hand.map(id=>{
    const pairs=basis[id];
    const edges=[];
    rows.forEach((row,i)=>{
      let j=0, s=1;
      for(let k=0;k<row.length;k++) {
        const [a,b]=pairs[k];
        if(row[k]!==a && row[k]!==b) return;
        j=j*round.dims[k]+(row[k]===a?b:a);
        if(row[k]===b) s=-s;
      }
      edges.push([i,j,s]);
    });
    return {id,label:pairs.map(p=>p.join('')).join(' · '),edges};
  });
  return {...round,rows,cards,limit:round.route.length};
}
// Integer row elimination, keeping each original row's independence status.
export function score(g,chosen) {
  const a=g.rows.map(()=>g.rows.map(()=>0n));
  for (const k of chosen) for(const [i,j,s] of g.cards[k].edges) a[i][j]+=BigInt(s);
  const basis=[];
  const status=a.map(row=>{
    if(!row.some(Boolean)) return 'empty';
    let v=row;
    for(const [p,b] of basis) {
      const c=v[p];
      if(c!==0n) v=v.map((x,i)=>x*b[p]-b[i]*c);
    }
    const p=v.findIndex(Boolean);
    if(p===-1) return 'dependent';
    basis.push([p,v]);
    return 'independent';
  });
  return {a,status,rank:basis.length};
}
