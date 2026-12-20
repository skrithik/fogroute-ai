// FogRoute AI
const $=s=>document.querySelector(s), form=$('#trip'), results=$('#results')
let latest,sharedView,explanation
let current, key, busy=false, mode='clear'
const names={clear:'Clear day · Sample',fog:'Dense fog · Simulation',live:'Live weather'}
const date=new Date(Date.now()+19800000).toISOString().slice(0,10)
form.elements.depart.value=date+'T04:00'
async function request(path,data){
 const res=await fetch('/api/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{})
 const r=await res.json()
 if(!res.ok)throw Error(r.error||'Request failed')
 return r
}
async function run(fn){
 if(busy)return
 busy=true
 $('#error').textContent=''
 document.querySelectorAll('button,form input,select').forEach(el=>el.disabled=true)
 try{await fn()}catch(e){$('#error').textContent=t(e.message)}
 finally{busy=false;document.querySelectorAll('button,form input,select').forEach(el=>el.disabled=false)}
}
function timeline(p,r){
 const row=(label,time,kind='')=>`<li class="${kind}"><span>${label}</span><b>${localTime(time)}</b></li>`
 if(r.visibility===null)return ''
 const items=[row(hi?t(p.hub)+' आगमन':'Arrive in '+p.hub,r.delay?'<s>'+r.scheduled.slice(-5)+'</s> '+localTime(r.expected):r.expected)]
 const ready=row(hi?minutes(Number(p.transfer))+' बाद तैयार':'Ready after '+Number(p.transfer)+' min',r.ready)
 const original=row(t('Original train departs'),r.connection,r.margin<0?'lost':'')
 if(r.margin<0)items.push(original,ready)
 else {
   items.push(ready)
   if(r.pick.name!=='Original train')items.push(original)
 }
 items.push(row(hi?t(r.pick.name)+' में चढ़ें':'Board '+r.pick.name,r.pick.leave,'board'),row(hi?t(p.end)+' आगमन':'Reach '+p.end,r.pick.arrival,'finish'))
 return '<ol class="timeline" aria-label="'+t('Journey timeline in IST')+'">'+items.join('')+'</ol>'
}

function labels(o,i,options){
 const tags=[]
 if(i===0)tags.push('Recommended')
 if(o.arrival_minutes===Math.min(...options.map(item=>item.arrival_minutes)))tags.push('Fastest')
 if(o.cost===Math.min(...options.map(item=>item.cost)))tags.push('Cheapest')
 return tags.map(name=>'<span class="tag">'+t(name)+'</span>').join('')||t('Alternative')
}

function riskPanel(r){
 if(!r.risk)return '<div class="risk">'+t('Risk index unavailable')+'</div>'
 const {score,level}=r.risk
 return `<div class="risk" data-level="${level}">
 <div><b>${t(level)} ${hi?"जोखिम":"risk"} · ${score}/100</b><small>${t('Model index, not a probability')}</small></div>
 <div class="track" role="meter" aria-label="${t('Original connection risk index')}" aria-valuenow="${score}"
 aria-valuemin="0" aria-valuemax="100" aria-valuetext="${t(level)} ${hi?"जोखिम":"risk"}, ${score} / 100">
 <span style="width:${score}%"></span></div></div>`
}

const priorityNotes={
 balanced:'Balanced ranking weighs arrival, extra fare and transfer time.',
 fastest:'Earliest arrival first, including next-day services.',
 cheapest:'Lowest extra fare first.',
 buffer:'Most time left after changing platforms first.'
}
function render(p,r){
 latest=r
 const bad=r.status!=='On track'
 const metric=(title,val)=>'<div><small>'+t(title)+'</small><b>'+val+'</b></div>'
 const unknown=r.visibility===null
 results.innerHTML=`<div class="grid">
 <section class="map"><div class="row"><h2>${t(p.start)} → ${t(p.end)}</h2><small>${t(names[p.mode])}</small></div>
 ${routeMap(p,r)}
 <div class="weather">${metric('Visibility',unknown?'—':metres(r.visibility))}${metric('Temperature',unknown?'—':r.temp+'°C')}${metric('Modelled delay',unknown?'—':'+'+minutes(r.delay))}</div>
 <small>${t('Select a city · Illustrative links · Rivers by Natural Earth')}</small></section>
 <section><div class="row"><h2>${t('Original connection')}</h2><span class="badge ${bad?'warn':''}">${t(r.status)}</span></div>
 <div class="margin ${bad?'negative':''}">${unknown?t('Unavailable'):(r.margin>0?'+':'')+minutes(r.margin)}</div>
 <p>${t(unknown?'Current weather could not be loaded.':r.margin<0?'Shortfall after changing platforms':'Spare time after changing platforms')}</p>
 ${riskPanel(r)}
 ${timeline(p,r)}
 </section></div>
 <section id="options"><div class="row"><h2>${t('Journey options')}</h2><p>${advice(p,r)}</p><button id="explain">${t('✧ Explain choice')}</button></div>
 <div id="why" class="note" hidden></div>
 <div class="services">
 ${unknown?'':r.options.map((o,i)=>`<div class="option ${o.name===r.pick.name?'chosen':''}"><div class="service"><b>${t(o.name)}</b><small class="blue">${labels(o,i,r.options)}</small></div>${metric(hi?t(p.hub)+' से':'From '+p.hub,localTime(o.leave))}${metric(hi?t(p.end)+' तक':'To '+p.end,localTime(o.arrival))}${metric('Buffer',minutes(o.buffer))}${metric('Extra','₹'+o.cost)}<button data-index="${i}" aria-pressed="${o.name===r.pick.name}" class="${o.name===r.pick.name?'primary':''}">${t(o.name===r.pick.name?'✓ Selected':'Choose')}</button></div>`).join('')}
 </div><small>${t(priorityNotes[r.preference])} ${!unknown&&r.visibility<200?t('Bus excluded below 200 m visibility.'):''} ${key?t('Family sharing on')+' · ':''}</small>${key?'<button id="stop">'+t('Stop updates')+'</button>':''}</section>`
 showExplanation()
 bindRouteMap(p,r)
 document.querySelectorAll('[data-index]').forEach(btn=>btn.onclick=()=>update({...p,choice:r.options[btn.dataset.index].name}))
 $('#explain').onclick=()=>run(async()=>{
 explanation=await request('explain',p)
 showExplanation()
 })
 if(key)$('#stop').onclick=()=>{key=null;render(p,r)}
}
function showExplanation(){
 if(!explanation)return
 $('#why').hidden=false
 $('#why').textContent=hi?explanation.text_hi:explanation.text
}
function update(p){
 return run(async()=>{
   let r
   try{r=await request('plan',p)}
   catch(e){
     if(!p.choice||p.mode!=='live')throw e
     p={...p,choice:''}
     r=await request('plan',p)
     $('#error').textContent=t('The previous service is no longer available. Review the new selection.')
   }
   explanation=null
   current=p
   mode=p.mode
   document.querySelectorAll('[data-mode]').forEach(btn=>{
     btn.classList.toggle('active',btn.dataset.mode===mode)
     btn.setAttribute('aria-pressed',btn.dataset.mode===mode)
   })
   if(key){
     try{await request('share',{...p,...key})}
     catch(e){$('#error').textContent=t('Family view may be outdated.')+' '+t(e.message)}
   }
   render(p,r)
 })
}
function submit(next){
 if(form.reportValidity())return update({...Object.fromEntries(new FormData(form)),mode:next})
}
$('#preference').onchange=async()=>{
 const previous=current?.preference||'balanced'
 await submit(mode)
 $('#preference').value=current?.preference||previous
}
form.onsubmit=e=>{e.preventDefault();submit(mode)}
document.querySelectorAll('[data-mode]').forEach(btn=>btn.onclick=()=>submit(btn.dataset.mode))
$('#share').onclick=()=>run(async()=>{
 if(!current)throw Error('Plan a trip first.')
 key=await request('share',{...current,...key})
 $('#link').value=$('#open').href=location.origin+'/?trip='+key.id+(hi?'&lang=hi':'')
 $('#copy').textContent=t('Copy link')
 render(current,latest)
 $('#dialog').showModal()
})
$('#copy').onclick=async()=>{
 $('#link').select()
 try{await navigator.clipboard.writeText($('#link').value);$('#copy').textContent=t('Copied')}
 catch{$('#copy').textContent=t('Press Ctrl+C')}
}
const id=new URLSearchParams(location.search).get('trip')
function drawFamily(){
 const r=sharedView
 if(!r){$('#family').textContent=t('No current trip information.');return}
 const updated=new Date(r.updated*1000).toLocaleString(hi?'hi-IN':'en-IN',{timeZone:'Asia/Kolkata',hour12:false})
 $('#family').innerHTML=`<small>${t('Family view')} · ${t(names[r.mode])}</small>
 <h1>${t(r.start)} → ${t(r.end)}</h1>
 <p>${hi?t(r.hub)+' होते हुए':'Via '+r.hub} · ${t('Original connection')}: ${t(r.status)}</p>
 <div class="note"><b>${t(r.service)}</b><h2>${hi?'अनुमानित आगमन':'ETA'} ${localTime(r.arrival)} IST</h2></div>
 <p>${hi?'आखिरी अपडेट':'Updated'} ${updated} IST · ${hi?'हर 5 सेकंड में जाँच':'Checks every 5 seconds'}</p>`
}
async function family(){
 try{
   sharedView=await request('trip/'+encodeURIComponent(id))
   $('#error').textContent=''
 }catch(e){$('#error').textContent=t(e.message);sharedView=null}
 drawFamily()
 setTimeout(family,5000)
}
if(id && new URLSearchParams(location.search).get('lang')==='hi')hi=true
setLanguage()
$('#language').onchange=e=>{
 hi=e.target.value==='hi'
 try{localStorage.setItem('fogroute.language',e.target.value)}catch{}
 if(id)history.replaceState(null,'','/?trip='+encodeURIComponent(id))
 setLanguage()
 if(id)drawFamily()
 else if(current)render(current,latest)
}
if(id){
 $('#planner').hidden=$('#share').hidden=true
 $('#family').hidden=false
 family()
}else{
 submit(mode)
 setInterval(()=>{
   if(mode==='live'&&!busy&&!document.hidden&&current)update({...current})
 },600000)
}
