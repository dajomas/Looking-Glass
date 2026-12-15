// I7: the blank player screen shows the campaign background. Run from repository root:
// node --test python/tests/test_viewer_background.js
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const tick = async () => {for (let i = 0; i < 4; i++) await new Promise(resolve => setImmediate(resolve));};

function viewer(states) {
  const elements = new Map(), images = [], intervals = [], sockets = [];
  const element = id => {
    if (!elements.has(id)) {
      const classes = new Set();
      elements.set(id, {hidden: false, textContent: "", src: "", addEventListener(){},
        removeAttribute(name){this[name] = "";},
        classList: {add(c){classes.add(c);}, remove(c){classes.delete(c);}, contains(c){return classes.has(c);}}});
    }
    return elements.get(id);
  };
  class FakeImage {
    constructor(){this.naturalWidth = 400; this.naturalHeight = 200; images.push(this);}
    decode(){return new Promise((resolve, reject) => {this.ready = resolve; this.fail = reject;});}
  }
  const context = {window: {LG_CAMPAIGN: 1, addEventListener(){}},
    document: {getElementById: element}, location: {protocol: "http:", host: "test", pathname: "/c/1"},
    PanZoom: class {constructor(){this.scale = 1; this.x = 0; this.y = 0; this.minScale = .02; this.maxScale = 8;}
      setContentSize(){} apply(){} fit(){}},
    Image: FakeImage,
    WebSocket: class {constructor(){this.readyState = 1; this.reports = []; sockets.push(this);}
      send(value){this.reports.push(JSON.parse(value));}},
    console, setTimeout(){}, clearTimeout(){}, clearInterval(){},
    setInterval(fn, ms){intervals.push({fn, ms});},
    fetch: async () => {const result = states.shift(); return {ok: true, status: 200, json: async () => result};}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../../static/js/viewer_area_zoom.js"), "utf8"), context);
  context.LGViewerAreaZoom = context.window.LGViewerAreaZoom;
  context.LGViewerDoubleTap = context.window.LGViewerDoubleTap;
  context.LGViewerHasNewAreas = context.window.LGViewerHasNewAreas;
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../../static/js/viewer_display.js"), "utf8"), context);
  return {element, images, report: () => sockets[0].reports.at(-1), poll: () => intervals.find(i => i.ms === 40000).fn()};
}
const blank = (version, url) => ({map: null, blank: {version, background_url: url}});
const shown = app => !app.element("waiting-background").hidden && app.element("waiting").classList.contains("with-background");

test("background is shown only after it decodes and is reported with its version", async () => {
  const app = viewer([blank("blank:3", "/api/c/1/background?v=blank:3")]);
  await tick();
  assert.equal(app.element("waiting").hidden, false);
  assert.equal(shown(app), false);
  assert.deepEqual({...app.report()}, {type: "viewer-status", state: "loading", version: "blank:3"});
  app.images[0].ready(); await tick();
  assert.equal(shown(app), true);
  assert.equal(app.element("waiting-background").src, "/api/c/1/background?v=blank:3");
  assert.deepEqual({...app.report()}, {type: "viewer-status", state: "ready", version: "blank:3"});
});

test("an unchanged background is not reloaded; removal restores the plain waiting screen", async () => {
  const app = viewer([blank("blank:3", "/bg?v=blank:3"), blank("blank:3", "/bg?v=blank:3"), blank("blank", null)]);
  await tick(); app.images[0].ready(); await tick();
  app.poll(); await tick();
  assert.equal(app.images.length, 1);
  assert.equal(app.report().state, "ready");
  app.poll(); await tick();
  assert.equal(shown(app), false);
  assert.deepEqual({...app.report()}, {type: "viewer-status", state: "ready", version: "blank"});
});

test("a failed background reports failure and leaves the plain waiting screen", async () => {
  const app = viewer([blank("blank:4", "/bg?v=blank:4")]);
  await tick(); app.images[0].fail(new Error("decode")); await tick();
  assert.equal(shown(app), false);
  assert.deepEqual({...app.report()}, {type: "viewer-status", state: "failed", version: "blank:4"});
});

test("showing a map hides the background; a late background decode cannot return it", async () => {
  const app = viewer([blank("blank:5", "/bg?v=blank:5"), {map: {name: "Crypt", version: "1:t-1-1", image_url: "/crypt.png"}}]);
  await tick();
  app.poll(); await tick();
  app.images[0].ready(); await tick();     // the stale background finishes after the map state arrived
  assert.equal(shown(app), false);
  app.images[1].ready(); await tick();
  assert.equal(app.element("waiting").hidden, true);
  assert.equal(app.element("map").src, "/crypt.png");
});

test("older servers without blank details still show the plain waiting screen", async () => {
  const app = viewer([{map: null}]);
  await tick();
  assert.equal(shown(app), false);
  assert.deepEqual({...app.report()}, {type: "viewer-status", state: "ready", version: "blank"});
});
