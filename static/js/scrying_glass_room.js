/* Automatic saved-name lookup, gated by server-side configuration/access verification. */
window.LGScryingGlassRoom = class {
  constructor(mapId) {
    this.mapId=mapId;this.generation=0;this.key="";this.inFlight=false;
    this.room=null;this.point=null;this.valid=false;this.checkedUntil=0;
    this.gate=null;this.gateUntil=0;this.gatePromise=null;this.cache=new Map();
    this.status=document.getElementById("scrying-room-status");
    this.results=document.getElementById("scrying-room-results");
    this.createButton=document.getElementById("scrying-room-create");
    this.creating=false;this.notice=null;this.items=new Map();this.monsterData=null;this.monsterTimer=null;
    this.history=document.getElementById("scrying-room-history");this.historyData=null;this.marking=false;
    if(this.createButton)this.createButton.onclick=()=>this.create();
    // Setups changed (created here, or seen in Scrying Glass's event feed): look again.
    window.addEventListener?.("lg-scrying-setups-changed",()=>this.refreshAfterChange());
    this.render({message:""});
  }
  refreshAfterChange() {
    this.cache.clear();this.checkedUntil=0;
    if(!this.valid || this.creating)return;
    this.generation++;this.inFlight=false; // drop an answer that may predate the change
    this.check();
  }
  render(result) {
    this.results.replaceChildren();this.results.hidden=true;this.items=new Map();
    this.status.textContent=result.message||"";this.status.hidden=!this.status.textContent;
    // I9: offered only when the linked campaign's token may write and no setup matches.
    if(this.createButton) {
      this.createButton.hidden=!(result.can_create && !result.matched);
      this.createButton.disabled=this.creating;
    }
    const names=Array.isArray(result.setup_names) ? result.setup_names.filter(name=>typeof name==="string") : [];
    if(!result.matched || !names.length)return;
    this.lastResult=result;
    this.status.hidden=true;
    if(this.notice && this.notice.key===this.key) {
      const notice=document.createElement("p");notice.className="scrying-created";
      notice.textContent=this.notice.message;this.results.append(notice);
    }
    const heading=document.createElement("p"),badge=document.createElement("span");
    heading.className="scrying-match-heading";badge.className="scrying-match-badge";
    badge.textContent="✓ "+(names.length===1 ? "Battle setup found" : `${names.length} battle setups found`);
    heading.append(badge);
    const list=document.createElement("ul");list.className="scrying-match-list";
    // Matching uses setup names; the DM sees Scrying Glass's display names (falling back to the setup name).
    const displays=result.setup_display_names&&typeof result.setup_display_names==="object"?result.setup_display_names:{};
    for(const name of names) {
      const item=document.createElement("li"),label=document.createElement("span");
      const display=typeof displays[name]==="string"&&displays[name]?displays[name]:name;
      label.className="scrying-setup-name";label.textContent=display;label.title=`Setup name: ${name}`;item.append(label);
      if(name===result.setup_name) {
        const exact=document.createElement("span");exact.className="scrying-exact-label";
        exact.textContent="Exact match";item.append(exact);
      }
      const box=document.createElement("div");box.className="scrying-monsters";item.append(box);
      this.items.set(name,box);
      list.append(item);
    }
    this.results.append(heading,list);this.results.hidden=false;
    if(this.monsterData?.key===this.key)this.renderMonsters();
  }
  // I10: read-only monster lists per matching setup (campaign-token connections only).
  static hpText(m) {
    if(typeof m.hp!=="number")return "–";
    return (typeof m.max_hp==="number"?`${m.hp}/${m.max_hp}`:String(m.hp))+(m.temp_hp?` (+${m.temp_hp})`:"");
  }
  static stateText(m) {return [m.state||"",...(m.ally?["ally"]:[]),...(m.in_battle?["in battle"]:[])].join(" · ");}
  monsterTable(setup) {
    const el=tag=>document.createElement(tag);
    if(setup.error) {const p=el("p");p.className="small";p.textContent="Monsters unavailable: "+setup.error;return p;}
    const details=el("details"),summary=el("summary"),monsters=Array.isArray(setup.monsters)?setup.monsters:[];
    details.open=this.items.size===1;
    summary.textContent=`${monsters.length} monster${monsters.length===1?"":"s"}`
      +(setup.live?" · live (loaded in Scrying Glass)":"")+(setup.truncated?" · list shortened":"");
    details.append(summary);
    if(!monsters.length)return details;
    // Two lines per monster: the narrow room panel has no room for a five-column table.
    const list=el("ul");list.className="scrying-monster-list";
    for(const m of monsters) {
      const item=el("li"),top=el("div"),name=el("span"),hp=el("span"),info=el("div");
      if(m.defeated)item.className="scrying-defeated";
      top.className="scrying-monster-top";name.className="scrying-monster-name";hp.className="scrying-monster-hp";
      info.className="scrying-monster-info";
      name.textContent=m.name;hp.textContent="HP "+this.constructor.hpText(m);
      info.textContent=[m.species,typeof m.ac==="number"?`AC ${m.ac}`:null,this.constructor.stateText(m)].filter(Boolean).join(" · ");
      top.append(name,hp);item.append(top,info);list.append(item);
    }
    details.append(list);return details;
  }
  renderMonsters() {
    const data=this.monsterData?.data;
    if(!data || data.enabled===false)return;
    for(const setup of data.setups||[]) {
      const box=this.items.get(setup.name);
      if(box)box.replaceChildren(this.monsterTable(setup));
    }
    const note=document.createElement("p");note.className="small scrying-monster-note";
    note.textContent=data.error?"Monsters unavailable: "+data.error:data.more?`Monsters of ${data.more} more setups are not shown.`:"";
    if(note.textContent)this.results.append(note);
  }
  async loadMonsters() {
    if(!this.valid)return;
    const gen=this.generation,key=this.key,room=this.room,point=this.point;
    clearTimeout(this.monsterTimer);
    let data;
    try {
      data=await LGApi.post(`/api/maps/${this.mapId}/scrying-glass/monsters`,{
        x:point.x,y:point.y,area_key:room.area_key,revision:room.revision});
    } catch(error) {data={enabled:true,setups:[],error:error.message};}
    if(gen!==this.generation || key!==this.key)return;
    this.monsterData={key,data};
    if(!this.results.hidden)this.render(this.lastResult);
    // Live values change during play: read them again while this room stays selected.
    if(data.refresh_seconds) {
      this.monsterTimer=setTimeout(()=>{if(gen===this.generation)this.loadMonsters();},
        Math.max(5,Number(data.refresh_seconds))*1000*(document.hidden?4:1));
    }
  }
  async create() {
    if(!this.valid || this.creating)return;
    const gen=this.generation,key=this.key,room=this.room,point=this.point;
    this.creating=true;this.createButton.disabled=true;
    this.status.textContent="Creating battle setup in Scrying Glass…";this.status.hidden=false;
    try {
      const result=await LGApi.post(`/api/maps/${this.mapId}/scrying-glass/create-setup`,{
        x:point.x,y:point.y,area_key:room.area_key,revision:room.revision});
      if(gen===this.generation) {this.notice={key,message:result.message};this.status.textContent=result.message;}
      this.creating=false;
      // This panel, List rooms and the named-areas overlay read the same (now forgotten) setup list.
      window.dispatchEvent(new CustomEvent("lg-scrying-setups-changed",{detail:result}));
    } catch(error) {
      if(gen!==this.generation)return;
      this.status.textContent="Scrying Glass: "+error.message;this.status.hidden=false;
    } finally {
      this.creating=false;
      if(this.createButton)this.createButton.disabled=false;
    }
  }
  // I12/I13: cleared marker and encounter history of the selected room (campaign-token connections).
  static when(value) {
    const d=new Date(value);
    if(!value || Number.isNaN(d.getTime()))return value||"";
    const p=n=>String(n).padStart(2,"0");
    return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  }
  static battleLine(b) {
    const labels={cleared:"Cleared",ended:"Ended, not cleared",interrupted:"Interrupted",running:"In progress",unknown:"Outcome unknown"};
    let start=this.when(b.started_at),end=this.when(b.ended_at);
    if(start&&end&&start.slice(0,10)===end.slice(0,10))end=end.slice(11);
    return `${labels[b.outcome]||labels.unknown} · ${end?`${start||"?"} – ${end}`:(start||"time unknown")}`;
  }
  static battleDetail(b) {
    const parts=[],setup=b.setup_display||b.current_setup||b.setup;
    if(setup)parts.push(`Setup: ${setup}`);
    if(typeof b.rounds==="number")parts.push(`${b.rounds} round${b.rounds===1?"":"s"}`);
    if(b.estimated)parts.push("estimated");
    const defeated=(b.foes||[]).filter(f=>f.defeated).map(f=>f.name+(typeof f.xp==="number"?` (${f.xp} XP)`:""));
    if(defeated.length)parts.push("Defeated: "+defeated.join(", "));
    return parts.join(" · ");
  }
  renderHistory() {
    if(!this.history)return;
    this.history.replaceChildren();
    const data=this.historyData?.key===this.key?this.historyData.data:null;
    this.history.hidden=!data||data.enabled===false;
    if(this.history.hidden)return;
    const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;};
    if(data.error){this.history.append(el("p","small","Battle history unavailable: "+data.error));return;}
    if(data.cleared||data.dismissed) {
      const row=el("div","scrying-cleared-row"),button=el("button","",data.cleared?"Remove cleared marker":"Show cleared marker");
      button.type="button";button.disabled=this.marking;button.onclick=()=>this.setCleared(!data.cleared);
      row.append(data.cleared?el("span","scrying-cleared-badge","✓ Cleared"):el("span","small","Cleared marker removed"),button);
      this.history.append(row);
    }
    if(data.running)this.history.append(el("p","scrying-running","⚔ Battle in progress"));
    const battles=Array.isArray(data.battles)?data.battles:[];
    if(!battles.length){this.history.append(el("p","small","No battles fought with this room's setups yet."));return;}
    const details=el("details"),list=el("ul","scrying-battle-list");
    details.append(el("summary","",`Encounter history (${data.total??battles.length})`));
    for(const b of battles) {
      const item=el("li",b.outcome==="cleared"?"scrying-battle-cleared":"");
      item.append(el("div","scrying-battle-line",this.constructor.battleLine(b)));
      const detail=this.constructor.battleDetail(b);if(detail)item.append(el("div","scrying-battle-detail",detail));
      list.append(item);
    }
    details.append(list);
    if((data.total??0)>battles.length)details.append(el("p","small",`Showing the newest ${battles.length}.`));
    if(data.complete===false)details.append(el("p","small","Only the newest 200 battles of the campaign were searched."));
    for(const note of data.notes||[])details.append(el("p","small",note));
    this.history.append(details);
  }
  async loadHistory() {
    if(!this.valid || !this.history)return;
    const gen=this.generation,key=this.key,room=this.room,point=this.point;
    let data;
    try {
      data=await LGApi.post(`/api/maps/${this.mapId}/scrying-glass/history`,{
        x:point.x,y:point.y,area_key:room.area_key,revision:room.revision});
    } catch(error) {data={enabled:true,error:error.message};}
    if(gen!==this.generation || key!==this.key)return;
    this.historyData={key,data};this.renderHistory();
  }
  async setCleared(show) {
    const data=this.historyData?.data;
    if(!this.valid || this.marking || !data?.latest_battle_id)return;
    const room=this.room,point=this.point;
    this.marking=true;this.renderHistory();
    try {
      await LGApi.post(`/api/maps/${this.mapId}/scrying-glass/cleared`,{
        x:point.x,y:point.y,area_key:room.area_key,revision:room.revision,battle_id:data.latest_battle_id,show});
      this.marking=false;
      // The overlay and List rooms show cleared rooms too.
      window.dispatchEvent(new CustomEvent("lg-scrying-setups-changed",{detail:{source:"cleared-marker"}}));
    } catch(error) {
      this.marking=false;this.renderHistory();
      this.history.append(Object.assign(document.createElement("p"),{className:"small",textContent:"Scrying Glass: "+error.message}));
    }
  }
  ttl(result) {return Math.min(60,Math.max(1,Number(result?.retry_after_seconds)||30))*1000;}
  set(room,point,editing,dirty) {
    const valid=!!room && !!point && !editing && !dirty && !!room.name?.trim();
    // Selection coordinates do not affect an area identity; avoid repeated checks in one room.
    const key=JSON.stringify([room?.area_key,room?.revision,room?.name,valid]);
    if(key!==this.key) {
      this.key=key;this.generation++;this.inFlight=false;this.checkedUntil=0;
      clearTimeout(this.monsterTimer);this.monsterData=null;
      this.historyData=null;this.renderHistory();
      this.render({message:""});
    }
    this.room=room;this.point=point;this.valid=valid;
    if(!valid || this.inFlight || Date.now()<this.checkedUntil)return;
    const cached=this.cache.get(key);
    if(cached && cached.until>Date.now() && this.gate?.verified) {
      this.render(cached.result);
      this.checkedUntil=cached.until;
      if(cached.result.matched)this.loadMonsters();
      this.loadHistory();
      return;
    }
    this.check();
  }
  async verifyAccess() {
    if(this.gate && Date.now()<this.gateUntil)return this.gate;
    if(!this.gatePromise) {
      this.gatePromise=LGApi.post(`/api/maps/${this.mapId}/scrying-glass/access`,{}).then(result=>{
        this.gate=result;this.gateUntil=Date.now()+this.ttl(result);return result;
      }).finally(()=>{this.gatePromise=null;});
    }
    return this.gatePromise;
  }
  async check() {
    if(!this.valid || this.inFlight)return;
    const gen=this.generation,key=this.key,room=this.room,point=this.point;
    this.inFlight=true;
    try {
      const gate=await this.verifyAccess();
      if(gen!==this.generation)return;
      if(!gate.enabled || !gate.verified) {
        this.checkedUntil=this.gateUntil;
        this.render({message:gate.enabled ? (gate.message||"") : ""});return;
      }
      this.render({message:"Checking Scrying Glass…"});
      const result=await LGApi.post(`/api/maps/${this.mapId}/scrying-glass/check`,{
        x:point.x,y:point.y,area_key:room.area_key,revision:room.revision});
      if(gen!==this.generation)return;
      const until=Math.min(this.gateUntil,Date.now()+this.ttl(result));
      this.checkedUntil=until;
      this.render(result);
      if(result.matched)this.loadMonsters();
      this.loadHistory();
      if(result.enabled===false || result.verified===false) {
        this.gate=result;this.gateUntil=until;
      }
      if(this.cache.size>=64)this.cache.delete(this.cache.keys().next().value);
      this.cache.set(key,{until,result});
    } catch(error) {
      if(gen!==this.generation)return;
      this.cache.clear();
      // Stop rapid room changes from repeatedly attempting a failed connection/login.
      this.gate={enabled:true,verified:false,message:"Scrying Glass: "+error.message};
      this.gateUntil=Date.now()+30000;
      if(gen===this.generation) {
        this.checkedUntil=this.gateUntil;this.render({message:this.gate.message});
      }
    } finally {if(gen===this.generation)this.inFlight=false;}
  }
};

