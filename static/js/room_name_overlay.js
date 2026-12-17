// Saved room-name coverage, independent of reveal state and edit highlighting.
window.LGRoomNameOverlay = class {
  constructor(mapId, toast) {
    this.mapId=mapId;this.toast=toast;this.enabled=false;this.generation=0;this.stamp=null;this.loading=false;
    this.$=id=>document.getElementById(id);
    this.checkbox=this.$("room-select-mode");this.button=this.$("room-name-toggle");
    this.image=this.$("room-name-overlay");this.legend=this.$("room-name-legend");
    this.button.onclick=()=>{
      if(!this.checkbox.checked)return;
      this.enabled=!this.enabled;this.sync();
    };
    this.checkbox.addEventListener("change",()=>this.sync());
    this.sync();
  }
  // Blue only when Scrying Glass answered; green then counts named rooms without a setup.
  static legendText(result) {
    const sg=result.scrying_glass||{},battle=sg.verified?(result.battle||0):0,cleared=result.cleared||0;
    const parts=[];
    if(sg.verified)parts.push(`Blue: battle setup (${battle})`);
    if(cleared)parts.push(`Grey: cleared (${cleared})`); // I12: from the battle history, wins over blue
    parts.push(`Green: named (${result.named-battle-cleared})`,`Red: unnamed (${result.unnamed})`);
    if(sg.enabled&&!sg.verified)parts.push(`Battle setups unavailable${sg.message?`: ${sg.message}`:""}`);
    return parts.join(" · ");
  }
  clear() {
    this.generation++;this.loading=false;
    this.image.hidden=true;this.image.removeAttribute("src");this.legend.hidden=true;
  }
  sync() {
    this.button.hidden=!this.checkbox.checked;
    if(!this.checkbox.checked)this.enabled=false;
    this.button.textContent=this.enabled?"Hide named / unnamed areas":"Show named / unnamed areas";
    this.button.setAttribute("aria-pressed",String(this.enabled));
    if(!this.enabled){this.clear();return;}
    this.refresh();
  }
  mapChanged(state) {
    const stamp=JSON.stringify([state.cache_token,state.walls_version,state.room_notes_version,state.width,state.height]);
    if(stamp===this.stamp)return;
    this.stamp=stamp;
    if(this.enabled)this.refresh();
  }
  async refresh() {
    if(!this.enabled||!this.checkbox.checked)return;
    this.clear();const generation=this.generation;this.loading=true;
    try {
      const result=await LGApi.post(`/api/maps/${this.mapId}/room-name-overlay`,{});
      if(generation!==this.generation||!this.enabled||!this.checkbox.checked)return;
      this.image.src=`data:image/png;base64,${result.png}`;this.image.hidden=false;
      this.legend.textContent=this.constructor.legendText(result);
      this.legend.hidden=false;
    } catch(error){
      if(generation!==this.generation)return;
      this.stamp=null; // Let an unchanged-state poll retry this failed request.
      this.clear();this.toast("Room name overlay: "+error.message,"warn");
    } finally {if(generation===this.generation)this.loading=false;}
  }
};
