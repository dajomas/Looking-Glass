const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const panel=()=>({open:false,addEventListener(type,fn){this.toggle=fn;}});
const a=panel(),b=panel(),c=panel(),legend=panel(),alignment=panel();legend.open=true;
const sidebar={querySelectorAll(selector){assert.equal(selector,'details[name="fog-editor-panels"]');return [a,b,c];}};
const win={};
vm.runInNewContext(fs.readFileSync("static/js/sidebar_sections.js","utf8"),{document:{getElementById:()=>sidebar},window:win});
a.open=true;a.toggle();assert.equal(b.open,false);assert.equal(legend.open,true);
b.open=true;b.toggle();assert.equal(a.open,false);assert.equal(b.open,true);assert.equal(legend.open,true);
legend.open=false;c.open=true;c.toggle();assert.equal(b.open,false);assert.equal(legend.open,false);
alignment.open=true;assert.equal(c.open,true);assert.equal(legend.open,false);
assert.equal(legend.toggle,undefined);assert.equal(alignment.toggle,undefined);
// Following the active party to another map keeps the open section open (once).
const store=new Map(),session={getItem:k=>store.has(k)?store.get(k):null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)};
const fog=panel(),walls=panel();fog.id="fog-panel";walls.id="walls-panel";fog.open=true;
const page=()=>{const w={};vm.runInNewContext(fs.readFileSync("static/js/sidebar_sections.js","utf8"),
  {document:{getElementById:()=>({querySelectorAll:()=>[walls,fog]})},window:w,sessionStorage:session});return w;};
page().LGSidebarSections.keepOpen();assert.equal(store.get("lg-open-panel"),"fog-panel");
fog.open=false;page();assert.equal(fog.open,true);assert.equal(store.has("lg-open-panel"),false);
fog.open=false;page();assert.equal(fog.open,false);
console.log("Sidebar peer accordion, independent nested state and manually closed legend passed");
