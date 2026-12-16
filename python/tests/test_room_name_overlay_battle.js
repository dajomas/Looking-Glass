// Named / unnamed overlay legend: blue battle-setup count only when Scrying Glass answered.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const calls=[];const node=()=>({hidden:true,checked:false,textContent:'',setAttribute(){},removeAttribute(){},addEventListener(){}});
const c={window:{},document:{getElementById:node},LGApi:{post:(path,body)=>{calls.push([path,body]);return new Promise(()=>{});}}};
vm.runInNewContext(fs.readFileSync('static/js/room_name_overlay.js','utf8'),c);
const legend=c.window.LGRoomNameOverlay.legendText;
assert.equal(legend({named:5,unnamed:3,battle:2,scrying_glass:{enabled:true,verified:true,message:''}}),
  'Blue: battle setup (2) · Green: named (3) · Red: unnamed (3)');
assert.equal(legend({named:5,unnamed:3,battle:0,scrying_glass:{enabled:false,verified:false,message:''}}),
  'Green: named (5) · Red: unnamed (3)');
assert.equal(legend({named:5,unnamed:3,battle:0,scrying_glass:{enabled:true,verified:false,message:'Scrying Glass is unreachable.'}}),
  'Green: named (5) · Red: unnamed (3) · Battle setups unavailable: Scrying Glass is unreachable.');
assert.equal(legend({named:1,unnamed:0}),'Green: named (1) · Red: unnamed (0)');
assert.equal(legend({named:6,unnamed:3,battle:2,cleared:1,scrying_glass:{enabled:true,verified:true}}),
  'Blue: battle setup (2) · Grey: cleared (1) · Green: named (3) · Red: unnamed (3)');
assert.equal(legend({named:6,unnamed:3,battle:0,cleared:2,scrying_glass:{enabled:true,verified:false,message:'down'}}),
  'Grey: cleared (2) · Green: named (4) · Red: unnamed (3) · Battle setups unavailable: down');
const overlay=new c.window.LGRoomNameOverlay(4,()=>{});
overlay.checkbox.checked=true;overlay.enabled=true;overlay.refresh();
assert.equal(JSON.stringify(calls),JSON.stringify([['/api/maps/4/room-name-overlay',{}]]));   // POST: may sign in to Scrying Glass
console.log('room name overlay battle legend ok');
