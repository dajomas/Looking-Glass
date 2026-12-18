// I16: double-reveal badges show ↺ for rooms that revert when covered in labyrinth mode.
const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
class Element{constructor(){this.children=[];this.hidden=false;this.style={setProperty:(k,v)=>{this.style[k]=v;}};}
  replaceChildren(...c){this.children=c;}append(...c){this.children.push(...c);}}
const ctx={window:{},document:{createElement:()=>new Element()}};
vm.runInNewContext(fs.readFileSync("static/js/double_reveal_markers.js","utf8"),ctx);
const layer=new Element(),legend=new Element(),markers=new ctx.window.LGDoubleRevealMarkers(layer,legend);
const room=(o)=>({area_key:"k"+JSON.stringify(o),x:1,y:2,revision:1,valid_geometry:true,true_active:0,destination_map_id:null,labyrinth_revert:0,...o});
markers.draw({image_revision:1,rooms:[room({}),room({true_active:1,destination_map_id:3}),room({true_active:1})]},true);
assert.deepEqual(layer.children.map(m=>m.textContent),["2","↗"]);   // a true room without destination has no badge
assert.ok(!legend.textContent.includes("↺"));
markers.draw({image_revision:1,rooms:[room({labyrinth_revert:1}),room({true_active:1,destination_map_id:3,labyrinth_revert:1}),
  room({true_active:1,labyrinth_revert:1})]},true);
assert.deepEqual(layer.children.map(m=>m.textContent),["2↺","↗↺","↺"]);
assert.ok(legend.textContent.endsWith("↺ = reverts to its initial look when covered in labyrinth mode."));
console.log("labyrinth marker regressions passed");
