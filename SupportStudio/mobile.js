'use strict'
const $=id=>document.getElementById(id),langName={ur:'Urdu',en:'English',de:'German'}
const room=location.hash.slice(1)||localStorage.lcRoom||'',device=sessionStorage.lcDevice ||=crypto.randomUUID()
const headers={'X-Room':room,'X-Device':device,'Content-Type':'application/json'}
let me='',peer=null,id='',started=0,who='',ctx,ringTimer,pc,channel,stream,rec,watch,playing=false,busy=false,muted=false,source,notifier,installPrompt,seen=new Set(),epoch=0,lastPoll=0
const status=t=>$('state').textContent=t,notice=t=>$('notice').textContent=t
function page(name){for(const n of ['setup','dial','conversation'])$(n).hidden=n!==name;notice('');window.scrollTo(0,0)}
function modal(title,text,share=false){$('modalTitle').textContent=title;$('help').textContent=text;$('sharing').hidden=!share;if(!$('modal').open)$('modal').showModal()}
$('close').onclick=()=>$('modal').close()
if('Notification' in window&&Notification.permission==='default')$('alerts').hidden=false
$('alerts').onclick=async()=>{
 try{let allowed=await Notification.requestPermission();$('alerts').hidden=true;notice(allowed==='granted'?'Alerts on. Keep the room open.':'Keep this screen open for incoming calls.')}
 catch{notice('This browser supports in-app ringing only.')}
}
if(!room)notice('Scan the private QR code shown on the host laptop.')
else localStorage.lcRoom=room
if('serviceWorker' in navigator)navigator.serviceWorker.register('/mobile-sw.js').catch(()=>{})
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installPrompt=e})
$('install').onclick=async()=>{if(installPrompt){await installPrompt.prompt();installPrompt=null}else modal('Install LughaCare','In Chrome, open the menu and choose Install app or Add to Home screen. In Safari, use Share → Add to Home Screen. Reopen the private link if prompted. A new host link needs a new shortcut.')}
for(let i of document.querySelectorAll('.art i'))[14,26,42,22,50,33,16,30,12].forEach((h,k)=>{let b=document.createElement('em');b.style.height=h+'px';b.style.animationDelay=-k*.17+'s';i.append(b)})
let pendingTurn=null
async function api(op,data={},call=id){
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),op==='turn'?15000:12000)
 try{
 const r=await fetch('/api/'+op,{method:'POST',headers,signal:ctl.signal,body:JSON.stringify({...data,id:call})})
 if(!r.ok)throw Error(r.status===403?'Open the current private invitation.':'Unable to connect. Check the host.')
 let v=await r.json()
 if(v.expired){finish('Disconnected');me='';page('setup')}
 if(v.error)throw Error(v.error)
 return v
 }catch(e){
 if(e.name==='AbortError'||e.name==='TypeError')throw Error((op==='turn'?'Upload':op==='poll'?'Host connection':'Request')+' failed. Check the live QR or try typing.')
 throw e
 }finally{clearTimeout(timer)}
}
function unlock(){ctx ||= new AudioContext();ctx.resume().catch(()=>{})}
function tone(){
 if(!id||started)return
 try{const o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=540;g.gain.value=.06;o.connect(g).connect(ctx.destination);o.start();o.stop(ctx.currentTime+.4)}catch{}
}
const clean=n=>n.replace(/[ ()-]/g,'').replace(/^03/,'+923')
for(let c of '123456789+0#'){let b=document.createElement('button');b.textContent=c;b.onclick=()=>{if(c==='#')$('dialBtn').click();else if($('digits').value.length<17)$('digits').value+=c};$('pad').append(b)}
$('erase').onclick=()=>$('digits').value=$('digits').value.slice(0,-1)
$('contact').onclick=()=>$('digits').value=peer.number
let link=location.origin+'/#'+room
$('invite').onclick=async()=>{modal('Invite your partner','Scan on the second phone. Only share with your partner.',true)
 let res=await fetch('/invite',{method:'POST',headers});$('qr').src=URL.createObjectURL(await res.blob())}
