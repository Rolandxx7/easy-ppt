/* Exercise local clipboard success/fallback and zoom without a browser dependency. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../scripts/style_gallery_client.js'), 'utf8');

async function run(clipboardAllowed) {
  const events = {};
  let copied = '', focused = false, selected = false, open = false, enlarged;
  const reply = {value: '', focus() {focused = true;}, select() {selected = true;}};
  const status = {textContent: ''};
  const card = {classList: {add() {}, remove() {}}, querySelector() {return {cloneNode() {return {sample: true};}};}};
  const choose = {dataset: {reply: '我选择这个视觉方向。'}, closest() {return card;}, addEventListener(_, fn) {events.choose = fn;}};
  const zoom = {closest() {return card;}, addEventListener(_, fn) {events.zoom = fn;}};
  const nodes = {
    'selection-reply': reply, 'selection-status': status,
    zoom: {showModal() {open = true;}, close() {open = false;}},
    'zoom-content': {replaceChildren(image) {enlarged = image;}},
    'close-zoom': {addEventListener(_, fn) {events.close = fn;}},
  };
  vm.runInNewContext(source, {
    document: {
      getElementById(id) {return nodes[id];},
      querySelectorAll(selector) {return selector === '[data-choose]' ? [choose] : selector === '[data-zoom]' ? [zoom] : [card];},
    },
    navigator: {clipboard: {async writeText(text) {if (!clipboardAllowed) throw Error('denied'); copied = text;}}},
  });
  await events.choose();
  assert.equal(reply.value, choose.dataset.reply);
  assert.equal(copied, clipboardAllowed ? choose.dataset.reply : '');
  assert.equal(focused && selected, !clipboardAllowed);
  assert.match(status.textContent, /回到对话/);
  events.zoom();
  assert.equal(open, true);
  assert.equal(enlarged.sample, true);
  events.close();
  assert.equal(open, false);
}

(async () => {
  await run(true);
  await run(false);
  console.log('Selection, clipboard fallback and zoom interactions passed');
})().catch(error => {console.error(error); process.exit(1);});
