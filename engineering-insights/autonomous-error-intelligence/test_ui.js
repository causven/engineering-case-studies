"use strict";
// Dependency-free behavioral smoke test with a deliberately minimal DOM double.
// Does not test layout, paint, accessibility, browser security or browser compatibility.
const fs = require("node:fs"), vm = require("node:vm"), assert = require("node:assert/strict");
const path = require("node:path");
class Element {
  constructor(tag = "") { this.tag = tag; this.children = []; this.dataset = {}; this.attrs = {}; this.handlers = {}; this.value = ""; this.textContent = ""; }
  append(...nodes) { this.children.push(...nodes); if (this.tag === "select" && !this.value && nodes.length) this.value = nodes[0].value; }
  replaceChildren(...nodes) { this.children = nodes; }
  setAttribute(k,v) { this.attrs[k] = v; }
  addEventListener(k,v) { this.handlers[k] = v; }
  fire(k) { this.handlers[k](); }
}
const html = fs.readFileSync(path.join(__dirname,"interactive-demo.html"),"utf8");
const match = html.match(/<script>([\s\S]*?)<\/script>/);
assert.ok(match);
const ids = Object.fromEntries([...html.matchAll(/<([a-z0-9]+)[^>]*\sid="([^"]+)"/g)].map(m=>[m[2],new Element(m[1])]));
const doc = {getElementById:id=>ids[id],createElement:tag=>new Element(tag)};
vm.runInNewContext(match[1], {document:doc}, {timeout:1000});
assert.equal(ids.list.children.length,40);
assert.match(ids["case-title"].textContent,/AEI-06/);
assert.equal(ids.metrics.children.length,3);
console.log("PASS initial scenario, corpus and summary");
ids.search.value = "AEI-39"; ids.search.fire("input");
assert.equal(ids.list.children.length,1);
assert.match(ids["case-title"].textContent,/AEI-39/);
assert.equal(ids.warning.children.length,1);
assert.equal(ids.results.children[0].children[1].textContent,"HOLD");
assert.equal(ids.results.children[2].children[1].textContent,"ELIGIBLE FOR REVIEW");
console.log("PASS search and intentional counterexample");
ids.search.value = "unmatched-xyz"; ids.search.fire("input");
assert.equal(ids.list.children.length,0);
assert.equal(ids.results.children.length,0);
assert.equal(ids["case-title"].textContent,"No matching scenarios");
console.log("PASS empty filter");
ids.search.value = ""; ids.search.fire("input");
ids.category.value = ids.category.children[1].value; ids.category.fire("change");
assert.ok(ids.list.children.length>0 && ids.list.children.length<40);
console.log("PASS category filter");
ids.category.value = "All categories"; ids.category.fire("change");
const btn=ids.list.children.find(b=>b.dataset.id==="AEI-06"); btn.fire("click");
assert.match(ids["case-title"].textContent,/AEI-06/);
assert.equal(btn.attrs["aria-current"],"true");
assert.equal(ids.warning.children.length,0);
assert.ok(ids.timeline.children.length>=4);
console.log("PASS selection, timeline, warning reset");
console.log("5/5 DOM-double smoke groups passed; real browser launch unavailable in build environment.");
