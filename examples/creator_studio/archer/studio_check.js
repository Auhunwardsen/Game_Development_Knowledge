// node studio_check.js project.json : runs the Studio full check
const fs=require('fs'),{chromium}=require('playwright');(async()=>{
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});const p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message.slice(0,200)));
await p.goto('file://'+require('path').resolve(__dirname,'../../../Creator_Studio.html'));await p.waitForTimeout(1200);
await p.evaluate(j=>{const dt=new DataTransfer();dt.items.add(new File([j],'v.gdk_creator.json',{type:'application/json'}));window.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}))},fs.readFileSync(process.argv[2],'utf8'));await p.waitForTimeout(3000);
const r=await p.evaluate(async()=>{const r=await creatorScene.checks();return r});fs.writeFileSync('studio.json',JSON.stringify(r));
console.log(Object.keys(r),r.issues.length);for(const i of r.issues)console.log(JSON.stringify(i).slice(0,330));await b.close()})()
