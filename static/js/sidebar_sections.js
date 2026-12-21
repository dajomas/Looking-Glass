// Fog-editor peer sections form an accordion; nested controls and legend are independent.
(()=>{
 "use strict";
 const sidebar=document.getElementById("sidebar");if(!sidebar)return;
 const panels=[...sidebar.querySelectorAll('details[name="fog-editor-panels"]')];
 // Markup supplies the initial closed state. This fallback also works without native name support.
 for(const panel of panels)panel.addEventListener("toggle",()=>{
  if(panel.open)for(const other of panels)if(other!==panel&&other.open)other.open=false;
 });
 // A move to another map by the editor itself (e.g. following the active party, I18)
 // keeps the open section open; set once by LGSidebarSections.keepOpen and used once.
 let keep=null;
 try{keep=sessionStorage.getItem("lg-open-panel");sessionStorage.removeItem("lg-open-panel");}catch(_){}
 const target=keep&&panels.find(panel=>panel.id===keep);
 if(target)target.open=true;
 window.LGSidebarSections={keepOpen(){
  const open=panels.find(panel=>panel.open);
  try{if(open&&open.id)sessionStorage.setItem("lg-open-panel",open.id);}catch(_){}
 }};
})();
