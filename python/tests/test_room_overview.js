// Run from repository root: node --test python/tests/test_room_overview.js
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function element(id) {
  return {id, children: [], textContent: "", hidden: false, disabled: false, className: "", title: "", href: "",
    onclick: null, listeners: {}, replaceChildren() { this.children = []; }, appendChild(c) { this.children.push(c); },
    append(...c) { this.children.push(...c); }, addEventListener(t, f) { this.listeners[t] = f; },
    showModal() { this.open = true; }, close() { this.open = false; this.listeners.close?.(); }};
}
function load(post) {
  const ids = {};
  const document = {getElementById: (id) => (ids[id] ??= element(id)), createElement: (tag) => element(tag),
                    addEventListener() {}};
  const listeners = {};
  const context = {window: {addEventListener: (type, f) => (listeners[type] ??= []).push(f)}, document, LGApi: {post}};
  vm.createContext(context);
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../../static/js/room_overview.js"), "utf8"), context);
  const fire = (type) => (listeners[type] || []).forEach((f) => f());
  return {overview: new context.window.LGRoomOverview(5), ids, fire};
}
const cells = (row) => row.children.map((td) => td.textContent || td.children[0].textContent);

test("export link and list endpoint use the map id", async () => {
  const calls = [];
  const {overview, ids} = load(async (url) => { calls.push(url); return {enabled: false, verified: false, message: "", rooms: []}; });
  assert.equal(ids["room-export"].href, "/api/maps/5/room-export.md");
  await overview.refresh();
  assert.deepEqual(calls, ["/api/maps/5/room-list"]);
  assert.equal(ids["room-list-table"].hidden, true);
  assert.equal(ids["room-list-status"].textContent, "No named rooms on this map yet.");
});

test("verified lookup shows each room's battle setups", async () => {
  const rooms = [{name: "<b>Crypt</b>", has_notes: true, setup_names: ["crypt"]},
                 {name: "Hall", has_notes: false, setup_names: ["hall-1-4", "hall-5-6"]},
                 {name: "Vault", has_notes: true, setup_names: []}];
  const {overview, ids} = load(async () => ({enabled: true, verified: true, message: "", rooms}));
  await overview.refresh();
  const rows = ids["room-list-rows"].children;
  assert.deepEqual(rows.map(cells), [["<b>Crypt</b>", "Yes", "Yes · crypt"], ["Hall", "No", "Yes · 2 setups"], ["Vault", "Yes", "No"]]);
  assert.equal(rows[1].children[2].children[0].title, "hall-1-4\nhall-5-6");
  assert.equal(ids["room-list-status"].textContent, "3 named rooms · 2 with a battle setup");
});

test("disabled and unverified lookups say so instead of guessing", async () => {
  for (const [data, label, suffix] of [
    [{enabled: false, verified: false, message: ""}, "Lookup off", "Scrying Glass lookup is disabled in config.yaml"],
    [{enabled: true, verified: false, message: "Cannot reach Scrying Glass."}, "Unknown", "battle setups unknown: Cannot reach Scrying Glass."]]) {
    const {overview, ids} = load(async () => ({...data, rooms: [{name: "Crypt", has_notes: false}]}));
    await overview.refresh();
    assert.deepEqual(cells(ids["room-list-rows"].children[0]), ["Crypt", "No", label]);
    assert.equal(ids["room-list-status"].textContent, `1 named room · ${suffix}`);
  }
});

test("errors are shown and a closed dialog ignores late responses", async () => {
  const {overview, ids} = load(async () => { throw new Error("403 Forbidden"); });
  await overview.refresh();
  assert.equal(ids["room-list-status"].textContent, "403 Forbidden");
  let release;
  const late = load(() => new Promise((resolve) => { release = resolve; }));
  const pending = late.overview.refresh();
  late.ids["room-list-dialog"].close();
  release({enabled: false, verified: false, message: "", rooms: [{name: "X", has_notes: false}]});
  await pending;
  assert.equal(late.ids["room-list-rows"]?.children.length ?? 0, 0);
  assert.notEqual(late.ids["room-list-status"].textContent, "1 named room · Scrying Glass lookup is disabled in config.yaml");
});

test("an open list reloads when battle setups change; a closed one does not", async () => {
  const calls = [];
  const {ids, fire} = load(async (url) => { calls.push(url); return {enabled: true, verified: true, message: "", rooms: []}; });
  fire("lg-scrying-setups-changed");
  assert.equal(calls.length, 0);
  ids["room-list-open"].onclick();
  await new Promise((r) => setImmediate(r));
  fire("lg-scrying-setups-changed");
  await new Promise((r) => setImmediate(r));
  assert.deepEqual(calls, ["/api/maps/5/room-list", "/api/maps/5/room-list"]);
});

test("cleared rooms say so in the setup column", async () => {
  const rooms = [{name: "Crypt", has_notes: true, setup_names: ["crypt"], cleared: true},
                 {name: "Ruin", has_notes: false, setup_names: [], cleared: true}];
  const {overview, ids} = load(async () => ({enabled: true, verified: true, message: "", rooms}));
  await overview.refresh();
  assert.deepEqual(ids["room-list-rows"].children.map(cells), [["Crypt", "Yes", "Yes · crypt · cleared"], ["Ruin", "No", "No · cleared"]]);
});

test("the setup column shows display names, falling back to setup names", async () => {
  const rooms = [{name: "Crypt", has_notes: true, setup_names: ["crypt"], setup_display_names: {crypt: "The Crypt"}},
                 {name: "Hall", has_notes: true, setup_names: ["hall"]}];
  const {overview, ids} = load(async () => ({enabled: true, verified: true, message: "", rooms}));
  await overview.refresh();
  assert.deepEqual(ids["room-list-rows"].children.map(cells), [["Crypt", "Yes", "Yes · The Crypt"], ["Hall", "Yes", "Yes · hall"]]);
});
