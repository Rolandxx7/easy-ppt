/* Preview controls cannot submit or locally pretend to select a direction. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../scripts/style_gallery_client.js'), 'utf8');

function run(nativeDialog) {
  const events = {};
  let open = false, enlarged;
  const card = {querySelector() {return {cloneNode() {return {sample: true};}};}};
  const button = {closest() {return card;}, addEventListener(_, fn) {events.zoom = fn;}};
  const dialog = nativeDialog ? {showModal() {open = true;}, close() {open = false;}} :
    {setAttribute(name) {assert.equal(name, 'open');open = true;}, removeAttribute(name) {assert.equal(name, 'open');open = false;}};
  const nodes = {
    zoom: dialog,
    'zoom-content': {replaceChildren(image) {enlarged = image;}},
    'close-zoom': {addEventListener(_, fn) {events.close = fn;}},
  };
  vm.runInNewContext(source, {
    document: {
      getElementById(id) {assert(nodes[id], 'Unexpected selection/submission node: ' + id);return nodes[id];},
      querySelectorAll(selector) {assert.equal(selector, '[data-zoom]');return [button];},
    },
  });
  events.zoom();
  assert.equal(open, true);
  assert.equal(enlarged.sample, true);
  events.close();
  assert.equal(open, false);
}
run(true);
run(false);
console.log('Native and fallback zoom passed; no selection, clipboard or submission dependency.');
