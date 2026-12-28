/* Rookie board and 3-round mock draft (market/#rookies). Data: #rookie-data. */
(()=>{
const root=document.getElementById('rookie-app'),src=document.getElementById('rookie-data');
if(!root||!src)return;
const D=JSON.parse(src.textContent);
const E=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const NF=n=>n?n.toLocaleString('en-US'):'\u2014';
const id=p=>p[0]+'.'+String(p[1]).padStart(2,'0');
/* pool is already in value order; unvalued players keep the order of data/rookies.json */
const P=D.pool.map((x,i)=>({n:x[0],p:x[1],v:x[2],rank:i+1,base:x[2]||Math.round(9000*Math.pow(.93,i))}));
const teams=Object.keys(D.teams).sort((a,b)=>a.localeCompare(b));
let me='',str={},made=[],taken=new Set();
const row=(l,title,sub,end)=>'<li><b class="rkn">'+l+'</b><span class="cn"><b>'+E(title)+'</b><small>'+E(sub)+'</small></span>'+end+'</li>';
const val=v=>'<span class="cv">'+NF(v)+'</span>';
/* need: how thin a team is at a position against the league average, limited to -15% / +20% */
function score(team,x){
 if(!(x.p in str[team]))return x.base;
 const avg=teams.reduce((s,t)=>s+str[t][x.p],0)/teams.length;
 return x.base*Math.min(1.2,Math.max(.85,Math.sqrt(avg/(str[team][x.p]||1))));
}
function take(x){
 const k=D.picks[made.length];made.push(x);taken.add(x);
 if(x.p in str[k[2]])str[k[2]][x.p]+=x.base;
}
const left=()=>P.filter(x=>!taken.has(x));
function auto(){
 while(made.length<D.picks.length){
  const t=D.picks[made.length][2],a=left();
  if(t===me||!a.length)break;
  take(a.reduce((b,x)=>score(t,x)>score(t,b)?x:b));
 }
}
root.innerHTML='<details class="cown"><summary>'+D.year+' draft order and pick values</summary>'
 +[1,2,3].map(r=>'<h3 class="rkh">Round '+r+'</h3><ul class="citems">'+D.picks.filter(p=>p[0]===r).map(p=>
   row(id(p),p[2],p[3]?'via '+p[3]:'Own pick',val(p[4]))).join('')+'</ul>').join('')+'</details>'
 +'<h3 class="rkh">'+D.year+' incoming rookies</h3>'
 +(P.some(x=>x.v)?'':'<p class="key">FantasyCalc has not valued these players yet, so this is a starter ranking.</p>')
 +'<ul class="citems rkl">'+P.map(x=>row(x.rank,x.n,x.p,val(x.v))).join('')+'</ul>'
 +'<div class="ctool"><button type="button" class="btn" data-a="open">Mock draft</button></div><div id="rk-mock"></div>';
const box=root.querySelector('#rk-mock');
function setup(){
 box.innerHTML='<div class="ctool"><label class="cl">Your team<select id="rk-team">'+teams.map(t=>'<option value="'+E(t)+'">'+E(t)+'</option>').join('')
  +'</select></label><button type="button" class="btn" data-a="start">Start draft</button></div>';
}
function draw(){
 const k=D.picks[made.length],on=k&&left().length;
 const mine=D.picks.filter(p=>p[2]===me).map(id);
 let h='<h3 class="rkh">'+(on?'On the clock: '+id(k)+' '+E(me):'Draft complete')+'</h3><p class="key">'
  +(mine.length?E(me)+' picks at '+mine.join(', ')+'.':E(me)+' owns no picks in rounds 1 to 3.')+'</p>';
 if(on)h+='<ul class="citems rkl">'+left().map(x=>row(x.rank,x.n,x.p+' \u00b7 '+NF(x.v),'<button type="button" class="ca" data-i="'+(x.rank-1)+'" aria-label="Draft '+E(x.n)+'">+</button>')).join('')+'</ul>';
 h+='<div class="ctool"><button type="button" class="btn" data-a="open">New draft</button><button type="button" class="btn" data-a="copy">Copy results</button><span role="status"></span></div>';
 [1,2,3].forEach(r=>{
  const rows=made.map((x,i)=>[D.picks[i],x]).filter(a=>a[0][0]===r);
  if(rows.length)h+='<h3 class="rkh">Round '+r+'</h3><ul class="citems">'+rows.map(([p,x])=>
   row(id(p),x.n,x.p+' \u00b7 '+p[2]+(p[3]?' via '+p[3]:''),p[2]===me?'<span class="cv">You</span>':'')).join('')+'</ul>';
 });
 box.innerHTML=h;
}
root.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 const a=b.dataset.a;
 if(a==='open')setup();
 if(a==='start'){me=box.querySelector('#rk-team').value;str=JSON.parse(JSON.stringify(D.teams));made=[];taken=new Set();auto();draw()}
 if(b.dataset.i){take(P[+b.dataset.i]);auto();draw()}
 if(a==='copy'){
  const say=box.querySelector('[role=status]');
  const t=D.year+' Dynastree Mock Draft ('+me+')\n'+made.map((x,i)=>id(D.picks[i])+' '+D.picks[i][2]+': '+x.n).join('\n');
  (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>say.textContent='Copied.',()=>say.textContent='Copy failed.');
 }
});
})();
