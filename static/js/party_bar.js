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

    function fillPlayers() {
      const party = active(), box = $("party-players");
      if (!party || root.dataset.playersDirty) return;
      const others = Object.fromEntries((data.list || []).map((p) => [p.party, p.name]));
      box.replaceChildren(...data.players.map((player) => {
        const row = document.createElement("div");
        row.className = "party-player";
        const label = document.createElement("label");
        label.className = "check wrap-check";
        const input = document.createElement("input");
        input.type = "checkbox"; input.value = player.id; input.className = "party-member";
        input.checked = player.party === party.party;
        const text = document.createElement("span");
        text.textContent = player.name + (player.party && player.party !== party.party ? ` (now ${others[player.party]})` : "");
        label.append(input, " ", text);
        // I18 step 3: a scribe keeps notes for the party (its dimmed areas in labyrinth mode).
        const scribeLabel = document.createElement("label");
        scribeLabel.className = "check party-scribe";
        const scribe = document.createElement("input");
        scribe.type = "checkbox"; scribe.value = player.id; scribe.className = "party-scribe-box";
        scribe.checked = input.checked && player.scribe; scribe.disabled = !input.checked;
        input.addEventListener("change", () => { scribe.disabled = !input.checked; if (!input.checked) scribe.checked = false; });
        scribeLabel.append(scribe, " Scribe");
        row.append(label, scribeLabel);
        return row;
      }));
      $("party-no-players").hidden = data.players.length > 0;
      $("party-members-save").hidden = !data.players.length;
    }

    function fillSettings() {
      fillPlayers();
      const party = active();
      if (!party || root.dataset.dirty) return;
      $("party-name").value = party.name;
      $("party-size").value = party.labyrinth_size ?? "";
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
        button.innerHTML = `<span class="party-swatch" aria-hidden="true">${party.slot}</span><span></span><span class="party-map small muted"></span>`;
        button.children[1].textContent = party.name;
        // I18 step 2: each party has its own map; name it when it is not this one.
        if (party.map_id !== mapId) button.lastChild.textContent = party.map_name ? `on ${party.map_name}` : "no map";
        button.onclick = () => select(party.party);
        list.append(button);
      }
      const count = data?.list.length || 0;
      $("party-split").disabled = count >= 3;
      $("party-split").textContent = count ? "Split off a party" : "Split the party";
      for (const id of ["party-merge", "party-move", "party-scope-row", "party-settings"]) $(id).hidden = !count;
      $("party-shared-row").hidden = count < 2;
      $("party-shared-blank").checked = !!data?.shared_blank;
      $("party-merge").disabled = count < 2;
      const merge = $("party-merge-into");
      merge.replaceChildren(...(data?.list || []).filter((p) => p.party !== data.active).map((p) => new Option(p.name, p.party)));
      if (!data) setMoving(false);
      fillSettings();
      describe();
      redraw();
    }

    // The DM goes along to the active party's map (the shared screen shows it too).
    function follow(state) {
      const now = state.parties?.list.find((p) => p.party === state.parties.active);
      if (!now?.map_id || now.map_id === mapId) return false;
      window.LGSidebarSections?.keepOpen();          // the Fog panel stays open on the other map
      location.assign(`/maps/${now.map_id}`);
      return true;
    }

    async function select(party) {
      if (!data || party === data.active) return;
      await run(async () => {
        delete root.dataset.dirty; delete root.dataset.playersDirty;
        const state = await post("/active", {party});
        if (follow(state)) return;
        const now = state.parties?.list.find((p) => p.party === state.parties.active);
        apply(state);
        toast(`${active()?.name} is the active party` + (now && !now.map_id ? " (no map: blank screen)" : ""));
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
      run(async () => {
        const state = await post("/merge", {party: data.active, into});
        if (follow(state)) return;                     // the remaining party is on another map
        apply(state); toast("Parties merged");
      });
    };
    $("party-move").onclick = () => setMoving(!moving);
    root.addEventListener("input", (e) => {
      if (e.target.closest("#party-players")) root.dataset.playersDirty = "1";
      else if (e.target.closest("#party-settings")) root.dataset.dirty = "1";
    });
    $("party-members-save").onclick = () => run(async () => {
      const ids = (selector) => [...$("party-players").querySelectorAll(selector)].map((input) => Number(input.value));
      delete root.dataset.playersDirty;
      apply(await post(`/${data.active}/members`, {user_ids: ids(".party-member:checked"),
                                                  scribe_ids: ids(".party-scribe-box:checked")}));
      toast("Players saved: they see this party's screen");
    });
    $("party-shared-blank").onchange = (e) => {
      const blank = e.target.checked;
      run(async () => {
        apply(await post("/shared", {blank}));
        toast(blank ? "Shared screen shows only the background" : "Shared screen shows the active party");
      });
    };
    $("party-save").onclick = () => run(async () => {
      const size = $("party-size").value.trim();
      delete root.dataset.dirty;
      apply(await post(`/${data.active}`, {name: $("party-name").value.trim(), labyrinth_size: size ? Number(size) : null}));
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
