process.env.TZ="UTC";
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
function make(handler,monsters=()=>({enabled:false,setups:[]}),history=()=>({enabled:false}),cleared=()=>({ok:true})) {
 const status=new Element(),results=new Element(),create=new Element(),calls=[],events=[],monsterCalls=[],historyCalls=[],clearedCalls=[],history_=new Element();let now=100000;
 create.hidden=true;
 const listeners={},timers=[];
 const ctx={window:{dispatchEvent:e=>{events.push(e);(listeners[e.type]||[]).forEach(f=>f(e));},
   addEventListener:(type,f)=>(listeners[type]=listeners[type]||[]).push(f)},
  CustomEvent:class{constructor(type,init){this.type=type;this.detail=init?.detail;}},
  setTimeout:(f,ms)=>{timers.push({f,ms});return timers.length;},clearTimeout:()=>{},
  Date:class extends Date{static now(){return now;}},Number,String,document:{hidden:false,getElementById:id=>{
  if(id==="scrying-room-history")return history_;
  if(id==="scrying-room-status")return status;if(id==="scrying-room-results")return results;
  if(id==="scrying-room-create")return create;throw Error(id);
 },createElement:()=>new Element()},LGApi:{post:(url,body)=>{if(url.endsWith("/monsters")){monsterCalls.push(body);return Promise.resolve().then(()=>monsters(body));}
  if(url.endsWith("/history")){historyCalls.push(body);return Promise.resolve().then(()=>history(body));}
  if(url.endsWith("/cleared")){clearedCalls.push(body);return Promise.resolve().then(()=>cleared(body));}
  calls.push({url,body});return Promise.resolve().then(()=>handler(url,body));}}};
 vm.runInNewContext(source,ctx);return {ui:new ctx.window.LGScryingGlassRoom(1),ctx,timers,monsterCalls,historyCalls,clearedCalls,history:history_,status,results,create,calls,events,advance:ms=>now+=ms};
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
 // I10: monster tables under each matching setup; live setups are read again; errors are shown per setup.
 const goblin={name:"Goblin 1",species:"goblin",ac:15,hp:4,max_hp:7,temp_hp:2,state:"alive",defeated:false,ally:false,in_battle:true};
 const dead={name:"Wolf <b>",species:null,ac:null,hp:0,max_hp:11,temp_hp:0,state:"defeated",defeated:true,ally:true,in_battle:false};
 let hp=4;
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {matched:true,setup_name:"guard-room",setup_names:["guard-room","guard-room-5"],message:"two",retry_after_seconds:60},
   ()=>({enabled:true,setups:[{name:"guard-room",live:true,truncated:false,monsters:[{...goblin,hp},dead]},
                               {name:"guard-room-5",error:"Scrying Glass: setup gone"}],more:2,refresh_seconds:15}));
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
 assert.equal(x.monsterCalls.length,1);assert.equal(JSON.stringify(x.monsterCalls[0]),JSON.stringify({x:1,y:2,area_key:room.area_key,revision:1}));
 const items=x.results.children[1].children;
 const details=items[0].children[2].children[0];
 assert.equal(details.children[0].textContent,"2 monsters · live (loaded in Scrying Glass)");assert.equal(details.open,false);
 const rows=details.children[1].children,line=r=>[...r.children[0].children.map(c=>c.textContent),r.children[1].textContent];
 assert.deepEqual(line(rows[0]),["Goblin 1","HP 4/7 (+2)","goblin · AC 15 · alive · in battle"]);
 assert.deepEqual(line(rows[1]),["Wolf <b>","HP 0/11","defeated · ally"]);
 assert.equal(rows[1].className,"scrying-defeated");assert.equal(rows[0].className,undefined);
 assert.equal(items[1].children[1].children[0].textContent,"Monsters unavailable: Scrying Glass: setup gone");
 assert.equal(x.results.children.at(-1).textContent,"Monsters of 2 more setups are not shown.");
 hp=1;const refresh=x.timers.at(-1);assert.equal(refresh.ms,15000);refresh.f();await flush();await flush();
 assert.equal(x.monsterCalls.length,2);
 assert.equal(x.results.children[1].children[0].children[2].children[0].children[1].children[0].children[0].children[1].textContent,"HP 1/7 (+2)");
 const oldTimer=x.timers.at(-1);
 x.ui.set(other,{x:2,y:3},false,false);await flush();await flush();const afterSwitch=x.monsterCalls.length;
 refresh.f();oldTimer.f();await flush();
 assert.equal(x.monsterCalls.length,afterSwitch); // another room: the old room's timers do nothing
 // A single setup opens its table; no monster API (server-wide account) shows nothing extra.
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {matched:true,setup_name:"guard-room",setup_names:["guard-room"],message:"one",retry_after_seconds:60},
   ()=>({enabled:true,setups:[{name:"guard-room",live:false,truncated:true,monsters:[]}],more:0,refresh_seconds:null}));
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
 const single=x.results.children[1].children[0].children[2].children[0];
 assert.equal(single.open,true);assert.equal(single.children[0].textContent,"0 monsters · list shortened");
 assert.equal(x.timers.filter(t=>t.ms===15000).length,0);
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {matched:true,setup_name:"guard-room",setup_names:["guard-room"],message:"one",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
 assert.equal(x.results.children[1].children[0].children[2].children.length,0);assert.equal(x.results.children.length,2);
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {matched:true,setup_name:"guard-room",setup_names:["guard-room"],message:"one",retry_after_seconds:60},()=>Promise.reject(Error("502")));
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
 assert.equal(x.results.children.at(-1).textContent,"Monsters unavailable: 502");
 // I12/I13: cleared marker, encounter history, the marker buttons; history also for rooms without a setup.
 const battles=[{battle_id:"9",outcome:"cleared",started_at:"2026-12-16T19:14:00Z",ended_at:"2026-12-16T19:31:00Z",rounds:4,estimated:false,
   foes:[{name:"Ghoul",defeated:true,xp:200},{name:"Rat",defeated:false,xp:null}]},
  {battle_id:"3",outcome:"interrupted",started_at:"2026-12-15T20:00:00Z",ended_at:null,rounds:1,estimated:true,foes:[]}];
 let hist={enabled:true,cleared:true,dismissed:false,running:false,latest_battle_id:"9",battles,total:30,complete:false,notes:["Old battles estimated."]};
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {matched:false,can_create:false,setup_name:"guard-room",message:"none",retry_after_seconds:60},undefined,()=>hist);
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
 assert.equal(x.historyCalls.length,1);assert.equal(x.history.hidden,false);
 const [markRow,histDetails]=x.history.children;
 assert.equal(markRow.children[0].textContent,"✓ Cleared");assert.equal(markRow.children[1].textContent,"Remove cleared marker");
 assert.equal(histDetails.children[0].textContent,"Encounter history (30)");
 const entries=histDetails.children[1].children;
 assert.equal(entries[0].children[0].textContent,"Cleared · 2026-12-16 19:14 – 19:31");
 assert.equal(entries[0].children[1].textContent,"4 rounds · Defeated: Ghoul (200 XP)");
 assert.equal(entries[1].children[0].textContent,"Interrupted · 2026-12-15 20:00");
 assert.equal(entries[1].children[1].textContent,"1 round · estimated");
 assert.deepEqual(histDetails.children.slice(2).map(c=>c.textContent),["Showing the newest 2.","Only the newest 200 battles of the campaign were searched.","Old battles estimated."]);
 hist={...hist,cleared:false,dismissed:true};
 await markRow.children[1].onclick();await flush();await flush();
 assert.equal(JSON.stringify(x.clearedCalls[0]),JSON.stringify({x:1,y:2,area_key:room.area_key,revision:1,battle_id:"9",show:false}));
 assert.equal(x.events.at(-1).type,"lg-scrying-setups-changed");
 assert.equal(x.history.children[0].children[0].textContent,"Cleared marker removed");
 assert.equal(x.history.children[0].children[1].textContent,"Show cleared marker");
 x.ui.set(other,{x:2,y:3},false,false);assert.equal(x.history.hidden,true);assert.equal(x.history.children.length,0);
 // Running battle, no battles yet, errors, not connected.
 for(const [answer,expected] of [[{enabled:true,running:true,battles:[{...battles[0],outcome:"running",ended_at:null}],total:1},"⚔ Battle in progress"],
   [{enabled:true,battles:[],total:0},"No battles fought with this room's setups yet."],
   [{enabled:true,error:"Scrying Glass: down"},"Battle history unavailable: Scrying Glass: down"]]) {
  x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:{matched:false,message:"none",retry_after_seconds:60},undefined,()=>answer);
  x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
  assert.equal(x.history.children[0].textContent,expected);
 }
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:{matched:false,message:"none",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();assert.equal(x.history.hidden,true);
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:{matched:false,message:"none",retry_after_seconds:60},
   undefined,()=>({enabled:true,cleared:true,latest_battle_id:"9",battles,total:2}),()=>Promise.reject(Error("The room's latest battle changed.")));
 x.ui.set(room,{x:1,y:2},false,false);await flush();await flush();
 await x.history.children[0].children[1].onclick();
 assert.equal(x.history.children.at(-1).textContent,"Scrying Glass: The room's latest battle changed.");
 assert.equal(x.history.children[0].children[1].disabled,false);
 // SG-TODO-046: setups are shown by display name (setup name as tooltip), falling back to the setup name.
 x=make(url=>url.endsWith("/access")?{enabled:true,verified:true,retry_after_seconds:60}:
   {matched:true,setup_name:"guard-room",setup_names:["guard-room","guard-room-2"],
    setup_display_names:{"guard-room":"Guard Room (north)"},message:"two",retry_after_seconds:60});
 x.ui.set(room,{x:1,y:2},false,false);await flush();
 const labels=x.results.children[1].children.map(li=>li.children[0]);
 assert.deepEqual(labels.map(l=>l.textContent),["Guard Room (north)","guard-room-2"]);
 assert.deepEqual(labels.map(l=>l.title),["Setup name: guard-room","Setup name: guard-room-2"]);
 assert.equal(x.results.children[1].children[0].children[1].textContent,"Exact match");
 assert.equal(x.ui.constructor.battleDetail({setup_display:"Guard Room (north)",current_setup:"guard-room",rounds:2,foes:[]}),
   "Setup: Guard Room (north) · 2 rounds");
 assert.equal(x.ui.constructor.battleDetail({setup_display:null,current_setup:null,setup:"guard-room",foes:[]}),"Setup: guard-room");
 console.log("Automatic gate/backoff/cache, prefix-list rendering, exact markers and safe stale-result, create, change-feed, monster and battle-history regressions passed");
})().catch(e=>{console.error(e);process.exitCode=1;});
