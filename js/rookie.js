/* Rookie values and 3-round mock (market/#rookies). Data: #rookie-data. The mock is saved in this browser only. */
(()=>{
const root=document.getElementById('rookie-app'),src=document.getElementById('rookie-data');
if(!root||!src)return;
const D=JSON.parse(src.textContent),KEY='dt-mock-'+D.year;
const E=s=>String(s??'').replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
const NF=n=>n?n.toLocaleString('en-US'):'\u2014';
const id=p=>p[0]+'.'+String(p[1]).padStart(2,'0');
let M={};try{M=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(M))}catch(e){}};
const find=n=>D.pool.find(x=>x[0].toLowerCase()===String(n||'').trim().toLowerCase());
const info=n=>{const x=find(n);return x?x[1]+(x[2]?' \u00b7 '+NF(x[2]):''):''};
const table=(h,rows)=>'<ul class="citems">'+rows.map(r=>'<li><span class="cn"><b>'+E(r[0])+'</b><small>'+E(r[1])+'</small></span><span class="cv">'+NF(r[2])+'</span></li>').join('')+'</ul>';
const valued=D.pool.filter(x=>x[2]);
let h='<details class="cown"><summary>'+D.year+' rookie values (FantasyCalc)</summary>'
 +(valued.length?table('',valued):'<p class="key">FantasyCalc has no '+D.year+' player values yet. Pick values are below.</p>')
 +table('',D.pickvals.map(p=>[p[0],'Pick',p[1]]))+'</details>'
 +'<datalist id="rk-pool">'+D.pool.map(x=>'<option value="'+E(x[0])+'">'+E(info(x[0]))+'</option>').join('')+'</datalist>'
 +'<p class="key">Order is lowest MAXPF first and can move until the season ends. Choose a name or type any player.</p>';
[1,2,3].forEach(r=>{
 h+='<h3 class="rkh">Round '+r+'</h3><ul class="citems">'+D.picks.filter(p=>p[0]===r).map(p=>
  '<li class="rkr"><b class="rkn">'+id(p)+'</b><span class="cn"><b>'+E(p[2])+'</b><small>'+(p[3]?'via '+E(p[3])+' \u00b7 ':'')+'pick value '+NF(p[4])+'</small></span>'
  +'<span class="rkp"><input type="search" list="rk-pool" data-p="'+id(p)+'" value="'+E(M[id(p)])+'" aria-label="Player for pick '+id(p)+'" placeholder="Select rookie"><small>'+E(info(M[id(p)]))+'</small></span></li>').join('')+'</ul>';
});
h+='<div class="ctool"><button type="button" class="btn" data-a="copy">Copy results</button><button type="button" class="btn" data-a="reset">Reset mock</button><span role="status"></span></div>';
root.innerHTML=h;
const inputs=[...root.querySelectorAll('input[data-p]')],say=root.querySelector('[role=status]');
root.addEventListener('change',e=>{
 const i=e.target;if(!i.dataset.p)return;
 const x=find(i.value),n=x?x[0]:i.value.trim();
 if(n&&inputs.some(o=>o!==i&&o.value.toLowerCase()===n.toLowerCase())){say.textContent=n+' is already drafted.';i.value=M[i.dataset.p]||'';return}
 say.textContent='';i.value=n;M[i.dataset.p]=n;i.nextElementSibling.textContent=info(n);save();
});
root.addEventListener('click',e=>{
 const a=e.target.dataset.a;
 if(a==='reset'){M={};save();inputs.forEach(i=>{i.value='';i.nextElementSibling.textContent=''});say.textContent='Mock cleared.'}
 if(a==='copy'){
  const t=D.year+' Dynastree Mock Draft\n'+D.picks.filter(p=>M[id(p)]).map(p=>id(p)+' '+p[2]+': '+M[id(p)]).join('\n');
  (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>say.textContent='Copied.',()=>say.textContent='Copy failed.');
 }
});
})();
