// Battle screen (battle port): blank until the DM zooms a room; follows refresh/battle-focus messages.
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const tick=()=>new Promise(resolve=>setImmediate(resolve));
const settle=async()=>{for(let i=0;i<6;i++)await tick();};
function response(data,status=200){return {ok:status>=200&&status<300,status,json:async()=>data};}
function app(){
  const elements=new Map(),intervals=[],fetches=[];let socket,state={ok:true,campaign:"C",focus:null},status=200;
  const element=id=>{if(!elements.has(id))elements.set(id,{hidden:false,src:"",textContent:"",
    classList:{on:false,add(c){if(c==="on")this.on=true;},remove(c){if(c==="on")this.on=false;}},
    removeAttribute(name){this[name]="";}});return elements.get(id);};
  const location={protocol:"http:",host:"test",pathname:"/c/4",href:""};
  const context={console,Date,document:{getElementById:element,fullscreenElement:null},location,
    window:{LG_CAMPAIGN:4,addEventListener(){}},
    Image:class{decode(){return Promise.resolve();}},
    WebSocket:class{constructor(url){this.url=url;this.readyState=1;socket=this;}send(){}close(){}},
    setInterval(fn,ms){intervals.push({fn,ms});return intervals.length;},clearInterval(){},setTimeout(){return 1;},clearTimeout(){},
    fetch:async(url)=>{fetches.push(url);return response(state,status);}};
  context.window.LG_CAMPAIGN=4;context.LG_CAMPAIGN=4;
  vm.createContext(context);context.window=Object.assign(context,context.window);
  vm.runInContext(fs.readFileSync(path.join(__dirname,"../../static/js/battle_display.js"),"utf8"),context);
  return {context,element,fetches,get socket(){return socket;},set state(v){state=v;},set status(v){status=v;},intervals,location};
}
(async()=>{
  const t=app();await settle();
  const img=t.element("battle-map"),blank=t.element("blank");
  assert.equal(t.socket.url,"ws://test/ws/c/4");
  assert.equal(t.fetches[0],"/api/c/4/battle");
  assert.equal(img.hidden,true);assert.equal(blank.hidden,false);           // starts blank
  assert.equal(t.element("blank-text").textContent,"");
  t.state={ok:true,campaign:"C",focus:{version:"1:a-1-2~3",map:"Crypt",image_url:"/api/c/4/battle-image?v=1:a-1-2~3"}};
  t.socket.onmessage({data:JSON.stringify({type:"battle-focus",state:"zoomed"})});await settle();
  assert.equal(img.hidden,false);assert.equal(blank.hidden,true);
  assert.equal(img.src,"/api/c/4/battle-image?v=1:a-1-2~3");
  assert.equal(t.element("battle-name").textContent,"Crypt");
  const before=t.fetches.length;
  t.socket.onmessage({data:JSON.stringify({type:"viewer-zoom",command_id:"x",version:"v",point:{x:1,y:1}})});await settle();
  assert.equal(t.fetches.length,before);                                        // player zoom commands are ignored
  t.state={ok:true,campaign:"C",focus:null};
  t.socket.onmessage({data:JSON.stringify({type:"refresh",reason:"active-map"})});await settle();
  assert.equal(img.hidden,true);assert.equal(blank.hidden,false);           // map switch / zoom out: blank
  t.status=404;t.intervals.find(i=>i.ms===40000).fn();await settle();
  assert.equal(t.element("blank-text").textContent,"This campaign is no longer available.");
  t.status=401;t.socket.onmessage({data:'{"type":"refresh"}'});await settle();
  assert.equal(t.location.href,"/login?next=%2Fc%2F4");
  t.socket.onopen();assert.equal(t.element("conn-dot").classList.on,true);
  console.log("battle display ok");
})().catch(error=>{console.error(error);process.exit(1);});