$('share').onclick=async()=>{try{if(navigator.share)await navigator.share({title:'Join LughaCare',url:link});else{await navigator.clipboard.writeText(link);$('help').textContent='Private link copied.'}}catch{}}
for(let x of ['language','gender'])if(localStorage['mobile'+x])$(x).value=localStorage['mobile'+x]
$('profile').onsubmit=async e=>{
 e.preventDefault();unlock()
 if(!room)return notice('Scan the QR on the host laptop first.')
 try{
 const v=await api('register',{number:$('number').value,lang:$('language').value,gender:$('gender').value})
 me=v.number;lastPoll=Date.now();peer=null
 for(let x of ['language','gender'])localStorage['mobile'+x]=$(x).value
 $('mine').textContent=me+' · '+langName[$('language').value]
 $('digits').value='';page('dial');historyList()
 }catch(e){notice(e.message)}
}
$('edit').onclick=async()=>{try{await api('leave');me='';page('setup')}catch(e){notice(e.message)}}
const duration=s=>[Math.floor(s/60),s%60].map(v=>String(v).padStart(2,'0')).join(':')
function historyList(){
 $('history').replaceChildren()
 for(let item of JSON.parse(localStorage.lcHistory||'[]')){
 let b=document.createElement('button');b.textContent=item;b.onclick=()=>{$('digits').value=item.split(' ')[0]};$('history').append(b)}
 if(!$('history').childElementCount)$('history').textContent='No calls on this device yet.'
}
$('clear').onclick=()=>{localStorage.removeItem('lcHistory');historyList()}
function ring(incoming,number,call){
 id=call;who=number;page('conversation');$('live').hidden=true;$('ringing').hidden=!incoming;$('cancel').hidden=incoming
 $('partner').textContent=who;$('timer').textContent=incoming?'Incoming call':'Calling…'
 $('route').textContent='LughaCare · Internet call';$('transport').textContent='Accept to share microphone audio with the host for translation.'
 if(incoming){
 document.title='Incoming call · '+number;tone();ringTimer=setInterval(tone,2200);navigator.vibrate?.([200,100,200])
 try{if(Notification.permission==='granted'){
 const label='Incoming LughaCare call'
 if(navigator.serviceWorker?.controller)navigator.serviceWorker.ready.then(r=>r.showNotification(label,{tag:'ring',icon:'/192.png'})).catch(()=>{})
 else notifier=new Notification(label)
 }}catch{}
 }
}
$('dialBtn').onclick=async()=>{
 if(id)return
 unlock();$('dialBtn').disabled=true
 try{let number=clean($('digits').value),v=await api('dial',{number});ring(false,number,v.id)}
 catch(e){notice(e.message)}finally{$('dialBtn').disabled=false}
}
function quiet(){clearInterval(ringTimer);notifier?.close();document.title='LughaCare · Internet calls'
 if(navigator.serviceWorker?.controller)navigator.serviceWorker.ready.then(r=>r.getNotifications({tag:'ring'})).then(list=>list.forEach(n=>n.close())).catch(()=>{})
}
function finish(reason){
 if(!id)return
 pendingTurn?.reject(Error('Call ended'));pendingTurn=null
 quiet();stopCapture();epoch++;source?.stop();source=null;channel?.close();pc?.close();pc=channel=null
 let rows=JSON.parse(localStorage.lcHistory||'[]')
 rows.unshift([who,reason,started?duration(Math.floor((Date.now()-started)/1000)):'',new Date().toLocaleString()].filter(Boolean).join(' · '))
 localStorage.lcHistory=JSON.stringify(rows.slice(0,12));historyList()
 id='';started=0;busy=playing=muted=false;seen.clear();$('captions').replaceChildren();page('dial');notice(reason)
}
for(let name of ['cancel','reject','end'])$(name).onclick=()=>{api('end').catch(()=>{});finish(name==='reject'?'Declined':name==='cancel'?'Cancelled':'Ended')}
$('accept').onclick=async()=>{unlock();quiet();try{await api('accept');begin(false)}catch(e){finish(e.message)}}
function begin(caller){
 if(!id||started)return
 started=Date.now();$('ringing').hidden=$('cancel').hidden=true;$('live').hidden=false;$('timer').textContent='00:00'
 $('route').textContent=langName[$('language').value]+' ↔ '+langName[peer.lang]
 $('transport').textContent='Secure HTTPS relay';$('mute').textContent='Mute';notice('')
 capture();connect(caller).catch(()=>{})
}
setInterval(()=>{if(started)$('timer').textContent=duration(Math.floor((Date.now()-started)/1000))},1000)
let pending=[],acks=new Map()
function attach(ch){
 channel=ch;let parts=[]
 ch.onopen=()=>{if(channel===ch)$('transport').textContent='WebRTC · Direct translated audio'}
 ch.onclose=()=>{if(channel===ch)$('transport').textContent='Secure HTTPS relay'}
 ch.onmessage=e=>{
 if(ch!==channel)return
 let s=e.data
 if(s[0]==='!'){acks.get(s.slice(1))?.();return}
 if(s!=='~'){if(parts.length<220)parts.push(s);else ch.close();return}
 try{let v=JSON.parse(parts.join(''));ch.send('!'+v.mid);receive(v)}catch{}finally{parts=[]}
 }
}
async function connect(caller){
 const call=id,p=pc=new RTCPeerConnection({iceServers:[{urls:'stun:stun.l.google.com:19302'}]});pending=[]
 p.onicecandidate=e=>{if(e.candidate&&p===pc)api('signal',{data:{candidate:e.candidate}},call).catch(()=>{})}
 p.ondatachannel=e=>{if(p===pc)attach(e.channel)}
 if(caller){attach(p.createDataChannel('translated-voice'));await p.setLocalDescription(await p.createOffer());await api('signal',{data:{desc:p.localDescription}},call)}
}
async function signal(v){
 const p=pc,call=id;if(!p)return
 if(v.candidate){if(!p.remoteDescription)pending.push(v.candidate);else await p.addIceCandidate(v.candidate);return}
 await p.setRemoteDescription(v.desc)
 for(let c of pending.splice(0))await p.addIceCandidate(c)
 if(v.desc.type==='offer'){await p.setLocalDescription(await p.createAnswer());await api('signal',{data:{desc:p.localDescription}},call)}
}
async function deliver(v,call){
 const ch=channel
 if(ch?.readyState==='open'){
 try{
 let data=JSON.stringify(v)
 let ack=new Promise(resolve=>{acks.set(v.mid,()=>resolve(true));setTimeout(()=>resolve(false),3500)})
 for(let n=0;n<data.length;n+=12000)ch.send(data.slice(n,n+12000))
 ch.send('~');if(await ack)return
 }catch{}finally{acks.delete(v.mid)}
 }
 if(id===call)await api('relay',{data:v},call)
}
async function poll(){
 if(me)try{
 let v=await api('poll',{ticket:pendingTurn?.ticket});if(!me)return
 if(pendingTurn&&v.ticket===pendingTurn.ticket){
   pendingTurn.stage=v.stage
   if(v.result)pendingTurn.resolve(v.result)
 }
 if(Date.now()-lastPoll>5000)notice('')
 lastPoll=Date.now();peer=v.peer
 $('presence').textContent=peer?'Partner online':'Waiting for partner'
 $('contact').disabled=!peer;$('contact').textContent=peer?peer.number+' · '+langName[peer.lang]+' ↗':'Scan the same QR on phone 2'
 if(peer&&!$('digits').value)$('digits').value=peer.number
 for(let e of v.events){
 if(e.type==='ring')ring(true,e.number,e.id)
 else if(e.id===id){
 if(e.type==='ended')finish(e.reason)
 if(e.type==='accepted')begin(true)
 if(e.type==='signal')await signal(e.data).catch(()=>{})
 if(e.type==='relay')receive(e.data)
 }}
 }catch(e){notice(e.message);if(me&&Date.now()-lastPoll>30000){finish('Connection lost');me='';page('setup');notice('Reconnect using the current Live QR.')}}
 setTimeout(poll,busy?750:started?1600:1200)
}
async function loop(){while(true){if(me){poll();return}await new Promise(r=>setTimeout(r,450))}}
loop()
function stopCapture(){
 clearInterval(watch);if(rec){rec.onstop=null;if(rec.state!=='inactive')rec.stop();rec=null}
 stream?.getTracks().forEach(t=>t.stop());stream=null
 document.querySelector('#conversation .art').classList.remove('listening')
}
async function capture(){
 if(!started||muted||playing||busy||stream)return
 let generation=++epoch
 try{
 status('Allow microphone access…')
 await ctx.resume()
 let s=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}})
 if(generation!==epoch||!started||muted||playing||busy){s.getTracks().forEach(t=>t.stop());return}
 stream=s
 let a=ctx.createAnalyser();ctx.createMediaStreamSource(s).connect(a)
 let samples=new Float32Array(a.fftSize)
 function record(){
 let m=rec=new MediaRecorder(s,{audioBitsPerSecond:24000}),chunks=[],start=Date.now(),last=0,count=0
 m.ondataavailable=e=>chunks.push(e.data)
 m.onstop=async()=>{
 if(rec!==m)return
 if(count<3)return record()
 stopCapture()
 let reader=new FileReader()
 reader.onload=()=>{if(generation===epoch&&started&&!muted)send({audio:reader.result.split(',')[1]})}
 reader.readAsDataURL(new Blob(chunks))
 }
 m.start();status('Listening · Speak, then pause')
 document.querySelector('#conversation .art').classList.add('listening')
 watch=setInterval(()=>{
 a.getFloatTimeDomainData(samples);let now=Date.now()
 if(Math.sqrt(samples.reduce((n,v)=>n+v*v,0)/samples.length)>.018){last=now;count++;status('Hearing you…')}
 if((last&&now-last>900)||now-start>12000){clearInterval(watch);if(m.state!=='inactive')m.stop()}
 },70)}
 record()
 }catch{stopCapture();muted=true;$('mute').textContent='Retry mic';status('Check mic permission or type below.')}
}
$('mute').onclick=()=>{unlock();muted=!muted;$('mute').textContent=muted?'Unmute':'Mute';if(muted){epoch++;stopCapture();status('Muted')}else capture()}
function caption(v,own){
 let box=document.createElement('article')
 if(own)box.className='own'
 for(let [tag,t] of [['small',own?'YOU':'PARTNER'],['p',v.out],['div',v.original]]){
 let el=document.createElement(tag);el.dir='auto';el.textContent=t;box.append(el)}
 if(v.audio){let b=document.createElement('button');b.textContent='▷ Replay';b.onclick=()=>{unlock();play(v.audio)};box.append(b)}
 else box.append(' · Captions only')
 $('captions').append(box);$('captions').scrollTop=$('captions').scrollHeight
}
function receive(v){
 if(!started||seen.has(v.mid))return
 seen.add(v.mid);caption(v,false);if(v.audio)play(v.audio)
}
async function play(data){
 let call=id;if(playing)return
 playing=true;epoch++;stopCapture();status('Playing translation…')
 try{
 if(ctx.state!=='running')throw Error()
 let buf=await ctx.decodeAudioData(Uint8Array.from(atob(data),c=>c.charCodeAt(0)).buffer)
 if(call!==id)return
 source=ctx.createBufferSource();source.buffer=buf;source.connect(ctx.destination)
 await new Promise(done=>{source.onended=done;source.start()})
 }catch{notice('Tap Replay to hear the translation.')}
 finally{if(call===id){source=null;playing=false;if(muted)status('Muted');else setTimeout(capture,400)}}
}
async function send(payload){
 if(!started||busy)return
 let call=id;busy=true;stopCapture();status('Uploading…');notice('')
 let start=Date.now(),deadline,clock,task
 try{
 let v=await api('turn',payload,call);if(id!==call)return
 if(v.ticket){
 v=await new Promise((resolve,reject)=>{
  task=pendingTurn={ticket:v.ticket,resolve,reject,stage:'Waiting for host'}
  const tick=()=>{if(id===call&&!playing)status(task.stage+' · '+Math.floor((Date.now()-start)/1000)+'s')}
  tick();clock=setInterval(tick,1000)
  deadline=setTimeout(()=>reject(Error(task.stage+' timed out. Try a shorter sentence or type.')),35000)
 })
 clearInterval(clock);clearTimeout(deadline);pendingTurn=null
 }
 if(id!==call)return
 if(v.error)throw Error(v.error)
 status('Delivering…');caption(v,true);await deliver(v,call)}
 catch(e){if(id===call)notice(e.message)}
 finally{clearTimeout(deadline);clearInterval(clock);if(pendingTurn===task)pendingTurn=null;if(id===call){busy=false;if(muted)status('Muted');else capture()}}
}
$('send').onsubmit=e=>{e.preventDefault();if(!busy&&$('message').value.trim()){send({text:$('message').value.trim()});$('message').value=''}}
window.addEventListener('pagehide',()=>{if(me)fetch('/api/leave',{method:'POST',headers,body:'{}',keepalive:true}).catch(()=>{});finish('Left');me=''})
