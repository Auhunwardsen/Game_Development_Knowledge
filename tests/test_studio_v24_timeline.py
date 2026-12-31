"""Tests for the evidence-only animation timeline (pure math and DOM-contract mock).
A real browser canvas/layout and device input are not exercised by these tests.
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "tools" / "studio_ui"


class TestAnimationTimeline(unittest.TestCase):
    def node(self, script, *modules):
        subprocess.run(["node", "-e", script, *[str(UI / m) for m in modules]], check=True)

    def test_range_and_inverse_scrub(self):
        self.node("""
        const A=require('node:assert/strict'),T=require(process.argv[1]);
        A.deepEqual(T.range(0),{n:0,zoom:1,start:0,end:0,shown:0});
        A.deepEqual(T.range(1,99,100),{n:1,zoom:1,start:0,end:0,shown:1});
        for(const n of [2,3,26,240,4096])for(const z of [1,2,5.25,16,99])for(const start of [-100,0,19,10000]){
          const v=T.range(n,z,start);
          A(v.start>=0&&v.end<n&&v.shown>=2);
          for(const w of [80,375,1024,4000]){
            A.equal(T.atX(v,-100,w),v.start);
            A.equal(T.atX(v,w+100,w),v.end);
            for(const f of [v.start,Math.floor((v.start+v.end)/2),v.end])
                A.equal(T.atX(v,T.xAt(v,f,w),w),f);
          }
          A(T.ticks(v).every(f=>f>=v.start&&f<=v.end));
        }
        A.equal(T.atX(T.range(0),300,500),0);
        ""","animation_timeline_core.js")

    def test_zoom_pan_and_follow(self):
        self.node("""
        const A=require('node:assert/strict'),T=require(process.argv[1]);
        let v=T.range(1000);
        v=T.zoomAt(v,8,750);A(v.start<=750&&750<=v.end);
        const before=v;
        v=T.keepVisible(v,750);A.deepEqual(v,before);
        v=T.keepVisible(v,999);A.equal(v.end,999);
        v=T.keepVisible(v,0);A.equal(v.start,0);
        v=T.range(1000,8,600);let q=T.zoomAt(v,16,0);
        A(q.start>=600&&q.end<=v.end); // zoom around inspected region, not off-screen playhead
        ""","animation_timeline_core.js")

    def test_cues_and_telemetry_broken_twins(self):
        self.node("""
        const A=require('node:assert/strict'),T=require(process.argv[1]);
        const clip={frames:Array(6).fill({}),events:{active_start:1,active_end:5},sfx_frame:2,linked_audio:'sound'};
        A.deepEqual(T.markers(clip).map(m=>m.frame),[1,5,2]);
        A.equal(T.markers({...clip,events:{release:100,contact:-1},sfx_frame:'2'}).length,0);
        A.equal(T.markers({...clip,events:{release:0,active_start:2}})[0].frame,0);
        const e=T.envelope([0,2,null,9,NaN,-1],T.range(6),20);
        A.equal(e.scale,9);A.equal(e.buckets[2],null);A.equal(e.buckets[4],null);A.equal(e.buckets[5],null);
        A.equal(e.buckets[0].first.speed,0);
        const dense=T.envelope([0,3,null,10,2,1],T.range(6),2);
        A.equal(dense.scale,10);A(dense.buckets[0].gap);A.equal(dense.buckets[1].high,10);
        A.deepEqual(T.envelope(undefined,T.range(6)),{scale:0,buckets:[]});
        ""","animation_timeline_core.js")

    def test_ui_event_contract_no_patch_writes(self):
        self.node("""
        const A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
        const ids=['animTimeline','animTimelineStatus','animTimelineTracks','animTimelineZoom','animTimelineScroll','animTimelineFit','animTimelineStart','animTimelineEnd','room-anim'];
        const noop=()=>{};
        function el(){
          return {attrs:{},events:{},children:[],style:{setProperty:noop},value:'0',tabIndex:0,width:500,height:176,
          classList:{contains:()=>true},setAttribute(k,v){this.attrs[k]=v},appendChild(x){this.children.push(x)},replaceChildren(){this.children=[]},focus:noop,setPointerCapture:noop,
          addEventListener(k,fn){(this.events[k]??=[]).push(fn)},fire(k,e={}){for(const fn of this.events[k]||[])fn({...e,preventDefault:noop})},
          getBoundingClientRect(){return {width:500,height:176,left:10}},getContext(){return {setTransform:noop,fillRect:noop,beginPath:noop,moveTo:noop,lineTo:noop,stroke:noop,fillText:noop,closePath:noop,fill:noop}}
          };
        }
        let clip={frames:Array.from({length:26},()=>({})),events:{release:3,contact:20},sfx_frame:6,report:{fps:24,telemetry:{tip_speeds_mps:Array.from({length:26},(_,i)=>i/10)}}};
        const els=Object.fromEntries(ids.map(id=>[id,el()])),doc=el(),q=[],calls=[];
        doc.getElementById=id=>els[id];doc.createElement=()=>el();
        const env={document:doc,window:{devicePixelRatio:2,addEventListener:noop},requestAnimationFrame:fn=>q.push(fn),STUDIO:{clips:[clip]},curClipIdx:0,animFrame:0,
          setAnimFrame:f=>{calls.push(f);doc.fire('gdk-anim-frame',{detail:{clip,frame:f}});}};
        vm.createContext(env);
        vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),env);
        vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),env);
        const flush=()=>{while(q.length)q.shift()();};flush();
        A.equal(els.animTimelineTracks.children.length,6);
        A.equal(els.animTimeline.attrs['aria-valuemax'],'25');
        els.animTimelineEnd.fire('click');flush();A.equal(calls.at(-1),25);
        els.animTimeline.fire('keydown',{key:'ArrowLeft'});flush();A.equal(calls.at(-1),24);
        els.animTimelineZoom.value='4';els.animTimelineZoom.fire('input');flush();
        A(Number(els.animTimelineScroll.max)>0);
        els.animTimelineFit.fire('click');flush();A.equal(els.animTimelineScroll.max,'0');
        els.animTimeline.fire('pointerdown',{button:0,pointerId:1,clientX:20});flush();A.equal(calls.at(-1),0);
        els.animTimeline.fire('pointermove',{pointerId:1,clientX:500});flush();A.equal(calls.at(-1),25);
        els.animTimeline.fire('pointercancel',{pointerId:1});
        els.animTimeline.fire('pointermove',{pointerId:1,clientX:20});flush();A.equal(calls.at(-1),25);
        els['room-anim'].classList.contains=()=>false;
        doc.fire('gdk-anim-frame',{detail:{clip,frame:12}});A.equal(q.length,0);
        A.equal(env.PATCH,undefined);
        ""","animation_timeline_core.js","animation_timeline_ui.js")


if __name__ == "__main__":
    unittest.main()
