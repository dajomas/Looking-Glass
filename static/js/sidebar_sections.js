// Fog-editor menu (I19): the sidebar is a menu bar of sections. Opening one closes the others
// (an accordion); its options take a column left of the map (main.menu-panel-open; on narrow
// screens they lie over the map); none open: no panel. The open
// section is remembered for this browser tab, so it stays open on another map or a reload.
// Nested controls (help topics, party settings) are independent.
(()=>{
 "use strict";
 const sidebar=document.getElementById("sidebar");if(!sidebar)return;
 const KEY="lg-open-panel";
 const panels=[...sidebar.querySelectorAll('details[name="fog-editor-panels"]')];
 const store=(value)=>{try{if(value)sessionStorage.setItem(KEY,value);else sessionStorage.removeItem(KEY);}catch(_){}};
 const current=()=>panels.find(panel=>panel.open)||null;
 // Each section's options get a heading and a close button (the menu item also closes it).
 for(const panel of panels){
  const content=panel.querySelector(":scope > .panel-content"),summary=panel.querySelector(":scope > summary");
  if(!content||!summary||typeof document.createElement!=="function")continue;
  const head=document.createElement("div");head.className="panel-head";
  const title=document.createElement("h2");title.textContent=summary.getAttribute("title")||summary.textContent.trim();
  const close=document.createElement("button");close.type="button";close.className="panel-close";
  close.setAttribute("aria-label","Close "+title.textContent);close.textContent="×";
  close.addEventListener("click",()=>{panel.open=false;summary.focus?.();});
  head.append(title,close);content.prepend(head);
 }
 // Markup supplies the initial closed state. This fallback also works without native name support.
 const main=sidebar.parentElement;
 const mark=()=>main?.classList?.toggle("menu-panel-open",Boolean(current()));
 for(const panel of panels)panel.addEventListener("toggle",()=>{
  if(panel.open)for(const other of panels)if(other!==panel&&other.open)other.open=false;
  store(current()?.id||"");
  mark();
 });
 let keep=null;
 try{keep=sessionStorage.getItem(KEY);}catch(_){}
 const target=keep&&panels.find(panel=>panel.id===keep&&!panel.closest("[hidden]"));
 if(target)target.open=true;
 mark();
 // The panels start right under the menu bar, which wraps on narrow screens.
 const measure=()=>{if(main?.style)main.style.setProperty("--menubar-h",sidebar.offsetHeight+"px");};
 measure();
 if(typeof ResizeObserver==="function")new ResizeObserver(measure).observe(sidebar);
 window.LGSidebarSections={
  // Kept for callers that leave the page on purpose (following a party): the open section is stored already.
  keepOpen(){store(current()?.id||"");},
 };
})();
