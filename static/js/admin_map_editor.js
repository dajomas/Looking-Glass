// DM fog editor: click an area enclosed by walls to reveal / hide it for the players.
(function () {
  "use strict";
  const MAP_ID = window.LG_MAP.id;
  const CAMPAIGN_ID = window.LG_MAP.campaign_id;
  const $ = (id) => document.getElementById(id);

  const vp = $("viewport"), stage = $("stage"), img = $("map-img");
  const fogCanvas = $("fog-canvas"), svg = $("walls-svg");
  const toastEl = $("toast"), busyEl = $("busy");

  let state = null;        // last payload from /api/maps/:id
  let rawWalls = [];       // walls in source coordinates (for live alignment preview)
  let maskImg = null, seenImg = null; // seenImg: I16 tint of areas seen before in labyrinth mode
  let maskKey = "";
  let busy = false;
  let stateGeneration = 0;
  let portalCycle = null;
  let mapTransitions = null;
  let doubleReveal = null;
  let partyBar = null;  // I18; assigned below, but zoom callbacks may run before
  let freehand = null;  // I22 eraser; assigned below
  const arrowHit = new LGDoorArrowHit();
  const doorTapQueue = new LGDoorTapQueue();
  const areaTaps = new LGAdminAreaTaps();
  const stateKey = (s) => `${s.cache_token}-${s.walls_version}-${s.fog_version}-${Number(s.door_arrows_enabled)}`;
  let maskGeneration = 0, imageKey = "";
  const hiddenTypes = new Set();
  const typeNames = ["wall", "door", "locked_door", "unlocked_door", "secret", "portal", "window", "invisible", "ethereal"];
  const visibilityKey = `lg:hidden-wall-types:${MAP_ID}`;
  try {for (const k of JSON.parse(localStorage.getItem(visibilityKey) || "[]")) hiddenTypes.add(k);} catch (_) {}
  function loadError(message) {
    const el = $("map-load-error");
    if (el) {el.textContent = message; el.hidden = !message;}
  }

  let wallWidth = 2;
  function updateWallWidth() {
    areaTaps.cancel();
    doubleReveal?.redraw?.();
    partyBar?.redraw();
    mapTransitions?.draw();
    portalCycle?.refresh();
    const base = wallWidth / pz.scale;
    svg.style.setProperty("--sw", String(base));
    // Apply to existing paths too: changing a preference must not wait for a wall edit.
    for (const path of svg.querySelectorAll("path")) {
      const multiplier = path.classList.contains("w-door") || path.classList.contains("w-secret") || path.classList.contains("w-locked_door") || path.classList.contains("w-unlocked_door") ? 2 : 1;
      path.style.strokeWidth = `${base * multiplier}px`;
    }
  }
  const pz = new PanZoom(vp, stage, { secondaryTap: true, onTap, onChange: updateWallWidth,
    onDragStart: (x, y, e) => freehand?.dragStart(x, y, e) || null });
  LGWallAppearance(MAP_ID, (width) => { wallWidth = width; updateWallWidth(); });
  // The map fits its space again when that changes: a menu panel or Room notes opening or closing.
  if (typeof ResizeObserver === "function") {
    let size = null, timer = null;
    new ResizeObserver(([entry]) => {
      const {width, height} = entry.contentRect, next = `${Math.round(width)}x${Math.round(height)}`;
      if (size === null || next === size) { size = next; return; }
      size = next; clearTimeout(timer); timer = setTimeout(() => { if (state) pz.fit(); }, 80);
    }).observe(vp);
  }
  portalCycle = LGPortalCycle.mount({svg:$("portal-cycle-overlay"),slider:$("portal-cycle-seconds"),output:$("portal-cycle-value"),toggle:$("portal-cycle-enabled"),status:$("portal-cycle-status"),mapId:MAP_ID,
    view:()=>{if(!state)return null;const r=vp.getBoundingClientRect();return {x:pz.x,y:pz.y,scale:pz.scale,workScale:state.work_scale,width:r.width,height:r.height};}});

  mapTransitions = LGMapTransitions.mount({mapId:MAP_ID,campaignId:CAMPAIGN_ID,scale:()=>pz.scale,
    dimensions:()=>state?{width:state.width,height:state.height}:null,
    cancelGestures:()=>{areaTaps.cancel();doorTapQueue.cancel();},
    onSaved:()=>readState()});

  // ------------------------------------------------------------------ UI helpers
  let toastTimer = null;
  function toast(msg, kind = "info", ms = 3500) {
    toastEl.textContent = msg;
    toastEl.className = `toast show toast-${kind}`;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => (toastEl.className = "toast"), ms);
  }
  function setBusy(on) { busy = on; portalCycle?.setBusy(on); if (on) {doorTapQueue.cancel(); areaTaps.cancel();} busyEl.hidden = !on; if (state) syncDoorArrowControls(); }
  const mode = () => document.querySelector('input[name="mode"]:checked').value;

  async function run(fn) {
    if (busy) return;
    ++stateGeneration; // Fence reads started before this action, including failed actions.
    setBusy(true);
    try { return await fn(); }
    catch (err) { toast(err.message, "error", 4000); }
    finally { setBusy(false); }
  }

  const roomNotes = new LGRoomNotes(MAP_ID, toast);
  doubleReveal = LGDoubleReveal({mapId:MAP_ID,run,reload:reloadMap,
    fogMode:()=>!roomNotes.editing(),scale:()=>pz.scale});
  partyBar = window.LGPartyBar?.({mapId:MAP_ID, run, apply:(s)=>applyState(s), toast, scale:()=>pz.scale});
  freehand = window.LGFreehandFog?.({mapId:MAP_ID, run, apply:(s)=>applyState(s), toast, getState:()=>state,
    isBusy:()=>busy, scope:()=>"party", reload:()=>readState(), viewport:vp, toImage:(x, y)=>pz.toImage(x, y)});

  // ------------------------------------------------------------------ rendering
  const {cal, fillCalibration, renderWalls} = window.LGAdminWallRenderer({
    $, svg, pz, hiddenTypes, getState: () => state, getRawWalls: () => rawWalls, updateWallWidth
  });

  function drawFog() {
    if (!state) return;
    const w = state.work_width, h = state.work_height;
    if (fogCanvas.width !== w || fogCanvas.height !== h) { fogCanvas.width = w; fogCanvas.height = h; }
    const ctx = fogCanvas.getContext("2d");
    ctx.globalCompositeOperation = "source-over";
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, w, h);
    if (maskImg) {
      ctx.globalCompositeOperation = "destination-out";
      ctx.drawImage(maskImg, 0, 0, w, h);
    }
    if (seenImg && !$("show-preview").checked) {
      // Labyrinth mode: areas seen before are fogged for players; tint them for the DM.
      ctx.globalCompositeOperation = "source-over";
      ctx.drawImage(seenImg, 0, 0, w, h);
    }
    fogCanvas.style.opacity = $("show-preview").checked ? 1 : $("fog-opacity").value;
  }

  async function loadMask() {
    const generation = ++maskGeneration;
    const key = stateKey(state);
    const isCurrent = () => state !== null && generation === maskGeneration && key === stateKey(state);
    try {
      if (key === maskKey) {portalCycle?.setState(state,true);return;}
      const im = new Image();
      im.src = `/api/maps/${MAP_ID}/fog.png?v=${key}`;
      const arrows = new Image();
      arrows.src = `/api/maps/${MAP_ID}/door-arrows.png?v=${key}`;
      const seen = state.labyrinth?.enabled ? new Image() : null;
      if (seen) seen.src = `/api/maps/${MAP_ID}/labyrinth.png?v=${key}`;
      await Promise.all([im.decode(), arrows.decode(), ...(seen ? [seen.decode()] : [])]);
      if (!isCurrent()) return;
      arrowHit.set(arrows, key);
      maskImg = im; maskKey = key; seenImg = seen;
      $("door-arrows").src = arrows.src;
      portalCycle?.setMask(arrows.src);
      portalCycle?.setState(state,true);
      drawFog();
      freehand?.clearPreview();
    } catch (error) {
      if (isCurrent()) loadError("Fog mask could not load: " + error.message + ". Use Reload map (top right).");
    }
  }

  function applyState(s) {
    ++stateGeneration;
    const first = state === null;
    doorTapQueue.cancel(); areaTaps.cancel();
    state = s;
    roomNotes.refresh(s);
    doubleReveal?.refresh(s);
    doubleReveal?.redraw?.();
    mapTransitions?.draw();
    portalCycle?.setState(s,false);
    syncDoorArrowControls();
    $("door-arrows").hidden = !s.door_arrows_enabled;
    const nextImageKey = `${s.image_version || s.cache_token}-${s.double_reveal_image ? `${s.walls_version}-${s.fog_version}` : "original"}`;
    if (imageKey !== nextImageKey) {imageKey = nextImageKey; img.src = `/api/maps/${MAP_ID}/${s.double_reveal_image ? "double-reveal/artwork" : "image"}?v=${encodeURIComponent(imageKey)}`;}
    loadError("");
    if (first || s.width !== pz.w || s.height !== pz.h) {
      pz.setContentSize(s.width, s.height);
      svg.setAttribute("viewBox", `0 0 ${s.width} ${s.height}`);
      pz.fit();
    }
    // keep source coordinates so alignment changes can be previewed client-side
    const c = s.calibration;
    rawWalls = s.walls.map(([a, b, d, e, k, bl]) =>
      [a / c.scale_x + c.offset_x, b / c.scale_y + c.offset_y, d / c.scale_x + c.offset_x, e / c.scale_y + c.offset_y, k, bl]);
    fillCalibration(c);
    for (const kind of typeNames) {
      const input = document.querySelector(`[data-wall-enabled="${kind}"]`);
      if (input) input.checked = !(s.disabled_wall_types || []).includes(kind);
    }
    renderWalls();
    $("wall-count").textContent = s.walls.length;
    $("wall-source").textContent = s.walls_source || (s.walls.length ? "" : "- import a Foundry wall file to enable area reveal");
    $("op-count").textContent = s.op_count;
    syncLabyrinth(s);
    partyBar?.refresh(s);
    freehand?.refresh(s);
    updateLive(s);
    drawFog();
    loadMask();
  }

  function updateLive(s) {
    const live = $("live-state");
    live.textContent = s.is_active ? "Live on viewer screen" : "Not shown";
    live.className = "pill " + (s.is_active ? "pill-live" : "");
    $("btn-show").disabled = s.is_active;
    doubleReveal?.refresh(s);
    if ($("offline-reveal-warning")) $("offline-reveal-warning").hidden = s.is_active;
    $("live-viewers").textContent = `${s.live_viewers} player screen${s.live_viewers === 1 ? "" : "s"} connected`;
  }

  // ------------------------------------------------------------------ actions
  function onTap(x, y, event) {
    if (doubleReveal?.selecting()) {
      areaTaps.cancel();doorTapQueue.cancel();
      if (state && !busy && event?.button === 0 && x>=0 && y>=0 && x<state.width && y<state.height)
        run(()=>doubleReveal.select(x,y));
      return;
    }
    if (freehand?.tap(x, y, event)) { areaTaps.cancel(); doorTapQueue.cancel(); return; }  // I22 eraser
    if (state && !busy && roomNotes.editing() && event?.button === 0) {
      areaTaps.cancel(); doorTapQueue.cancel();
      run(() => roomNotes.select(x,y,true)); return;
    }
    // Reserve Ctrl-primary in fog mode, even if no valid room is found. Never fall through.
    if (event?.button === 0 && event.ctrlKey && !roomNotes.editing()) {
      event.preventDefault?.();
      areaTaps.cancel();doorTapQueue.cancel();
      if(state && !busy && x>=0 && y>=0 && x<state.width && y<state.height)
        run(()=>doubleReveal?.quickAction(x,y));
      return;
    }
    if (partyBar?.moving() && event?.button === 0) {          // I18: the next click places the active party
      areaTaps.cancel();doorTapQueue.cancel();
      if (state && !busy && x>=0 && y>=0 && x<state.width && y<state.height) run(()=>partyBar.move(x,y));
      return;
    }
    if (state && !busy && x>=0 && y>=0 && x<state.width && y<state.height && mapTransitions?.tap(x,y,event)) {
      areaTaps.cancel();doorTapQueue.cancel();return;
    }
    if (!state || busy || maskKey !== stateKey(state) || x<0 || y<0 || x>=state.width || y>=state.height) return;
    const alpha = arrowHit.at(x,y,state,stateKey(state));
    const door = LGManagedDoorHit(state,alpha,x,y,pz.scale,$("show-walls").checked,hiddenTypes);
    if (door || alpha || event?.button !== 0) {
      areaTaps.cancel(); performMapTap(x,y,event); return;
    }
    doorTapQueue.cancel();
    const stamp = stateKey(state), selectedMode = mode();
    const cx = Number.isFinite(event.clientX) ? event.clientX : x*pz.scale;
    const cy = Number.isFinite(event.clientY) ? event.clientY : y*pz.scale;
    areaTaps.tap(cx,cy,stamp,() => {
      if (!state || busy || stamp !== stateKey(state) || mode() !== selectedMode) return;
      performMapTap(x,y,event);
    },() => {
      if (!state || busy || stamp !== stateKey(state)) return;
      const body = {x,y,cache_token:state.cache_token,walls_version:state.walls_version,fog_version:state.fog_version};
      run(async () => {
        let result;
        try {result = await LGApi.post(`/api/maps/${MAP_ID}/viewer-zoom`,body);}
        catch(error) {try {await readState();} catch(_) {} throw error;}
        if (result.reason === "not-revealed") toast("Only revealed areas can control viewer zoom.","warn");
        else if (!result.viewers) toast("No viewer screens are connected.","warn");
        else toast(`Zoom command sent to ${result.viewers} viewer screen${result.viewers===1 ? "" : "s"}.`);
      });
    });
  }

  function performMapTap(x, y, event) {
    if (!state || x < 0 || y < 0 || x > state.width || y > state.height) return;
    if (busy || maskKey !== stateKey(state)) return; // Never act on an old overlay.
    const alphaPoint = arrowHit.at(x, y, state, stateKey(state));
    const managed = LGManagedDoorHit(state, alphaPoint, x, y, pz.scale, $("show-walls").checked,hiddenTypes);
    if (managed?.blocked) return;
    if (managed && event?.button !== 2) {
      const stamp = stateKey(state);
      const body = {...managed, mode: mode(), tolerance: Math.min(500, 10/pz.scale), cache_token: state.cache_token,
        walls_version: state.walls_version, fog_version: state.fog_version};
      const act = (gesture) => {
        if (!state || busy || stamp !== stateKey(state)) return;
        run(async () => {
          let result;
          try { result = await LGApi.post(`/api/maps/${MAP_ID}/door-action`, {...body, gesture}); }
          catch (error) { try { await readState(); } catch (_) {} throw error; }
          applyState(result);
          if (result.door_action === "reveal" || result.door_action === "hide") {
            toast(result.is_active ? (result.door_action === "reveal" ? "Area revealed" : "Area hidden") : "Warning: this map is NOT shown to players. Fog action saved on this map only.", result.is_active ? "info" : "warn");
          } else if (result.door_action !== "none") toast(result.door_action === "discover" ? "Secret passage discovered; fog unchanged" : result.door_action === "lock" ? "Passage locked" : "Passage unlocked; fog unchanged");
        });
      };
      doorTapQueue.tap(`${managed.hit}:${managed.wall_id}:${managed.side ?? -1}`, stamp, () => act("single"), () => act("double"));
      return;
    }
    if (managed && (managed.side >= 0 || ["locked_door","secret"].includes(managed.kind))) return;
    doorTapQueue.cancel();
    const arrow = event?.button !== 2 ? alphaPoint : null;
    const selectedMode = mode();
    const m = arrow ? "reveal" : (event?.button === 2 ? (selectedMode === "reveal" ? "hide" : "reveal") : selectedMode);
    const path = arrow ? "door-arrows/reveal" : m;
    const body = arrow ? {...arrow, cache_token: state.cache_token,
      walls_version: state.walls_version, fog_version: state.fog_version} : {x, y};
    run(async () => {
      let res;
      try { res = await LGApi.post(`/api/maps/${MAP_ID}/${path}`, body); }
      catch (error) {
        if (arrow) {
          // Never fall through into a normal hide/reveal on a stale arrow click.
          try { await readState(); } catch (_) {}
        }
        throw error;
      }
      applyState(res);
      await roomNotes.select(x,y);
      if (res.changed === false) {toast("Room selected; fog unchanged"); return;}
      const pct = (res.area_fraction * 100).toFixed(1);
      if (m === "reveal" && !res.is_active) {
        toast("Warning: this map is NOT shown to players. The reveal was saved on this map only." +
          (res.leak_warning ? " The revealed area may also have a wall gap." : ""), "warn", 7000);
      } else if (res.leak_warning) {
        toast(`That area covers ${pct}% of the map - the walls may have a gap. Ctrl+Z to undo.`, "warn", 7000);
      } else if (!state.walls.length) {
        toast("No walls imported: the whole map counts as one area.", "warn");
      } else {
        toast(`${m === "reveal" ? "Revealed" : "Hidden"} area (${pct}% of map)`);
      }
    });
  }

  const simple = (path, msg) => run(async () => {
    // I18: Reveal all and Reset act on the active party unless "every party" is ticked.
    const scope = path !== "undo" && partyBar?.scope() === "all" ? "?scope=all" : "";
    const result = await LGApi.post(`/api/maps/${MAP_ID}/${path}${scope}`); applyState(result);
    if (path === "reveal-all" && !result.is_active) toast("Warning: this map is NOT shown to players. Reveal all was saved on this map only.", "warn", 7000);
    else toast(msg);
  });

  // ------------------------------------------------------------------ labyrinth mode (I16)
  function labyrinthStatus(lab) {
    if (!lab?.enabled) return "Off: every revealed area stays uncovered.";
    const st = lab.state || {};
    if (st.all_revealed) return `Everything revealed; the next reveal keeps the last ${lab.size} areas.`;
    return `${st.visible ?? 0} of ${lab.size} areas uncovered · ${st.previously_seen ?? 0} seen before (tinted on your map: purple, or while split each party's colour)`;
  }
  function askDimmed(count) {
    const dialog = $("labyrinth-off-dialog");
    $("labyrinth-off-text").textContent = `Turn labyrinth mode off? The players see ${count} area${count === 1 ? "" : "s"} dimmed. `
      + "Should those be hidden, or revealed like the areas that are uncovered now?";
    return new Promise((resolve) => {
      dialog.addEventListener("close", () => resolve(dialog.returnValue || "cancel"), {once: true});
      dialog.returnValue = "";
      dialog.showModal();
    });
  }
  function syncLabyrinth(s) {
    const lab = s.labyrinth;
    if (!lab || !$("labyrinth-enabled")) return;
    if (!$("labyrinth-controls").dataset.dirty) {
      $("labyrinth-enabled").checked = lab.enabled;
      $("labyrinth-size").value = lab.size;
      $("labyrinth-explored").checked = lab.explored;
    }
    $("labyrinth-status").textContent = labyrinthStatus(lab);
  }
  if ($("labyrinth-controls")) {
    $("labyrinth-controls").addEventListener("input", () => { $("labyrinth-controls").dataset.dirty = "1"; });
    $("labyrinth-save").onclick = async () => {
      const enabled = $("labyrinth-enabled").checked, size = Number($("labyrinth-size").value);
      if (!Number.isInteger(size) || size < 1 || size > 99) { toast("Choose between 1 and 99 areas.", "error"); return; }
      const lab = state?.labyrinth, was = !!lab?.enabled;
      let seen = "hide";
      if (was && !enabled) {
        const dimmed = lab.explored ? (lab.state?.previously_seen || 0) : 0;
        if (dimmed) {
          // The players see these areas dimmed: let the DM decide what happens to them.
          seen = await askDimmed(dimmed);
          if (seen === "cancel") return;
        } else if (!confirm("Turn labyrinth mode off? The map stays as it is now: only the currently uncovered areas remain uncovered.")) return;
      }
      run(async () => {
        const result = await LGApi.post(`/api/maps/${MAP_ID}/labyrinth`, {enabled, size, explored: $("labyrinth-explored").checked, seen});
        delete $("labyrinth-controls").dataset.dirty;
        applyState(result);
        const reverted = result.reverted_rooms ? ` ${result.reverted_rooms} room${result.reverted_rooms === 1 ? "" : "s"} returned to the initial look.` : "";
        toast((enabled ? `Labyrinth mode: the last ${size} areas stay uncovered.`
          : seen === "reveal" ? "Labyrinth mode off; the areas seen before are uncovered too."
          : "Labyrinth mode off; the map stays as it is.") + reverted);
      });
    };
  }

  $("btn-undo").onclick = () => simple("undo", "Undone");
  $("btn-reveal-all").onclick = () => simple("reveal-all", "Whole map revealed");
  $("btn-reset").onclick = () => { if (confirm("Cover the whole map in fog again?")) simple("reset", "Fog reset"); };

  async function setActive(mapId) {
    return await run(async () => {
      const name = mapId === MAP_ID && state ? state.name :
        ($("map-switch").selectedOptions[0]?.textContent || "this map");
      const fogAction = mapId === null ? null : await window.LGChooseFog(name, mapId);
      if (mapId !== null && !fogAction) return false;
      await LGApi.post(`/api/campaigns/${CAMPAIGN_ID}/active`, {map_id: mapId, fog_action: fogAction});
      if (mapId === MAP_ID || mapId === null) await readState();
      toast(mapId ? "Now showing this map to players" : "Viewer screen blanked");
      return true;
    });
  }
  $("btn-show").onclick = () => setActive(MAP_ID);
  $("btn-blank").onclick = () => setActive(null);

  function syncDoorArrowControls() {
    $("door-arrow-color").value = state.door_arrow_color;
    $("locked-door-arrow-color").value = state.locked_door_arrow_color;
    $("locked-door-arrow-color").disabled = busy || !(state.door_arrows_enabled || state.viewer_door_arrows_enabled || state.viewer_portal_arrows_enabled || state.viewer_secret_arrows_enabled);
    $("door-arrows-enabled").checked = state.door_arrows_enabled;
    $("door-arrow-color").disabled = busy || !(state.door_arrows_enabled || state.viewer_door_arrows_enabled || state.viewer_portal_arrows_enabled || state.viewer_secret_arrows_enabled);
    $("door-arrows-enabled").disabled = busy;
    $("viewer-door-arrows-enabled").checked = state.viewer_door_arrows_enabled;
    $("viewer-door-arrows-enabled").disabled = busy;
    $("viewer-arrow-exceptions").hidden = !!state.viewer_door_arrows_enabled;
    for (const category of ["portal", "secret"]) {
      const control = $(`viewer-${category}-arrows-enabled`);
      control.checked = !!state[`viewer_${category}_arrows_enabled`];
      control.disabled = busy;
    }
  }
  async function saveDoorArrows(change) {
    if (busy || !state) { if (state) syncDoorArrowControls(); return; }
    await run(async () => {
      syncDoorArrowControls();
      applyState(await LGApi.post(`/api/maps/${MAP_ID}/door-arrows`, change));
    });
    syncDoorArrowControls();
  }
  $("locked-door-arrow-color").onchange = () => saveDoorArrows({locked_color: $("locked-door-arrow-color").value});
  $("door-arrow-color").onchange = () => saveDoorArrows({color: $("door-arrow-color").value});
  $("door-arrows-enabled").onchange = () => saveDoorArrows({admin_enabled: $("door-arrows-enabled").checked});
  $("viewer-door-arrows-enabled").onchange = () => saveDoorArrows({viewer_enabled: $("viewer-door-arrows-enabled").checked});
  $("viewer-portal-arrows-enabled").onchange = () => saveDoorArrows({viewer_portal_enabled: $("viewer-portal-arrows-enabled").checked});
  $("viewer-secret-arrows-enabled").onchange = () => saveDoorArrows({viewer_secret_enabled: $("viewer-secret-arrows-enabled").checked});
  vp.addEventListener("pointermove", (event) => {
    const point = pz.toImage(event.clientX, event.clientY);
    const hit = state && !busy && !pz.pointers.size && arrowHit.at(point.x, point.y, state, stateKey(state));
    vp.style.cursor = hit ? "pointer" : "";
  });
  vp.addEventListener("wheel", () => {doorTapQueue.cancel(); areaTaps.cancel();}, {passive:true});
  vp.addEventListener("pointerdown", event => {if (pz.spaceDown || pz.pointers.size>1 || event.button!==0) areaTaps.cancel();});
  vp.addEventListener("pointercancel", () => areaTaps.cancel());
  vp.addEventListener("dblclick", event => event.preventDefault());
  window.addEventListener("keydown", () => areaTaps.cancel());
  window.addEventListener("resize", () => areaTaps.cancel());
  document.querySelectorAll('input[name="mode"]').forEach(input => input.addEventListener("change",() => areaTaps.cancel()));
  $("viewer-portal-arrows-enabled").onchange = () => saveDoorArrows({viewer_portal_enabled: $("viewer-portal-arrows-enabled").checked});
  $("viewer-secret-arrows-enabled").onchange = () => saveDoorArrows({viewer_secret_enabled: $("viewer-secret-arrows-enabled").checked});
  vp.addEventListener("pointermove", () => {if (pz.moved && pz.pointers.size) {doorTapQueue.cancel(); areaTaps.cancel();}});
  window.addEventListener("blur", () => {doorTapQueue.cancel(); areaTaps.cancel();});
  vp.addEventListener("pointerleave", () => {vp.style.cursor = "";});
  $("fog-opacity").oninput = drawFog;
  $("show-preview").onchange = drawFog;
  $("show-walls").onchange = (e) => (svg.style.display = e.target.checked ? "" : "none");
  $("map-switch").onchange = async (e) => {
    const target = Number(e.target.value);
    if (await setActive(target)) location.href = `/maps/${target}`;
    else e.target.value = String(MAP_ID);
  };
  $("zoom-in").onclick = () => pz.zoomCenter(1.25);
  $("zoom-out").onclick = () => pz.zoomCenter(0.8);
  $("zoom-fit").onclick = () => pz.fit();

  // ------------------------------------------------------------------ alignment
  ["cal-ox", "cal-oy", "cal-sx", "cal-sy", "cal-doors"].forEach((id) => $(id).addEventListener("input", renderWalls));
  document.querySelectorAll("[data-nudge]").forEach((b) => b.addEventListener("click", (e) => {
    const [dx, dy] = b.dataset.nudge.split(",").map(Number);
    const step = e.shiftKey ? 10 : 1;           // image pixels
    const c = cal();
    $("cal-ox").value = +(c.offset_x - (dx * step) / c.scale_x).toFixed(4);
    $("cal-oy").value = +(c.offset_y - (dy * step) / c.scale_y).toFixed(4);
    renderWalls();
  }));
  $("btn-cal-save").onclick = () => run(async () => {
    applyState(await LGApi.post(`/api/maps/${MAP_ID}/calibration`, cal()));
    toast("Alignment applied - areas recalculated");
  });

  // ------------------------------------------------------------------ keyboard
  window.addEventListener("keydown", (e) => {
    if (/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) return;
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); $("btn-undo").click(); return; }
    if (!e.ctrlKey && !e.metaKey && !e.altKey && partyBar?.key(e.key.toLowerCase())) return;
    switch (e.key.toLowerCase()) {
      case "r": doubleReveal?.leaveSelection(); document.querySelector('input[name="mode"][value="reveal"]').checked = true; break;
      case "h": doubleReveal?.leaveSelection(); document.querySelector('input[name="mode"][value="hide"]').checked = true; break;
      case "f": pz.fit(); break;
      case "+": case "=": pz.zoomCenter(1.25); break;
      case "-": pz.zoomCenter(0.8); break;
    }
  });

  // ------------------------------------------------------------------ boot
  let startupRefreshScheduled = false;
  function refreshAfterArtwork() {
    if (busy) {setTimeout(refreshAfterArtwork, 50); return;}
    run(reloadMap);
  }
  img.onload = () => {
    if (!state) {pz.setContentSize(img.naturalWidth, img.naturalHeight); svg.setAttribute("viewBox", `0 0 ${img.naturalWidth} ${img.naturalHeight}`);}
    if (!state) pz.fit();
    if (!startupRefreshScheduled) {
      startupRefreshScheduled = true;
      setTimeout(refreshAfterArtwork, 0);
    }
  };
  img.onerror = () => loadError("Map artwork could not load. Check the image file/server log and use Reload map (top right).");
  // Load artwork independently: a failed metadata request must not leave an empty viewport.
  img.src = `/api/maps/${MAP_ID}/image?boot=${Date.now()}`;
  async function readState(poll = false) {
    const generation = ++stateGeneration;
    const s = await LGApi.get(`/api/maps/${MAP_ID}`);
    if (generation !== stateGeneration) return;
    // A response cut off (as when the page is left mid-request) reads as no data: a failed load.
    if (!s || typeof s !== "object") throw new Error("the map state could not be read");
    if (!poll || !state || ["cache_token", "fog_version", "walls_version", "room_notes_version", "door_arrows_enabled",
      "viewer_door_arrows_enabled", "viewer_portal_arrows_enabled", "viewer_secret_arrows_enabled"]
      .some(key => s[key] !== state[key])) applyState(s);
    else {
      updateLive(s);
      // The component's stamp suppresses completed work but permits failed/deferred retries.
      roomNotes.refresh(s);
    }
  }
  async function reloadMap() {
    try {await readState();}
    catch (error) {loadError("Map state/walls could not load: " + error.message + ". Use Reload map (top right)."); throw error;}
  }
  if ($("retry-map-load")) $("retry-map-load").onclick = () => run(async () => {
    imageKey = ""; await reloadMap();
  });
  for (const input of document.querySelectorAll("[data-wall-show]")) {
    input.checked = !hiddenTypes.has(input.dataset.wallShow);
    input.onchange = () => {
      const kind = input.dataset.wallShow;
      if (input.checked) hiddenTypes.delete(kind); else hiddenTypes.add(kind);
      try {localStorage.setItem(visibilityKey, JSON.stringify([...hiddenTypes]));} catch (_) {}
      renderWalls();
    };
  }
  $("apply-wall-types").onclick = () => run(async () => {
    const disabled = [...document.querySelectorAll("[data-wall-enabled]")].filter(el => !el.checked).map(el => el.dataset.wallEnabled);
    applyState(await LGApi.post(`/api/maps/${MAP_ID}/wall-types`, {disabled_wall_types: disabled}));
    toast("Wall types applied; areas recalculated");
  });
  run(reloadMap);
  setInterval(() => busy ? undefined : readState(true).catch(() => {}), 15000);
})();
