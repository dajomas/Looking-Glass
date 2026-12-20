/* Split party (I18): the DM's party bar in the fog panel and the party markers on the map.
   Markers are DM-only decorations: never mounted in the viewer or used for hit testing. */
(function () {
  "use strict";
  window.LGPartyBar = function ({mapId, run, apply, toast, scale}) {
    const $ = (id) => document.getElementById(id);
    const root = $("party-bar");
    if (!root) return null;
    const list = $("party-list"), layer = $("party-markers"), status = $("party-status");
    let data = null, moving = false;

    const post = (path, body = {}) => LGApi.post(`/api/maps/${mapId}/parties${path}`, body);
    const active = () => data?.list.find((p) => p.party === data.active) || null;

    function setMoving(on) {
      moving = on && !!data;
      $("party-move").setAttribute("aria-pressed", String(moving));
      root.classList.toggle("moving", moving);
      if (moving) status.textContent = `Click the area where ${active()?.name || "the party"} is now.`;
      else describe();
    }

    function describe() {
      if (!data) { status.textContent = "Everyone is together. Split the party when it goes separate ways."; return; }
      const here = data.list.filter((p) => p.location).length;
      status.textContent = `Fog actions apply to ${active()?.name}. The shared screen shows its fog. `
        + (here ? "Circles: where each party is on this map." : "No party has been on this map yet.");
    }

    function fillSettings() {
      const party = active();
      if (!party || root.dataset.dirty) return;
      $("party-name").value = party.name;
      $("party-size").value = party.labyrinth_size ?? "";
      $("party-explored").value = party.labyrinth_explored === null ? "" : String(party.labyrinth_explored);
    }

    function redraw() {
      if (!layer) return;
      layer.replaceChildren();
      layer.hidden = !data;
      if (!data) return;
      layer.style.setProperty("--party-marker-scale", String(1 / Math.max(.001, scale())));
      for (const party of data.list) {
        if (!party.location) continue;
        const marker = document.createElement("span");
        marker.className = "party-marker" + (party.party === data.active ? " party-marker-active" : "");
        marker.style.left = `${party.location[0]}px`; marker.style.top = `${party.location[1]}px`;
        marker.style.background = party.colour;
        marker.textContent = String(party.slot);
        marker.title = party.name;
        layer.append(marker);
      }
    }

    function refresh(state) {
      data = state.parties || null;
      root.classList.toggle("is-split", !!data);
      list.replaceChildren();
      for (const party of data?.list || []) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "party-chip";
        button.style.setProperty("--party-colour", party.colour);
        button.setAttribute("role", "radio");
        button.setAttribute("aria-checked", String(party.party === data.active));
        button.title = `Key ${party.slot}`;
        button.innerHTML = `<span class="party-swatch" aria-hidden="true">${party.slot}</span><span></span>`;
        button.lastChild.textContent = party.name;
        button.onclick = () => select(party.party);
        list.append(button);
      }
      const count = data?.list.length || 0;
      $("party-split").disabled = count >= 3;
      $("party-split").textContent = count ? "Split off a party" : "Split the party";
      for (const id of ["party-merge", "party-move", "party-scope-row", "party-settings"]) $(id).hidden = !count;
      $("party-merge").disabled = count < 2;
      const merge = $("party-merge-into");
      merge.replaceChildren(...(data?.list || []).filter((p) => p.party !== data.active).map((p) => new Option(p.name, p.party)));
      if (!data) setMoving(false);
      fillSettings();
      describe();
      redraw();
    }

    async function select(party) {
      if (!data || party === data.active) return;
      await run(async () => {
        delete root.dataset.dirty;
        apply(await post("/active", {party}));
        toast(`${active()?.name} is the active party`);
      });
    }

    $("party-split").onclick = () => run(async () => {
      const name = $("party-new-name").value.trim();
      apply(await post("/split", name ? {name} : {}));
      $("party-new-name").value = "";
      toast("Party split: the new party knows everything so far");
    });
    $("party-merge").onclick = () => {
      const into = Number($("party-merge-into").value);
      const target = data?.list.find((p) => p.party === into);
      if (!target || !confirm(`${active()?.name} joins ${target.name}? ${target.name} then knows everything both saw.`)) return;
      run(async () => { apply(await post("/merge", {party: data.active, into})); toast("Parties merged"); });
    };
    $("party-move").onclick = () => setMoving(!moving);
    root.addEventListener("input", (e) => { if (e.target.closest("#party-settings")) root.dataset.dirty = "1"; });
    $("party-save").onclick = () => run(async () => {
      const size = $("party-size").value.trim(), explored = $("party-explored").value;
      delete root.dataset.dirty;
      apply(await post(`/${data.active}`, {name: $("party-name").value.trim(),
        labyrinth_size: size ? Number(size) : null, labyrinth_explored: explored === "" ? null : explored === "true"}));
      toast("Party settings saved");
    });

    return {
      refresh, redraw,
      scope: () => (data && $("party-scope-all").checked ? "all" : "party"),
      moving: () => moving,
      move: async (x, y) => {
        setMoving(false);
        apply(await post(`/${data.active}/move`, {x, y}));
        toast(`${active()?.name} moved`);
      },
      key(key) {
        if (key === "escape" && moving) { setMoving(false); return true; }
        const party = data?.list.find((p) => String(p.slot) === key);
        if (party) { select(party.party); return true; }
        return false;
      },
    };
  };
})();
