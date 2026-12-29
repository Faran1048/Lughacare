const {chromium}=require('playwright-core'),path=require('path'),assert=require('assert')
const browsers=[]
async function phone(lang,num){
 const browser=await chromium.launch({channel:'chrome',args:['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+path.resolve(lang+'.wav')]})
 browsers.push(browser)
 const p=await browser.newPage({viewport:{width:375,height:812},isMobile:true,hasTouch:true})
 if(process.env.RELAY)await p.addInitScript(()=>{window.RTCPeerConnection=undefined});p.on('pageerror',e=>console.log('JS',e.message))
 p.on('response',r=>{if(r.url().includes('/turn'))r.json().then(v=>console.log(lang,v.original,v.out,v.error,v.audio?.length)).catch(()=>{})})
 p.setDefaultTimeout(12000)
 await p.goto(process.argv[2]);await p.locator('#number').fill(num);await p.selectOption('#language',lang)
 if(lang==='ur')await p.screenshot({path:'setup.png'})
 await p.click('#profile button');await p.waitForSelector('#dial:visible')
 return p
}
async function run(){
 let a=await phone('ur','03000000001'),b=await phone('en','03000000002')
 await a.waitForSelector('#contact:enabled');await a.click('#invite');await a.waitForFunction(()=>document.querySelector('#qr').naturalWidth>0);await a.click('#close')
 await a.screenshot({path:'dial.png'});await a.click('#dialBtn');await b.click('#reject');await a.waitForSelector('#dial:visible')
 console.log('decline passed')
 await a.click('#dialBtn');await b.click('#accept')
 await b.waitForSelector('#live:visible');await b.click('#mute')
 await a.getByText(process.env.RELAY?/HTTPS relay/:/WebRTC · Direct/).waitFor();console.log('transport OK')
 await b.waitForSelector('article:not(.own) button',{timeout:65000});await a.click('#mute')
 await b.screenshot({path:'call.png'});console.log('Urdu delivered',await b.locator('#captions').innerText())
 await b.click('#mute');await a.waitForSelector('article:not(.own) button',{timeout:65000})
 console.log('English delivered',await a.locator('#captions').innerText())
 await a.click('#end');await b.waitForSelector('#dial:visible')
 console.log('end passed',await b.locator('#history').innerText())
}
run().catch(async e=>{console.log(e.message);process.exitCode=1;for(let b of browsers)console.log((await b.contexts()[0].pages()[0].locator('body').innerText()).slice(-280))}).finally(async()=>{for(let b of browsers)await b.close()})

