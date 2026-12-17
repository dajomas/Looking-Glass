// "List rooms" modal (named rooms + battle setup status) and the Markdown export link.
window.LGRoomOverview = class {
  constructor(mapId) {
    this.mapId = mapId; this.generation = 0;
    this.$ = (id) => document.getElementById(id);
    this.dialog = this.$("room-list-dialog");
    this.$("room-export").href = `/api/maps/${mapId}/room-export.md`;
    // I10: with monster tables the export calls Scrying Glass, so it is a CSRF-protected POST.
    const withMonsters = document.getElementById("room-export-monsters");
    const form = document.getElementById("room-export-monsters-form");
    if (withMonsters && form) {
      this.$("room-export").addEventListener("click", (event) => {
        if (!withMonsters.checked) return;
        event.preventDefault();
        form.action = `/api/maps/${mapId}/room-export.md`;
        form.submit();
      });
    }
    this.$("room-list-open").onclick = () => { this.dialog.showModal(); this.refresh(); };
    // Battle setups changed in Scrying Glass (or were created here): reload an open list.
    window.addEventListener("lg-scrying-setups-changed", () => { if (this.dialog.open) this.refresh(); });
    this.$("room-list-close").onclick = () => this.dialog.close();
    this.$("room-list-refresh").onclick = () => this.refresh();
    this.dialog.addEventListener("close", () => { this.generation++; });
  }
  status(text) { this.$("room-list-status").textContent = text; }
  setup(room, data) {
    if (!data.enabled) return ["Lookup off", "muted"];
    if (!data.verified) return ["Unknown", "muted"];
    const names = room.setup_names || [];
    const cleared = room.cleared ? " · cleared" : "";  // I12
    if (!names.length) return room.cleared ? ["No · cleared", "muted"] : ["No", ""];
    const display = (room.setup_display_names || {})[names[0]] || names[0];  // shown, never matched
    return [(names.length === 1 ? `Yes · ${display}` : `Yes · ${names.length} setups`) + cleared, "pill pill-live"];
  }
  render(data) {
    const body = this.$("room-list-rows"); body.replaceChildren();
    for (const room of data.rooms) {
      const row = document.createElement("tr");
      const name = document.createElement("td"); name.textContent = room.name;
      const notes = document.createElement("td"); notes.textContent = room.has_notes ? "Yes" : "No";
      const setup = document.createElement("td"); const [text, cls] = this.setup(room, data);
      const label = document.createElement("span"); label.textContent = text; if (cls) label.className = cls;
      if ((room.setup_names || []).length > 1) label.title = room.setup_names.join("\n");
      setup.appendChild(label); row.append(name, notes, setup); body.appendChild(row);
    }
    this.$("room-list-table").hidden = !data.rooms.length;
    const count = data.rooms.length;
    const ready = data.verified ? data.rooms.filter((r) => (r.setup_names || []).length).length : null;
    let text = count ? `${count} named room${count === 1 ? "" : "s"}` : "No named rooms on this map yet.";
    if (count && ready !== null) text += ` · ${ready} with a battle setup`;
    if (count && data.enabled && !data.verified) text += ` · battle setups unknown: ${data.message}`;
    if (count && !data.enabled) text += " · Scrying Glass lookup is disabled in config.yaml";
    this.status(text);
  }
  async refresh() {
    const generation = ++this.generation;
    this.$("room-list-refresh").disabled = true;
    this.status("Loading rooms…");
    try {
      const data = await LGApi.post(`/api/maps/${this.mapId}/room-list`);
      if (generation === this.generation) this.render(data);
    } catch (error) {
      if (generation === this.generation) this.status(error.message);
    } finally {
      if (generation === this.generation) this.$("room-list-refresh").disabled = false;
    }
  }
};
document.addEventListener("DOMContentLoaded", () => {
  if (window.LG_MAP && document.getElementById("room-list-open")) window.lgRoomOverview = new LGRoomOverview(window.LG_MAP.id);
});
