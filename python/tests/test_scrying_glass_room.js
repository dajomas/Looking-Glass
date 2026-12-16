const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const source=fs.readFileSync("static/js/scrying_glass_room.js","utf8");
const flush=()=>new Promise(r=>setImmediate(r));
const room={area_key:"a".repeat(64),revision:1,name:"Guard Room"};
class Element {
 constructor(){this.children=[];this.hidden=false;this.textContent="";}
 append(...items){this.children.push(...items);}
 replaceChildren(...items){this.children=items;}
 set innerHTML(value){throw Error("Unsafe HTML rendering");}
}
function make(handler) {
 const status=new Element(),results=new Element(),create=new Element(),calls=[],events=[];let now=100000;
 create.hidden=true;
 const listeners={},timers=[];
 const ctx={window:{dispatchEvent:e=>{events.push(e);(listeners[e.type]||[]).forEach(f=>f(e));},
   addEventListener:(type,f)=>(listeners[type]=listeners[type]||[]).push(f)},
  CustomEvent:class{constructor(type,init){this.type=type;this.detail=init?.detail;}},
  setTimeout:(f,ms)=>{timers.push({f,ms});return timers.length;},clearTimeout:()=>{},
  Date:{now:()=>now},document:{hidden:false,getElementById:id=>{
  if(id==="scrying-room-status")return status;if(id==="scrying-room-results")return results;
  if(id==="scrying-room-create")return create;throw Error(id);
 },createElement:()=>new Element()},LGApi:{post:(url,body)=>{calls.push({url,body});return Promise.resolve().then(()=>handler(url,body));}}};
 vm.runInNewContext(source,ctx);return {ui:new ctx.window.LGScryingGlassRoom(1),ctx,timers,status,results,create,calls,events,advance:ms=>now+=ms};
}
(async()=>{
 let x=make(()=>{throw Error("must not call");});
 x.ui.set(null,null,false,false);x.ui.set({...room,name:" "},{x:1,y:2},false,false);
 x.ui.set(room,{x:1,y:2},true,false);x.ui.set(room,{x:1,y:2},false,true);await flush();assert.equal(x.calls.length,0);
 x=make(()=>({enabled:false,verified:false,retry_after_seconds:60}));x.ui.set(room,{x:1,y:2},false,false);await flush();
 assert.equal(x.calls.length,1);assert.equal(x.status.hidden,true);assert.equal(x.results.hidden,true);
 x.ui.set({...room,area_key:"b",name:"Other"},{x:3,y:4},false,false);await flush();assert.equal(x.calls.length,1);
 x=make(()=>({enabled:true,verified:false,message:"No campaign access",retry_after_seconds:30}));
 x.ui.set(room,{x:1,y:2},false,false);await flush();assert.equal(x.calls.length,1);assert.equal(x.status.textContent,"No campaign access");assert.equal(x.results.hidden,true);
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:{enabled:true,verified:true,message:"FOUND",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();assert.deepEqual(x.calls.map(c=>c.url.split("/").pop()),["access","check"]);assert.equal(x.status.textContent,"FOUND");
 x.ui.set(room,{x:20,y:30},false,false);await flush();assert.equal(x.calls.length,2);
 const other={...room,area_key:"b",name:"Other"};x.ui.set(other,{x:2,y:3},false,false);await flush();assert.equal(x.calls.length,3);
 x.ui.set(room,{x:1,y:2},false,false);await flush();assert.equal(x.calls.length,3);
 x.advance(61000);x.ui.set(room,{x:1,y:2},false,false);await flush();assert.equal(x.calls.length,5);
 x=make(()=>{throw Error("login failed");});x.ui.set(room,{x:1,y:2},false,false);await flush();
 x.ui.set(other,{x:2,y:3},false,false);await flush();assert.equal(x.calls.length,1);
 x.advance(31000);x.ui.set(other,{x:2,y:3},false,false);await flush();assert.equal(x.calls.length,2);
 let resolveAccess,resolveCheck;x=make(url=>url.endsWith("/access")?new Promise(r=>resolveAccess=r):new Promise(r=>resolveCheck=r));
 x.ui.set(room,{x:1,y:2},false,false);await flush();x.ui.set(other,{x:2,y:3},false,false);await flush();assert.equal(x.calls.length,1);
 resolveAccess({enabled:true,verified:true,retry_after_seconds:60});await flush();assert.equal(x.calls.length,2);assert.equal(x.calls[1].body.area_key,"b");
 x.ui.set(null,null,false,false);resolveCheck({message:"STALE",matched:true,setup_names:["stale"],retry_after_seconds:60});await flush();
 assert.notEqual(x.status.textContent,"STALE");assert.equal(x.results.hidden,true);
 // Prominent, plural results and cache restore use the full response, never HTML strings.
 const names=["guard-room","guard-room-1-4","guard-room-5-6","guard-room-<img onerror=alert(1)>"];
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {enabled:true,verified:true,matched:true,setup_name:"guard-room",setup_names:names,message:"4 matching",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();assert.equal(x.results.hidden,false);assert.equal(x.status.hidden,true);
 assert.equal(x.results.children[0].children[0].textContent,"✓ 4 battle setups found");
 const list=x.results.children[1];assert.equal(list.children.length,4);
 assert.equal(list.children[0].children[1].textContent,"Exact match");assert.equal(list.children[3].children[0].textContent,names[3]);
 x.ui.set(other,{x:2,y:3},true,false);assert.equal(x.results.hidden,true);
 x.ui.set(room,{x:9,y:9},false,false);await flush();assert.equal(x.calls.length,2);assert.equal(x.results.children[1].children.length,4);
 x.ui.render({matched:false,message:"No setup found"});assert.equal(x.results.hidden,true);assert.equal(x.results.children.length,0);
 x.ui.render({matched:true,setup_name:"guard-room",setup_names:["guard-room"],message:"one"});
 assert.equal(x.results.children[0].children[0].textContent,"✓ Battle setup found");
 // I9: the create button appears only when offered, creates once, then shows the match with a notice.
 let made=false;
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   url.endsWith("/create-setup")?(made=true,{ok:true,created:true,setup_name:"guard-room",message:"Created battle setup guard-room in Scrying Glass."}):
   made?{matched:true,setup_name:"guard-room",setup_names:["guard-room"],message:"one",retry_after_seconds:60}:
   {matched:false,can_create:true,setup_name:"guard-room",message:"No battle setup matches",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();
 assert.equal(x.create.hidden,false);assert.equal(x.status.textContent,"No battle setup matches");
 const pending=x.create.onclick();x.create.onclick();await pending;await flush();
 assert.deepEqual(x.calls.map(c=>c.url.split("/").pop()),["access","check","create-setup","check"]);
 assert.equal(JSON.stringify(x.calls[2].body),JSON.stringify({x:1,y:2,area_key:room.area_key,revision:1}));
 assert.equal(x.events[0].type,"lg-scrying-setups-changed");
 assert.equal(x.create.hidden,true);assert.equal(x.create.disabled,false);assert.equal(x.results.hidden,false);
 assert.equal(x.results.children[0].textContent,"Created battle setup guard-room in Scrying Glass.");
 x.ui.set(other,{x:2,y:3},false,false);assert.equal(x.create.hidden,true);
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   url.endsWith("/create-setup")?Promise.reject(Error("The token is read-only.")):
   {matched:false,can_create:true,setup_name:"guard-room",message:"none",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();await x.create.onclick();
 assert.equal(x.status.textContent,"Scrying Glass: The token is read-only.");assert.equal(x.create.disabled,false);
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:{matched:false,setup_name:"guard-room",message:"none",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();assert.equal(x.create.hidden,true);
 // Setups changed in Scrying Glass: the selected room is checked again and the new result shown.
 let setups=[];
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   setups.length?{matched:true,setup_name:"guard-room",setup_names:setups,message:"one",retry_after_seconds:60}:
   {matched:false,can_create:true,setup_name:"guard-room",message:"none",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();assert.equal(x.results.hidden,true);
 setups=["guard-room"];x.ctx.window.dispatchEvent(new x.ctx.CustomEvent("lg-scrying-setups-changed"));await flush();
 assert.equal(x.results.hidden,false);assert.equal(x.create.hidden,true);
 setups=[];x.ctx.window.dispatchEvent(new x.ctx.CustomEvent("lg-scrying-setups-changed"));await flush();
 assert.equal(x.results.hidden,true);assert.equal(x.create.hidden,false);
 assert.deepEqual(x.calls.map(c=>c.url.split("/").pop()),["access","check","check","check"]);
 // A change while a check is in flight discards that answer.
 let release;x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   x.calls.length===2?new Promise(r=>release=r):{matched:true,setup_name:"guard-room",setup_names:["guard-room"],message:"new",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();
 x.ctx.window.dispatchEvent(new x.ctx.CustomEvent("lg-scrying-setups-changed"));await flush();
 release({matched:false,message:"OLD",retry_after_seconds:60});await flush();
 assert.equal(x.results.hidden,false);assert.notEqual(x.status.textContent,"OLD");
 // The change poller: first version is the baseline, a new version announces a change, not connected stops.
 const answers=[{enabled:true,version:3,retry_after_seconds:15},{enabled:true,version:3,retry_after_seconds:15},
   {enabled:true,version:4,retry_after_seconds:15},{enabled:true,version:null,error:"down",retry_after_seconds:15},{enabled:false}];
 x=make(url=>answers.shift());
 const poller=new x.ctx.window.LGScryingGlassChanges(9).start();
 for(let i=0;i<5;i++){x.timers.at(-1).f();await flush();}
 assert.equal(x.calls.filter(c=>c.url==="/api/maps/9/scrying-glass/changes").length,5);
 assert.deepEqual(x.events.map(e=>e.type),["lg-scrying-setups-changed"]);
 assert.equal(poller.stopped,true);assert.equal(x.timers.length,5);assert.equal(x.timers[1].ms,15000);
 x=make(()=>Promise.reject(Error("offline")));
 new x.ctx.window.LGScryingGlassChanges(9).start();x.timers[0].f();await flush();
 assert.equal(x.timers[1].ms,60000);
 console.log("Automatic gate/backoff/cache, prefix-list rendering, exact markers and safe stale-result, create and change-feed regressions passed");
})().catch(e=>{console.error(e);process.exitCode=1;});
