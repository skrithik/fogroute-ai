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
function render(p,r){
 const bad=r.status!=='On track',color=bad?'#ffac69':'#54dfbe'
 const metric=(title,val)=>'<div><small>'+title+'</small><b>'+val+'</b></div>'
 const line=(title,val)=>'<div class="line row"><p>'+title+'</p><b>'+val+'</b></div>'
 const unknown=r.visibility===null
 const contours=Array.from({length:28},(_,i)=>'<path transform="translate(0 '+(i*11-140)+')" d="M-20 110Q90 190 160 120T350 120T550 80T730 100"/>').join('')
 results.innerHTML=`<div class="grid">
 <section class="map"><div class="row"><h2>${p.start} → ${p.end}</h2><small>${names[p.mode]}</small></div>
 <svg viewBox="0 0 640 205" role="img" aria-label="Schematic route via ${p.hub}">
 <defs><radialGradient id="glow"><stop stop-color="${color}" stop-opacity=".35"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></radialGradient></defs>
 <g stroke="#96c6ec" stroke-opacity=".09" fill="none">${contours}</g>
 <circle cx="314" cy="115" r="115" fill="url(#glow)"/>
 <g fill="none" stroke="${color}" stroke-opacity=".32"><circle cx="314" cy="115" r="42"/><circle cx="314" cy="115" r="71" stroke-dasharray="4 5"/></g>
 <g stroke-width="5" fill="none" stroke-linecap="round"><path stroke="${color}" d="M60 66C162 66 176 155 314 115"/><path stroke="#94bfff" stroke-dasharray="9 10" d="M314 115C430 80 487 154 576 143"/></g>
 <g stroke="white" stroke-width="4" fill="#155ee8"><circle cx="60" cy="66" r="9"/><circle cx="314" cy="115" r="11" fill="${color}"/><circle cx="576" cy="143" r="9"/></g>
 <g fill="white" font-size="23" font-weight="600" text-anchor="middle"><text x="60" y="41">${p.start}</text><text x="314" y="161">${p.hub}</text><text x="576" y="116">${p.end}</text></g>
 <g fill="#d1e6fe" text-anchor="middle" font-size="18"><text x="60" y="107">${p.depart.slice(-5)}</text><text x="314" y="186">${unknown?'—':r.expected.slice(-5)}</text><text x="576" y="184">${unknown?'—':r.pick.arrival.slice(-5)}</text></g>
 <g stroke="${color}" stroke-width="4" stroke-linecap="round"><path d="M293 53h38M300 63h39M291 73h32"/></g></svg>
 <div class="weather">${metric('Visibility',unknown?'—':r.visibility+' m')}${metric('Temperature',unknown?'—':r.temp+'°C')}${metric('Modelled delay',unknown?'—':'+'+r.delay+' min')}</div>
 <small>${p.hub} · ${r.stamp} · Schematic route</small></section>
 <section><div class="row"><h2>Original connection</h2><span class="badge ${bad?'warn':''}">${r.status}</span></div>
 <div class="margin ${bad?'negative':''}">${unknown?'Unavailable':(r.margin>0?'+':'')+r.margin+' min'}</div>
 <p>${unknown?'Current weather could not be loaded.':r.margin<0?'Shortfall after changing platforms':'Spare time after changing platforms'}</p><br>
 ${line('Scheduled arrival',r.scheduled)}${line('Expected arrival',unknown?'Unknown':r.expected)}${line('Transfer needed',Number(p.transfer)+' min')}${line('Next departure',r.connection)}
 </section></div>
 <section id="options"><div class="row"><h2>Journey options</h2><button id="explain">✧ Explain choice</button></div>
 <p>${r.advice}</p><div id="why" class="note" hidden></div><br>
 ${unknown?'':r.options.map((o,i)=>`<div class="option"><div><b>${o.name}</b><small class="blue">${i===0?'Recommended':'Alternative'}</small></div>${metric('Leaves '+p.hub,o.leave)}${metric('Arrives '+p.end,o.arrival)}${metric('Buffer',o.buffer+' min')}${metric('Extra','₹'+o.cost)}<button data-index="${i}" class="${o.name===r.pick.name?'primary':''}">${o.name===r.pick.name?'✓ Selected':'Choose'}</button></div>`).join('')}
 <small>Ranked by arrival, extra cost and transfer buffer. ${!unknown&&r.visibility<200?'Bus excluded below 200 m visibility.':''} ${key?'Family sharing on · ':''}</small>${key?'<button id="stop">Stop updates</button>':''}</section>`
 document.querySelectorAll('[data-index]').forEach(btn=>btn.onclick=()=>update({...p,choice:r.options[btn.dataset.index].name}))
 $('#explain').onclick=()=>run(async()=>{
 const x=await request('explain',p)
 $('#why').hidden=false
 $('#why').textContent=x.source+' · '+x.text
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