/* Follows the linked campaign's Scrying Glass event feed (through Looking Glass) while the editor is open. */
window.LGScryingGlassChanges = class {
  constructor(mapId) {
    this.mapId=mapId;this.version=null;this.timer=null;this.stopped=false;
    document.addEventListener?.("visibilitychange",()=>{if(!document.hidden&&!this.stopped)this.schedule(0);});
  }
  start() {this.schedule(0);return this;}
  stop() {this.stopped=true;clearTimeout(this.timer);}
  schedule(seconds) {
    clearTimeout(this.timer);
    if(!this.stopped)this.timer=setTimeout(()=>this.poll(),seconds*1000);
  }
  async poll() {
    if(this.stopped)return;
    if(document.hidden){this.schedule(60);return;} // a visible tab polls again at once
    let result;
    try {result=await LGApi.post(`/api/maps/${this.mapId}/scrying-glass/changes`,{});}
    catch(error) {this.schedule(60);return;}
    if(!result.enabled){this.stop();return;} // not connected with a campaign token
    if(result.version!==null && result.version!==undefined) {
      if(this.version!==null && result.version!==this.version)
        window.dispatchEvent(new CustomEvent("lg-scrying-setups-changed",{detail:{source:"scrying-glass"}}));
      this.version=result.version;
    }
    this.schedule(Math.min(300,Math.max(5,Number(result.retry_after_seconds)||15)));
  }
};
