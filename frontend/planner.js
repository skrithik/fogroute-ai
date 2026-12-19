const $=s=>document.querySelector(s), form=$('#trip'), results=$('#results')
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
 try{await fn()}catch(e){$('#error').textContent=e.message}
 finally{busy=false;document.querySelectorAll('button,form input,select').forEach(el=>el.disabled=false)}
}
function timeline(p,r){
 const row=(label,time,kind='')=>`<li class="${kind}"><span>${label}</span><b>${time}</b></li>`
 if(r.visibility===null)return ''
 const items=[row('Arrive in '+p.hub,r.delay?'<s>'+r.scheduled.slice(-5)+'</s> '+r.expected:r.expected)]
 const ready=row('Ready after '+Number(p.transfer)+' min',r.ready)
 const original=row('Original train departs',r.connection,r.margin<0?'lost':'')
 if(r.margin<0)items.push(original,ready)
 else {
   items.push(ready)
   if(r.pick.name!=='Original train')items.push(original)
 }
 items.push(row('Board '+r.pick.name,r.pick.leave,'board'),row('Reach '+p.end,r.pick.arrival,'finish'))
 return '<ol class="timeline" aria-label="Journey timeline in IST">'+items.join('')+'</ol>'
}

function labels(o,i,options){
 const tags=[]
 if(i===0)tags.push('Recommended')
 if(o.arrival_minutes===Math.min(...options.map(item=>item.arrival_minutes)))tags.push('Fastest')
 if(o.cost===Math.min(...options.map(item=>item.cost)))tags.push('Cheapest')
 return tags.map(name=>'<span class="tag">'+name+'</span>').join('')||'Alternative'
}

function riskPanel(r){
 if(!r.risk)return '<div class="risk">Risk index unavailable</div>'
 const {score,level}=r.risk
 return `<div class="risk" data-level="${level}">
 <div><b>${level} risk · ${score}/100</b><small>Model index, not a probability</small></div>
 <div class="track" role="meter" aria-label="Original connection risk index" aria-valuenow="${score}"
 aria-valuemin="0" aria-valuemax="100" aria-valuetext="${level} risk, ${score} out of 100">
 <span style="width:${score}%"></span></div></div>`
}

const priorityNotes={
 balanced:'Balanced ranking weighs arrival, extra fare and transfer time.',
 fastest:'Earliest arrival first, including next-day services.',
 cheapest:'Lowest extra fare first.',
 buffer:'Most time left after changing platforms first.'
}
function render(p,r){
 const bad=r.status!=='On track'
 const metric=(title,val)=>'<div><small>'+title+'</small><b>'+val+'</b></div>'
 const unknown=r.visibility===null
 results.innerHTML=`<div class="grid">
 <section class="map"><div class="row"><h2>${p.start} → ${p.end}</h2><small>${names[p.mode]}</small></div>
 ${routeMap(p,r)}
 <div class="weather">${metric('Visibility',unknown?'—':r.visibility+' m')}${metric('Temperature',unknown?'—':r.temp+'°C')}${metric('Modelled delay',unknown?'—':'+'+r.delay+' min')}</div>
 <small>Select a city · Illustrative links · Rivers by Natural Earth</small></section>
 <section><div class="row"><h2>Original connection</h2><span class="badge ${bad?'warn':''}">${r.status}</span></div>
 <div class="margin ${bad?'negative':''}">${unknown?'Unavailable':(r.margin>0?'+':'')+r.margin+' min'}</div>
 <p>${unknown?'Current weather could not be loaded.':r.margin<0?'Shortfall after changing platforms':'Spare time after changing platforms'}</p>
 ${riskPanel(r)}
 ${timeline(p,r)}
 </section></div>
 <section id="options"><div class="row"><h2>Journey options</h2><p>${r.advice}</p><button id="explain">✧ Explain choice</button></div>
 <div id="why" class="note" hidden></div>
 <div class="services">
 ${unknown?'':r.options.map((o,i)=>`<div class="option ${o.name===r.pick.name?'chosen':''}"><div class="service"><b>${o.name}</b><small class="blue">${labels(o,i,r.options)}</small></div>${metric('From '+p.hub,o.leave)}${metric('To '+p.end,o.arrival)}${metric('Buffer',o.buffer+' min')}${metric('Extra','₹'+o.cost)}<button data-index="${i}" aria-pressed="${o.name===r.pick.name}" class="${o.name===r.pick.name?'primary':''}">${o.name===r.pick.name?'✓ Selected':'Choose'}</button></div>`).join('')}
 </div><small>${priorityNotes[r.preference]} ${!unknown&&r.visibility<200?'Bus excluded below 200 m visibility.':''} ${key?'Family sharing on · ':''}</small>${key?'<button id="stop">Stop updates</button>':''}</section>`
 bindRouteMap(p,r)
 document.querySelectorAll('[data-index]').forEach(btn=>btn.onclick=()=>update({...p,choice:r.options[btn.dataset.index].name}))
 $('#explain').onclick=()=>run(async()=>{
 const x=await request('explain',p)
 $('#why').hidden=false
 $('#why').textContent=x.text
 })
 if(key)$('#stop').onclick=()=>{key=null;render(p,r)}
}
function update(p){
 return run(async()=>{
   let r
   try{r=await request('plan',p)}
   catch(e){
     if(!p.choice||p.mode!=='live')throw e
     p={...p,choice:''}
     r=await request('plan',p)
     $('#error').textContent='The previous service is no longer available. Review the new selection.'
   }
   current=p
   mode=p.mode
   document.querySelectorAll('[data-mode]').forEach(btn=>{
     btn.classList.toggle('active',btn.dataset.mode===mode)
     btn.setAttribute('aria-pressed',btn.dataset.mode===mode)
   })
   if(key){
     try{await request('share',{...p,...key})}
     catch(e){$('#error').textContent='Family view may be outdated. '+e.message}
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
 $('#link').value=$('#open').href=location.origin+'/?trip='+key.id
 $('#copy').textContent='Copy link'
 render(current,await request('plan',current))
 $('#dialog').showModal()
})
$('#copy').onclick=async()=>{
 $('#link').select()
 try{await navigator.clipboard.writeText($('#link').value);$('#copy').textContent='Copied'}
 catch{$('#copy').textContent='Press Ctrl+C'}
}
const id=new URLSearchParams(location.search).get('trip')
async function family(){
 try{
   const r=await request('trip/'+encodeURIComponent(id))
   $('#error').textContent=''
   $('#family').innerHTML=`<small>Family view · ${names[r.mode]}</small>
    <h1>${r.start} → ${r.end}</h1><p>Via ${r.hub} · Original connection: ${r.status}</p>
    <div class="note"><b>${r.service}</b><h2>ETA ${r.arrival} IST</h2></div>
    <p>Updated ${new Date(r.updated*1000).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})} IST · Checks every 5 seconds</p>`
 }catch(e){$('#error').textContent=e.message;$('#family').textContent='No current trip information.'}
 setTimeout(family,5000)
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
