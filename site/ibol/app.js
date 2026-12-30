/* MIT. Local-only practice state. No network requests, analytics or storage. */
"use strict";
(() => {
const data=window.IBOL, $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
const pdf=page=>data.book.pdf_url+'#page='+(page+2);
function link(text,href){const a=el('a',text);a.href=href;return a;}
function feedback(target,correct,answerText,explanation,source){target.replaceChildren(el('p',correct?'Correct on the stated facts.':'Revisit the distinction. The best answer is '+answerText),el('p',explanation),el('p','Source: '+source+'.','source'));}
function choices(target,items,answer,onAnswer){items.forEach((text,i)=>{const b=el('button',String.fromCharCode(65+i)+'. '+text,'choice');b.type='button';b.addEventListener('click',()=>{for(const c of target.children)c.disabled=true;b.classList.add(i===answer?'correct':'incorrect');target.children[answer].classList.add('correct');onAnswer(i===answer,target.children[answer].textContent);});target.append(b);});}

for(const l of data.lessons){
 const d=el('details');d.id='lesson-'+l.id;const s=el('summary');s.append(el('span',String(l.id).padStart(2,'0')),document.createTextNode(l.title));d.append(s);const body=el('div',undefined,'lesson-body');
 body.append(el('p','Chapter '+l.id+', printed pp. '+l.pages.join('–')+'; '+l.sections+'.','small'),link('Open the reading',pdf(l.pages[0])),el('h4','Learning goals'));const ul=el('ul');l.goals.forEach(x=>ul.append(el('li',x)));body.append(ul,el('h4','Reading guide'),el('p',l.guide),el('h4','90-minute seminar'));const plan=el('ul',undefined,'timing');l.plan.forEach(x=>plan.append(el('li',x.minutes+' minutes: '+x.activity)));body.append(plan);
 for(const [key,title] of [['exercise','Constructed exercise'],['answer','Facilitator commentary'],['challenge','Challenge for discussion'],['exit','Exit task']])body.append(el('h4',title),el('p',l[key]));body.append(link('Download this lesson','lessons/'+String(l.id).padStart(2,'0')+'.md'));d.append(body);$('lessons').append(d);
 const option=el('option','Chapter '+l.id);option.value=String(l.id);$('quiz-chapter').append(option);
}
function openSharedLesson(){
 const id=location.hash.slice(1);
 if(!/^lesson-[0-9]+$/.test(id))return;
 const lesson=$(id);
 if(lesson && lesson.parentElement===$('lessons'))lesson.open=true;
}
window.addEventListener('hashchange',openSharedLesson);
openSharedLesson();
$('guide-search').addEventListener('input',()=>{const q=$('guide-search').value.trim().toLocaleLowerCase();$('search-results').replaceChildren();if(!q){$('search-status').textContent='Search covers companion guides, goals and exercises, not the full book.';return;}const found=data.lessons.filter(l=>[l.title,l.guide,l.exercise,...l.goals].join(' ').toLocaleLowerCase().includes(q));$('search-status').textContent=found.length+' matching guide'+(found.length===1?'':'s')+'. Full-book text is not searched.';for(const l of found){const r=el('article',undefined,'search-result');const a=link('Chapter '+l.id+': '+l.title,'#lesson-'+l.id);a.addEventListener('click',()=>{$('lesson-'+l.id).open=true;});r.append(a,el('p',l.guide.slice(0,230)+'…'));$('search-results').append(r);}});

let questions=[],qi=0,score=0;
const reviewChapters=new Set();
function quizProgress(){
 $('quiz-progress').textContent='Question '+(qi+1)+' of '+questions.length+' · '+score+' correct';
}
function addReviewLinks(){
 if(!reviewChapters.size)return;
 const links=el('ul');
 for(const l of data.lessons){
  if(!reviewChapters.has(l.id))continue;
  const li=el('li'),a=link('Chapter '+l.id+': '+l.title,'#lesson-'+l.id);
  a.addEventListener('click',()=>{$('lesson-'+l.id).open=true;});
  li.append(a);links.append(li);
 }
 $('quiz-card').append(el('h4','Revisit these chapters'),links);
}
function startQuiz(){reviewChapters.clear();questions=data.quiz.filter(q=>$('quiz-chapter').value==='all'||String(q.chapter)===$('quiz-chapter').value);qi=0;score=0;renderQuiz();}
function renderQuiz(focus=false){const q=questions[qi];$('quiz-feedback').replaceChildren();$('quiz-next').disabled=true;$('quiz-next').hidden=false;$('quiz-next').textContent=qi===questions.length-1?'Show result':'Next question';quizProgress();const box=$('quiz-card');box.replaceChildren(el('p','CHAPTER '+q.chapter,'eyebrow'),el('h3',q.question));const c=el('div',undefined,'choices');box.append(c);const heading=box.querySelector('h3');heading.tabIndex=-1;if(focus)heading.focus();choices(c,q.options,q.answer,(correct,answerText)=>{if(correct)score++;else reviewChapters.add(q.chapter);quizProgress();feedback($('quiz-feedback'),correct,answerText,q.explanation,q.source);$('quiz-next').disabled=false;});}
$('quiz-restart').addEventListener('click',startQuiz);$('quiz-chapter').addEventListener('change',startQuiz);$('quiz-next').addEventListener('click',()=>{if(qi>=questions.length)return;qi++;if(qi===questions.length){$('quiz-card').replaceChildren(el('h3',score+' of '+questions.length+' correct'),el('p','Review the explanations and revisit the chapter passages. These questions test distinctions on supplied facts.'));$('quiz-feedback').replaceChildren();addReviewLinks();$('quiz-progress').textContent='Practice complete';$('quiz-next').hidden=true;$('quiz-next').disabled=true;const h=$('quiz-card').querySelector('h3');h.tabIndex=-1;h.focus();}else renderQuiz(true);});startQuiz();

data.cases.forEach((c,i)=>{const o=el('option',c.title);o.value=String(i);$('case-select').append(o);});
function renderCase(){const c=data.cases[Number($('case-select').value)];$('case-feedback').replaceChildren();const box=$('case-card');box.replaceChildren(el('p','FICTIONAL FILE '+c.id,'eyebrow'),el('h3',c.title),el('p',c.facts),el('p',c.question));const opts=el('div',undefined,'choices');box.append(opts);choices(opts,c.options,c.answer,(correct,answerText)=>feedback($('case-feedback'),correct,answerText,c.explanation,c.source));}
$('case-select').addEventListener('change',renderCase);$('case-reset').addEventListener('click',renderCase);renderCase();
let si=0,ss=0;const categories=['Legal position','Value movement','Institutional information'];
function sortProgress(){
 $('sort-progress').textContent='Card '+(si+1)+' of '+data.sorter.length+' · '+ss+' correct';
}
function renderSort(){const card=data.sorter[si];sortProgress();$('sort-prompt').textContent=card.text;$('sort-feedback').replaceChildren();$('sort-next').disabled=true;$('sort-next').hidden=false;$('sort-next').textContent=si===data.sorter.length-1?'Show result':'Next card';$('sort-options').replaceChildren();choices($('sort-options'),categories,categories.indexOf(card.category),(correct,answerText)=>{if(correct)ss++;sortProgress();feedback($('sort-feedback'),correct,answerText,card.why,'Chapter 1, pp. 35–41');$('sort-next').disabled=false;});}
$('sort-next').addEventListener('click',()=>{if(si>=data.sorter.length)return;si++;if(si===data.sorter.length){$('sort-prompt').textContent=ss+' of '+data.sorter.length+' correctly sorted.';$('sort-progress').textContent='Sorting complete';$('sort-options').replaceChildren();$('sort-feedback').replaceChildren(el('p','Keep the purpose of the record explicit. A document can inform several inquiries without making their conclusions identical.'));$('sort-next').hidden=true;$('sort-next').disabled=true;}else renderSort();$('sort-prompt').tabIndex=-1;$('sort-prompt').focus();});$('sort-restart').addEventListener('click',()=>{si=0;ss=0;renderSort();});renderSort();
$('copy-citation').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('citation-text').textContent);$('copy-status').textContent='Citation copied.';}catch(_){$('copy-status').textContent='Select and copy the citation above. Clipboard access is unavailable here.';}});
})();
