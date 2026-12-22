// I22: free-hand fog areas. While the Eraser menu is open, dragging in a free-hand area rubs
// the fog away (or paints it back); a click dabs once. "Mark areas" turns areas into free-hand
// areas and back. Strokes are saved on release; with Ctrl held they are sent while drawing.
(function () {
  "use strict";
  const STORE = "lg:eraser";
  const LIVE_MS = 300;

  window.LGFreehandFog = function (opts) {
    const {mapId, run, apply, toast, getState, isBusy, scope} = opts;
    const $ = (id) => document.getElementById(id);
    const panel = $("eraser-panel"), overlay = $("freehand-overlay"), preview = $("freehand-preview");
    const cursor = $("freehand-cursor"), markButton = $("freehand-mark"), size = $("eraser-size");
    if (!panel || !overlay || !preview) return null;
    let marking = false, hit = null, clip = null, hitKey = "", overlayKey = "", drawing = null;
    let inArea = null;   // whether a party on this map is in a free-hand area (null: not known yet)

    // ------------------------------------------------------------ settings
    const radio = (name) => document.querySelector(`input[name="${name}"]:checked`)?.value;
    function restore() {
      let saved = {};
      try { saved = JSON.parse(localStorage.getItem(STORE) || "{}"); } catch (_) {}
      for (const [name, value] of [["eraser-brush", saved.brush], ["eraser-shape", saved.shape]]) {
        const input = document.querySelector(`input[name="${name}"][value="${value}"]`);
        if (input) input.checked = true;
      }
      if (Number.isFinite(saved.size)) size.value = String(saved.size);
      showSize();
    }
    function save() {
      try { localStorage.setItem(STORE, JSON.stringify({brush: brush(), shape: shape(), size: diameter()})); } catch (_) {}
    }
    const brush = () => radio("eraser-brush") || "erase";
    const shape = () => radio("eraser-shape") || "circle";
    const diameter = () => Math.max(4, Math.min(400, Number(size.value) || 60));
    function showSize() { $("eraser-size-value").textContent = `${diameter()} px`; placeCursor(); }
    for (const input of panel.querySelectorAll('input[name="eraser-brush"], input[name="eraser-shape"]'))
      input.addEventListener("change", () => { save(); placeCursor(); });
    size.addEventListener("input", () => { showSize(); save(); });

    // ------------------------------------------------------------ state
    const active = () => panel.open;
    function syncMark() {
      markButton.setAttribute("aria-pressed", String(marking));
      markButton.textContent = marking ? "Done marking" : "Mark areas";
      $("freehand-mark-hint").textContent = marking
        ? "Click an area on the map to make it a free-hand area, or click a free-hand area to make it normal again."
        : "Hatched areas use the eraser. Mark areas to change which.";
      panel.classList.toggle("marking", marking);
    }
    markButton.addEventListener("click", () => { marking = !marking; syncMark(); });
    panel.addEventListener("toggle", () => {
      if (!panel.open && marking) { marking = false; syncMark(); }
      showOverlay();
      if (!panel.open) { cursor.hidden = true; }
    });

    function showOverlay() {
      const s = getState();
      overlay.hidden = !(active() && s && (s.freehand || []).length);
    }
    function refresh(s) {
      const key = (s.freehand || []).length ? `${s.cache_token}-${s.walls_version}-${s.fog_version}` : "";
      if (key !== overlayKey) {
        overlayKey = key;
        if (!key) { overlay.removeAttribute("src"); hit = clip = null; hitKey = ""; }
        else {
          const im = new Image();
          im.onload = () => {
            if (overlayKey !== key) return;
            const c = document.createElement("canvas");
            c.width = im.naturalWidth; c.height = im.naturalHeight;
            const cx = c.getContext("2d", {willReadFrequently: true});
            cx.drawImage(im, 0, 0);
            hit = cx.getImageData(0, 0, c.width, c.height); hitKey = key;
            // An opaque copy of the areas: the preview is clipped to them, like the saved stroke.
            const solid = new ImageData(new Uint8ClampedArray(hit.data), hit.width, hit.height);
            for (let i = 3; i < solid.data.length; i += 4) solid.data[i] = solid.data[i] ? 255 : 0;
            clip = document.createElement("canvas");
            clip.width = hit.width; clip.height = hit.height;
            clip.getContext("2d").putImageData(solid, 0, 0);
          };
          im.src = overlay.src = `/api/maps/${mapId}/freehand.png?v=${key}`;
        }
      }
      showOverlay();
      // The menu opens when a party enters a free-hand area and closes when all have left.
      const fs = s.freehand_state || {active: null, any: false};
      if (inArea !== null && fs.any !== inArea) {
        if (fs.any && !panel.open) panel.open = true;
        else if (!fs.any && panel.open && !marking) panel.open = false;
      }
      inArea = Boolean(fs.any);
      for (const [id, verb] of [["freehand-uncover", "Uncover"], ["freehand-cover-here", "Cover"]]) {
        const button = $(id);
        button.disabled = !fs.active;
        button.title = fs.active ? `${verb} the whole free-hand area the active party is in`
          : "The active party is not in a free-hand area";
      }
    }
    // Whether the map point is in a free-hand area (read from the overlay's alpha).
    function inside(x, y) {
      const s = getState();
      if (!s || !hit || hitKey !== overlayKey || x < 0 || y < 0 || x >= s.width || y >= s.height) return false;
      const px = Math.min(hit.width - 1, Math.floor(x * hit.width / s.width));
      const py = Math.min(hit.height - 1, Math.floor(y * hit.height / s.height));
      return hit.data[(py * hit.width + px) * 4 + 3] > 0;
    }

    // ------------------------------------------------------------ preview
    function sizeCanvas() {
      const s = getState();
      if (!s) return null;
      if (preview.width !== s.work_width || preview.height !== s.work_height) {
        preview.width = s.work_width; preview.height = s.work_height;
      }
      return preview.getContext("2d");
    }
    function clearPreview() {
      if (drawing) return;
      const cx = sizeCanvas();
      if (cx) cx.clearRect(0, 0, preview.width, preview.height);
    }
    function dab(cx, s, op, x, y) {
      const k = s.work_scale, r = diameter() / 2 * k;
      cx.fillStyle = op === "erase" ? "#fff" : "#000";   // the canvas itself is half transparent
      cx.beginPath();
      if (shape() === "square") cx.rect(x * k - r, y * k - r, 2 * r, 2 * r);
      else cx.arc(x * k, y * k, r, 0, Math.PI * 2);
      cx.fill();
    }
    function previewSegment(op, from, to) {
      const s = getState(), cx = sizeCanvas();
      if (!s || !cx) return;
      const step = Math.max(1, diameter() / 4);
      const n = from ? Math.max(1, Math.ceil(Math.hypot(to[0] - from[0], to[1] - from[1]) / step)) : 1;
      for (let i = from ? 1 : 0; i <= n; i++) {
        const t = from ? i / n : 1;
        dab(cx, s, op, from ? from[0] + (to[0] - from[0]) * t : to[0], from ? from[1] + (to[1] - from[1]) * t : to[1]);
      }
      if (clip) {
        cx.globalCompositeOperation = "destination-in";
        cx.drawImage(clip, 0, 0, preview.width, preview.height);
        cx.globalCompositeOperation = "source-over";
      }
    }

    function placeCursor(x, y) {
      if (x !== undefined) { cursor.dataset.x = x; cursor.dataset.y = y; }
      const cx = Number(cursor.dataset.x), cy = Number(cursor.dataset.y);
      const show = active() && !marking && Number.isFinite(cx) && inside(cx, cy);
      cursor.hidden = !show;
      if (!show) return;
      const d = diameter();
      cursor.className = `freehand-cursor ${shape()}`;
      Object.assign(cursor.style, {left: `${cx - d / 2}px`, top: `${cy - d / 2}px`, width: `${d}px`, height: `${d}px`});
    }

    // ------------------------------------------------------------ saving
    async function send(body) {
      return LGApi.post(`/api/maps/${mapId}/strokes`, {...body, scope: scope()});
    }
    function finish(result) {
      apply(result);
      if (!result.is_active) toast("Warning: this map is NOT shown to players. The stroke was saved on this map only.", "warn", 6000);
    }

    // A press in a free-hand area claims the drag (see PanZoom.onDragStart).
    function dragStart(x, y, e) {
      if (!active() || marking || isBusy() || drawing || (e.button !== 0 && e.button !== 2) || !inside(x, y)) return null;
      const chosen = brush(), op = e.button === 0 ? chosen : (chosen === "erase" ? "paint" : "erase");
      const live = e.ctrlKey || e.metaKey;
      const stroke = {op, shape: shape(), size: diameter(), points: [[round(x), round(y)]]};
      let last = stroke.points[0], strokeId = null, chain = Promise.resolve(), timer = null, failed = false;
      const push = (done) => {
        chain = chain.then(async () => {
          if (failed) return;
          try {
            const result = await send({...stroke, points: stroke.points.slice(), stroke_id: strokeId, done});
            strokeId = result.stroke_id;
            if (done) finish(result);
          } catch (error) {
            failed = true; toast(error.message, "error", 4000);
            try { await opts.reload(); } catch (_) {}
          }
        });
        return chain;
      };
      const schedule = () => {
        if (!live || timer) return;
        timer = setTimeout(() => { timer = null; push(false); }, LIVE_MS);
      };
      const add = (px, py) => {
        const s = getState();
        if (!s) return;
        px = Math.max(0, Math.min(s.width - 0.1, px)); py = Math.max(0, Math.min(s.height - 0.1, py));
        if (Math.hypot(px - last[0], py - last[1]) < Math.max(1, stroke.size / 4) || stroke.points.length >= 5000) return;
        const point = [round(px), round(py)];
        previewSegment(op, last, point);
        stroke.points.push(point); last = point;
        schedule();
      };
      const stop = async () => {
        clearTimeout(timer); timer = null;
        await push(true);
        drawing = null;
        if (failed) clearPreview();
      };
      return {
        move(px, py) {
          if (!drawing) { drawing = stroke; previewSegment(op, null, stroke.points[0]); }
          add(px, py); placeCursor(px, py);
        },
        end(px, py) { add(px, py); stop(); },
        cancel() { if (drawing === stroke) stop(); },
      };
    }

    // A click: mark/unmark an area, or one dab of the eraser. Returns true when handled.
    function tap(x, y, e) {
      if (!active()) return false;
      const s = getState();
      if (!s || x < 0 || y < 0 || x >= s.width || y >= s.height) return false;
      if (marking) {
        if (e?.button !== 0) return true;
        run(async () => {
          const result = await LGApi.post(`/api/maps/${mapId}/freehand-areas/toggle`, {x, y});
          apply(result);
          toast(result.marked ? "Free-hand area: drag in it to clear the fog." : "Ordinary area again: one click uncovers it.");
        });
        return true;
      }
      if (!inside(x, y) || (e?.button !== 0 && e?.button !== 2) || isBusy() || drawing) return false;
      const chosen = brush(), op = e.button === 0 ? chosen : (chosen === "erase" ? "paint" : "erase");
      previewSegment(op, null, [x, y]);
      run(async () => {
        try { finish(await send({op, shape: shape(), size: diameter(), points: [[round(x), round(y)]]})); }
        catch (error) { clearPreview(); throw error; }
      });
      return true;
    }

    // The whole area the active party is in: uncovered, or covered again (one Undo step).
    const wholeArea = (op, message) => () => {
      const point = getState()?.freehand_state?.active;
      if (!point) return;
      run(async () => { finish(await send({op, shape: "area", size: 4, points: [point]})); toast(message); });
    };
    $("freehand-uncover").addEventListener("click", wholeArea("erase", "Free-hand area uncovered. Undo covers it again."));
    $("freehand-cover-here").addEventListener("click", wholeArea("paint", "Free-hand area covered again. Undo uncovers it."));
    $("freehand-cover").addEventListener("click", () => {
      const s = getState();
      if (!s || !(s.freehand || []).length) { toast("There are no free-hand areas on this map.", "warn"); return; }
      run(async () => {
        finish(await send({op: "paint", shape: "all", size: 4, points: [[0, 0]]}));
        toast("Free-hand areas covered again. Undo brings the fog back as it was.");
      });
    });

    // The eraser outline follows the mouse over free-hand areas.
    opts.viewport?.addEventListener("pointermove", (e) => {
      if (!active() || e.pointerType === "touch") return;
      const pt = opts.toImage(e.clientX, e.clientY);
      placeCursor(pt.x, pt.y);
    });

    const round = (v) => Math.round(v * 10) / 10;
    restore(); syncMark();
    return {refresh, dragStart, tap, clearPreview, active, drawing: () => Boolean(drawing)};
  };
})();
