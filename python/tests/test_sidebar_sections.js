// Fog-editor menu (I19): accordion of sections, remembered per tab, panel headings with a close button.
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict");
const source=fs.readFileSync("static/js/sidebar_sections.js","utf8");
function element(tag){
  return {tag,children:[],attrs:{},listeners:{},style:{props:{},setProperty(k,v){this.props[k]=v;}},
    append(...xs){this.children.push(...xs);},prepend(x){this.children.unshift(x);},
    setAttribute(k,v){this.attrs[k]=v;},getAttribute(k){return this.attrs[k]??null;},
    addEventListener(type,fn){this.listeners[type]=fn;},closest(){return null;},focus(){}};
}
function panel(id,title){
  const p=element("details");p.id=id;p.open=false;
  const summary=element("summary");summary.textContent=title;
  const content=element("div");content.className="panel-content";
  p.querySelector=(sel)=>sel.includes("summary")?summary:content;
  p.toggle=()=>p.listeners.toggle();p.content=content;
  return p;
}
function page(panels,session){
  const main=element("main");
  const sidebar=element("aside");sidebar.offsetHeight=48;sidebar.parentElement=main;
  sidebar.querySelectorAll=(selector)=>{assert.equal(selector,'details[name="fog-editor-panels"]');return panels;};
  const win={};
  vm.runInNewContext(source,{document:{getElementById:()=>sidebar,createElement:element},window:win,sessionStorage:session});
  return {win,main};
}
const store=new Map(),session={getItem:k=>store.has(k)?store.get(k):null,setItem:(k,v)=>store.set(k,String(v)),removeItem:k=>store.delete(k)};

// Accordion: opening one closes the others; the open one is remembered, none open: forgotten.
const fog=panel("fog-panel","Fog"),walls=panel("walls-panel","Walls"),help=panel("editor-help","");
help.querySelector("summary").setAttribute("title","Help");
const first=page([fog,walls,help],session);
assert.equal(first.main.style.props["--menubar-h"],"48px");
fog.open=true;fog.toggle();assert.equal(store.get("lg-open-panel"),"fog-panel");
walls.open=true;walls.toggle();assert.equal(fog.open,false);assert.equal(store.get("lg-open-panel"),"walls-panel");
walls.open=false;walls.toggle();assert.equal(store.has("lg-open-panel"),false);

// Each panel got a heading and a close button that closes it.
const head=fog.content.children[0];
assert.equal(head.className,"panel-head");
assert.equal(head.children[0].textContent,"Fog");
assert.equal(help.content.children[0].children[0].textContent,"Help");
fog.open=true;head.children[1].listeners.click();assert.equal(fog.open,false);

// Another map or a reload in the same tab opens the remembered section again.
store.set("lg-open-panel","walls-panel");
const w2=panel("walls-panel","Walls"),f2=panel("fog-panel","Fog");
const second=page([f2,w2],session);
assert.equal(w2.open,true);assert.equal(f2.open,false);
second.win.LGSidebarSections.keepOpen();assert.equal(store.get("lg-open-panel"),"walls-panel");
store.clear();const f3=panel("fog-panel","Fog");page([f3],session);assert.equal(f3.open,false);
console.log("Fog-editor menu: accordion, remembered section, headings and close buttons passed");
