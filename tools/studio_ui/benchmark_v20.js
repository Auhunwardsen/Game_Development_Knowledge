/* Repeatable CPU-only microbenchmarks. Not browser, device or GPU benchmarks. */
const W=require('./workbench_core.js'),C=require('./production_core.js');
const {performance}=require('node:perf_hooks'),os=require('node:os');
function measure(name,fn,n){for(let i=0;i<5;i++)fn();const times=[];for(let i=0;i<n;i++){const t=performance.now();fn();times.push(performance.now()-t);}times.sort((a,b)=>a-b);return {name,iterations:n,median_ms:times[Math.floor(n/2)],p95_ms:times[Math.ceil(n*.95)-1],max_ms:times.at(-1)};}
const registry=W.merge(W.empty('bench'),Array.from({length:500},(_,i)=>({id:'a'+i,name:'fixture '+i,type:'model',deps:i?['a'+(i-1)]:[]})));
const pcm=new Float32Array(48000).fill(.03),rows=Array.from({length:4},(_,i)=>({name:'cue'+i,pcm,start:i*.1,gain:-6}));
const results=[measure('500 asset registry validation',()=>W.validate(registry),100),measure('128 x 128 grid route',()=>W.route(128,128,[],0,16383),100),measure('4 one-second PCM layers + WAV encoding',()=>{const m=C.mixPCM(rows);C.wav(m.pcm,48000);},30)];
console.log(JSON.stringify({schema:'gdk-studio-microbench/1',node:process.version,platform:os.platform(),arch:os.arch(),cpu:os.cpus()[0]?.model,logical_cpus:os.cpus().length,results,limitations:['CPU-only test fixtures','No browser DOM/worker transfer, GPU, battery or target-device measurement']},null,2));
