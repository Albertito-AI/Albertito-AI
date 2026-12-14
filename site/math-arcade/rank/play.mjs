import {rounds,game,score} from './engine.mjs';
const $=id=>document.getElementById(id);
let level,g,sel,undo,moves,clues;
function digits(i){return g.rows[i].join('')}
function url(current){
  return location.href.split('#')[0]+'#'+(level+1)+(current&&sel.length?'-'+sel.join('.'): '');
}
function tileButton(card,k){
  const b=document.createElement('button');
  b.className='tile';
  b.setAttribute('aria-label','Tile '+card.label+'. Covers rows '+card.edges.map(([i])=>digits(i)).join(', '));
  const pic=document.createElement('span');
  pic.className='icon'; pic.setAttribute('aria-hidden','true');
  pic.style.gridTemplateColumns='repeat('+(level===2?9:g.dims[1])+',1fr)';
  for(let i=0;i<g.rows.length;i++){
    const dot=document.createElement('i');
    if(card.edges.some(edge=>edge[0]===i)) dot.className='on';
    pic.append(dot);
  }
  const label=document.createElement('span');
  label.textContent=card.label;
  b.append(pic,label);
  const mark=document.createElement('span');mark.className='mark';mark.setAttribute('aria-hidden','true');mark.textContent='✓';b.append(mark);
  b.onclick=()=>{
    if(!sel.includes(k)&&sel.length>=g.limit){
      $('help').textContent='All slots are full. Tap a marked tile to release it first.';return;
    }
    undo.push([...sel]);moves++;
    sel=sel.includes(k)?sel.filter(i=>i!==k):[...sel,k];
    draw();
  };
  return b;
}
function draw(){
  const {a,rank,status}=score(g,sel), won=rank>=g.target;
  $('meter').innerHTML='<b>'+rank+'</b> / '+g.target+' rank';
  $('progress').style.setProperty('--pct',(100*rank/g.target)+'%');
  $('board').classList.toggle('won',won);
  $('spent').textContent=sel.length+' / '+g.limit+' tiles';
  const empty=status.filter(v=>v==='empty').length;
  $('remaining').textContent=empty+' empty';
  $('help').textContent=''; $('copied').textContent='';
  $('undo').disabled=!undo.length; $('clear').disabled=!sel.length&&!moves;
  $('hint').disabled=won;
  Array.from($('cards').children).forEach((b,k)=>{
    b.setAttribute('aria-pressed',sel.includes(k));
    b.setAttribute('aria-disabled',sel.length>=g.limit&&!sel.includes(k));
  });
  $('rows').replaceChildren(...status.map((v,i)=>{
    const cell=document.createElement('span');
    cell.className=v;
    cell.textContent=digits(i)+' '+({independent:'✓',dependent:'≈',empty:'·'})[v];
    cell.setAttribute('aria-label','Row '+digits(i)+' '+v);
    return cell;
  }));
  $('matrix').textContent=a.map((r,i)=>digits(i)+'  →  '+(r.map((v,j)=>v?digits(j)+' ('+(v>0n?'+1':'−1')+')':null).filter(Boolean).join(', ')||'zero')).join('\n');
  let message='Pick a tile. Its miniature pattern shows the rows it covers.';
  if(sel.length){
    const need=Math.max(0,empty-(status.length-g.target));
    message=need?'Cover at least '+need+' more '+(need===1?'row':'rows')+'. Look for a pattern that reaches empty spaces.':'You have enough rows covered. Try a different combination to remove dependence.';
  }
  if(sel.length===g.limit&&!won)message='Swap one tile. '+message;
  if(won){
    const comment=['Three tiles give nine independent rows. One tile alone gives four.',
      'All twelve rows count. See how switching the shape changed the puzzle.',
      sel.length===5?'Bonus! Five tiles suffice. Can you prove why four fail?':'You found 24 independent rows. Bonus challenge. Try to do it with just five tiles.'][level];
    message='Solved! '+comment+' '+moves+' moves here, '+clues+' hints.';
  }
  $('feedback').textContent=message;
  $('next').hidden=!won;
  $('next').textContent=level===2?'Explore the proof ↗':'Next round →';
}
function begin(){
  const m=location.hash.match(/^#([1-3])(?:-([0-9.]{1,20}))?$/);
  level=m?Number(m[1])-1:0;
  g=game(level);
  const parsed=m?.[2]?.split('.')||[];
  sel=parsed.length<=g.limit&&new Set(parsed).size===parsed.length&&parsed.every(v=>/^(?:[0-9]|1[01])$/.test(v)&&Number(v)<g.cards.length)?parsed.map(Number):[];
  undo=[];moves=0;clues=0;
  Array.from($('rounds').children).forEach((b,i)=>b.setAttribute('aria-pressed',level===i));
  $('stage').textContent='0'+(level+1)+' / '+g.name+' · '+g.dims.join(' × ');
  $('target').textContent='Reach rank '+g.target+' with at most '+g.limit+' tiles';
  $('rows').style.setProperty('--width',level===2?3:g.dims[1]);
  $('rows').classList.toggle('deep',level===2);
  $('cards').replaceChildren(...g.cards.map(tileButton));
  draw();
}
rounds.forEach((r,i)=>{
  const b=document.createElement('button');b.textContent='0'+(i+1);
  b.setAttribute('aria-label','Round '+(i+1)+', '+r.name);
  b.onclick=()=>{ if(i!==level)location.hash=String(i+1); };
  $('rounds').append(b);
});
$('undo').onclick=()=>{if(undo.length){sel=undo.pop();moves++;draw()}};
$('clear').onclick=()=>{sel=[];undo=[];moves=0;clues=0;draw()};
$('hint').onclick=()=>{
  clues++;
  if(clues===1){$('help').textContent=g.clue;return}
  const off=sel.find(k=>!g.route.includes(g.cards[k].id));
  const tile=off!==undefined?g.cards[off]:g.cards.find((v,k)=>g.route.includes(v.id)&&!sel.includes(k));
  if(tile) $('help').textContent='One possible route. '+(off!==undefined?'Remove ':'Add ')+tile.label+'.';
};
$('next').onclick=()=>{if(level===2)location.href='../../tan-rank-lab/';else location.hash=String(level+2)};
async function share(current){
  const link=url(current);
  try{await navigator.clipboard.writeText(link);$('copied').textContent=current?'Position link copied.':'Puzzle link copied.'}
  catch{const a=document.createElement('a');a.href=link;a.textContent=link;$('copied').replaceChildren('Copy this link ',a)}
}
$('link').onclick=()=>share(false);$('state').onclick=()=>share(true);
window.addEventListener('hashchange',()=>{begin();$('board').focus()});
begin();
