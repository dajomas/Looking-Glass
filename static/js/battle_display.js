// Battle screen: blank until the DM double-clicks a revealed room, then only that room, fitted.
(function () {
  "use strict";
  const CID = window.LG_CAMPAIGN;
  const $ = (id) => document.getElementById(id);
  const img = $("battle-map"), blank = $("blank"), dot = $("conn-dot"), nameEl = $("battle-name");
  let shown = null, generation = 0;

  function showBlank(text) {
    shown = null;
    img.hidden = true; img.removeAttribute("src");
    blank.hidden = false; nameEl.textContent = "";
    $("blank-text").textContent = text || "";
  }

  async function refresh() {
    const current = ++generation;
    try {
      const resp = await fetch(`/api/c/${CID}/battle`, {credentials: "same-origin", cache: "no-store",
                                                         headers: {Accept: "application/json"}});
      if (current !== generation) return;
      if (resp.status === 401) {location.href = "/login?next=" + encodeURIComponent(location.pathname); return;}
      if (!resp.ok) {showBlank("This campaign is no longer available."); return;}
      const s = await resp.json();
      if (current !== generation) return;
      if (!s.focus) {showBlank(); return;}
      if (s.focus.version === shown && !img.hidden) return;
      const next = new Image();
      next.src = s.focus.image_url;
      await next.decode();   // swap only a decoded image: no flash of black between rooms
      if (current !== generation) return;
      img.src = next.src; img.hidden = false; blank.hidden = true;
      shown = s.focus.version; nameEl.textContent = s.focus.map || "";
    } catch (error) {
      if (current === generation) {console.error("Battle refresh failed", error); showBlank();}
    }
  }

  let ws = null, retry = 1000, pingTimer = null, lastMessage = 0;
  function connect() {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${proto}://${location.host}/ws/c/${CID}`);
    ws = socket;
    socket.onopen = () => {
      if (ws !== socket) return;
      dot.classList.add("on"); retry = 1000; lastMessage = Date.now();
      refresh();
      clearInterval(pingTimer);
      pingTimer = setInterval(() => {
        if (ws !== socket || socket.readyState !== 1) return;
        if (Date.now() - lastMessage > 65000) {socket.close(); return;}
        try {socket.send("ping");} catch (_) {socket.close();}
      }, 25000);
    };
    socket.onmessage = (ev) => {
      if (ws !== socket) return;
      lastMessage = Date.now();
      let msg; try {msg = JSON.parse(ev.data);} catch (_) {return;}
      if (msg && (msg.type === "refresh" || msg.type === "battle-focus")) refresh();
    };
    socket.onerror = () => {if (ws === socket) socket.close();};
    socket.onclose = (ev) => {
      if (ws !== socket) return;
      dot.classList.remove("on"); clearInterval(pingTimer);
      if (ev.code === 4401 || ev.code === 4403 || ev.code === 4404) {refresh(); setTimeout(connect, 10000); return;}
      setTimeout(connect, retry); retry = Math.min(retry * 2, 15000);
    };
  }

  $("btn-full").onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
  let hudT; const hud = $("hud");
  const wake = () => {hud.classList.remove("idle"); clearTimeout(hudT); hudT = setTimeout(() => hud.classList.add("idle"), 3000);};
  ["pointermove", "pointerdown", "keydown"].forEach((ev) => window.addEventListener(ev, wake));
  wake();
  showBlank();
  refresh().catch(console.error);
  connect();
  setInterval(() => refresh().catch(() => {}), 40000); // safety net if a WS message is missed
  window.LGBattleDisplay = {refresh};
})();
