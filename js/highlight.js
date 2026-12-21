/* Highlight Team (js/highlight.js). A small control at the end of the top bar ("Highlight Team: [handle] [color]"). Pick your handle once and every page that lists
   managers (standings, transactions, issues, ledger, receipts, history, manager pages) outlines your rows, games, trades and name in a color you choose.
   Saved in this browser only (localStorage key "dt-hl" = {h: handle, c: #rrggbb}); no handle picked means no highlight and nothing else changes.
   It works from the manager links that the name-linker above puts on every handle, so it needs no markup on the pages (nav.js loads this file on every normal page; the issue pages, which have their own section bar and do not load nav.js, load it directly with one script tag): a link to /managers/<you>/ is
   "you". The outline goes on the tightest row or card around the link (CONT below); if there is none (a name inside a paragraph) the name itself is marked.
   Content drawn later by other scripts is picked up through a MutationObserver. */
(()=>{if(window.__dtHlDone)return;const find=()=>document.querySelector('nav.sticky .wrap')||document.querySelector('nav .wrap')||document.querySelector('nav');
const go=nav=>{window.__dtHlDone=1;
const KEY='dt-hl',DEF='#45e03a',src=document.currentScript&&document.currentScript.src;
const HANDLES=['Zygon','Hades9mm','C33DeezNutzz','Johnny4Skins','YesChef23','Darkspaces','fumbduckdumbfuck','CMac91','Snipe58','StealingGas','Sarge71','Painty69'];
const CONT='tr,.txr,.tx,.mcard,.pg,.tc,.wire>div,.hz>div,.pcard,.dr,.txg,.txn',STOP='table,tbody,thead,section,main,.wire,.wrap,details,ul,ol,nav,header,footer,body';
let st={};const load=()=>{try{st=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){st={}}if(typeof st!=='object'||st===null)st={}};
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};load();
const style=document.createElement('style');style.textContent='nav .wrap{scrollbar-width:none}nav .wrap::-webkit-scrollbar{display:none}'+
'.hl-ctl{display:flex;align-items:center;gap:.45rem;flex:none;margin-left:auto;padding-left:1rem;font:600 .82rem/1 Oswald,"Arial Narrow",sans-serif;text-transform:uppercase;letter-spacing:.05em;color:var(--mute,#9fb0d6);white-space:nowrap}'+
'.hl-ctl select{font:600 .9rem/1.2 Inter,system-ui,sans-serif;text-transform:none;letter-spacing:0;padding:.3rem .5rem;max-width:11rem;border-radius:8px;border:1px solid var(--line,#233152);background:var(--panel,#111a30);color:#fff}'+
'.hl-ctl input[type=color]{width:1.8rem;height:1.8rem;padding:0;border:1px solid var(--line,#233152);border-radius:50%;background:none;cursor:pointer}'+
'.hl-ctl button{font:600 .8rem/1 Inter,system-ui,sans-serif;padding:.3rem .45rem;border-radius:8px;border:1px solid var(--line,#233152);background:none;color:var(--mute,#9fb0d6);cursor:pointer}'+
'.hl-ctl.on select{border-color:var(--hl)}'+
'tr.hl-me{outline:2px solid var(--hl);outline-offset:-2px;background:color-mix(in srgb,var(--hl) 10%,transparent)}'+
'.hl-me:not(tr){box-shadow:0 0 0 2px var(--hl),0 0 16px color-mix(in srgb,var(--hl) 28%,transparent)}'+
'.hl-me-i{box-shadow:0 0 0 2px var(--hl);border-radius:4px;padding:0 .2em;margin:0 -.2em;background:color-mix(in srgb,var(--hl) 12%,transparent)}';
document.head.appendChild(style);
const box=document.createElement('label');box.className='hl-ctl';box.append('Highlight Team');
const sel=document.createElement('select');sel.setAttribute('aria-label','Highlight team');
const col=document.createElement('input');col.type='color';col.title='Highlight color';col.setAttribute('aria-label','Highlight color');
const rst=document.createElement('button');rst.type='button';rst.textContent='Reset color';rst.title='Back to the default green';
box.append(sel,col,rst);nav.append(box);
const fill=hs=>{const set=new Set(hs);if(st.h)set.add(st.h);const list=[...set].sort((a,b)=>a.toLowerCase()<b.toLowerCase()?-1:1);
 sel.innerHTML='';const none=new Option('Select handle','');sel.add(none);list.forEach(h=>sel.add(new Option(h,h)));sel.value=st.h||''};
const slug=h=>String(h).toLowerCase();
const mgrSlug=a=>{try{const m=new URL(a.getAttribute('href'),location.href).pathname.match(/\/managers\/([^/]+)\/?$/);return m?decodeURIComponent(m[1]).toLowerCase():null}catch(e){return null}};
const mark=()=>{document.querySelectorAll('.hl-me,.hl-me-i').forEach(e=>e.classList.remove('hl-me','hl-me-i'));
 const root=document.documentElement;root.style.setProperty('--hl',st.c||DEF);col.value=st.c||DEF;box.classList.toggle('on',!!st.h);rst.hidden=!st.c;
 if(!st.h)return;const me=slug(st.h);
 document.querySelectorAll('a[href*="managers/"]').forEach(a=>{if(a.closest('nav,header,footer,h1,.ddm,summary')||mgrSlug(a)!==me)return;
  let c=null;for(let p=a.parentElement;p&&p!==document.body;p=p.parentElement){if(p.matches(CONT)){c=p;break}if(p.matches(STOP))break}
  (c||a).classList.add(c?'hl-me':'hl-me-i')});
 /* Second pass by name text, for pages where handles are plain text and not links (the issue pages: wire rows, cards and bold names drawn by issue.js or bold_handles()).
    Rows and cards that mention the handle get the outline (innermost only); a bare bold/inline name outside any outlined row gets the chip. */
 const word=new RegExp('(^|[^A-Za-z0-9_])'+st.h.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'(?![A-Za-z0-9_])','i');
 const hit=[...document.querySelectorAll(CONT)].filter(e=>!e.closest('nav,header,footer,.ddm,.hl-ctl')&&word.test(e.innerText||e.textContent));
 hit.filter(e=>!hit.some(o=>o!==e&&e.contains(o))).forEach(e=>e.classList.add('hl-me'));
 document.querySelectorAll('b,strong,span,em,i').forEach(e=>{if(e.children.length||e.closest('nav,header,footer,h1,.ddm,summary,select,option,label,.hl-me,.hl-me-i,.hl-ctl'))return;
  if(e.textContent.trim().toLowerCase()===me)e.classList.add('hl-me-i')});
 document.querySelectorAll('[data-opp]').forEach(b=>{if(slug(b.dataset.opp)===me){const t=b.closest('tr');if(t)t.classList.add('hl-me')}});
 if(((location.pathname.match(/\/managers\/([^/]+)\//)||[])[1]||'').toLowerCase()===me){const h=document.querySelector('.mhero,.hero');if(h)h.classList.add('hl-me')}};
let t=0;const soon=()=>{clearTimeout(t);t=setTimeout(mark,60)};
sel.onchange=()=>{st.h=sel.value||undefined;if(!st.h)delete st.h;save();mark()};
col.oninput=()=>{st.c=col.value;save();mark()};
rst.onclick=()=>{delete st.c;save();mark()};
addEventListener('storage',e=>{if(e.key===KEY){load();fill(HANDLES);mark()}});
new MutationObserver(rs=>{if(rs.some(r=>[...r.addedNodes].some(n=>n.nodeType===1&&!(n.closest&&n.closest('.hl-ctl')))))soon()}).observe(document.body,{childList:true,subtree:true});
fill(HANDLES);mark();
if(src)fetch(new URL('../data/managers.json',src)).then(r=>r.ok?r.json():null).then(j=>{if(!j)return;
 const list=Array.isArray(j)?j:Array.isArray(j.managers)?j.managers:Object.entries(j).map(([k,v])=>v&&typeof v==='object'?{handle:v.handle||k}:{handle:k});
 const hs=list.map(m=>m&&(m.handle||m.name)).filter(Boolean);if(hs.length){fill([...HANDLES,...hs]);mark()}}).catch(()=>{});};
const n0=find();if(n0)go(n0);else{const o=new MutationObserver(()=>{const x=find();if(x){o.disconnect();go(x)}});o.observe(document.documentElement,{childList:true,subtree:true})}})();
