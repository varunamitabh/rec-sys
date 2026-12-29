// Runs the real script of a built rate.html in Node, against a small hand-written stand-in for the DOM and
// localStorage (D-19). No package. Usage: node page_stand_in.js rate.html, with {code, v, storage, flags} on stdin.
// `code` is a test's scenario, the body of a function of `b` (the browser) and `v` (the test's values); what it returns
// comes back as JSON.
//
// ASSUMED about real browsers, none of it proven here. The REAL CHECK of T1/1.3b covers all but A2, which is UNVERIFIED:
// blocking or filling storage in the user's browser could affect the storage that holds their answers.
//   A1 localStorage.getItem answers null for a key that isn't there, and setItem stores a string.
//   A2 blocked storage throws on touching `localStorage` or on getItem; a full one throws on setItem.
//   A3 two tabs of one file share the storage, and each sees the other's writes at its next read.
//   A4 append() of a string shows it as text and never reads it as HTML.
//   A5 a disabled button ignores clicks.
//   A6 click() on a link with `download` saves the Blob behind its href, without the link being on the page.
'use strict';
const fs = require('fs'), vm = require('vm');

class Text {
  constructor(value) { this.textContent = value; }
}

class El {
  constructor(tag) {
    Object.assign(this, {tagName: tag, attributes: {}, nodes: [], hidden: false, disabled: false, onclick: null});
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return name in this.attributes ? this.attributes[name] : null; }
  get href() { return this.getAttribute('href'); }
  append(...nodes) { for (const n of nodes) this.nodes.push(n instanceof El || n instanceof Text ? n : new Text(String(n))); }
  replaceChildren(...nodes) { this.nodes = []; this.append(...nodes); }
  get children() { return this.nodes.filter(n => n instanceof El); }
  get textContent() { return this.nodes.map(n => n.textContent).join(''); }
  set textContent(value) { this.nodes = [new Text(String(value))]; }
  set innerHTML(value) { throw new Error('the page must not put text into the document as HTML'); }
  *all() { yield this; for (const c of this.children) yield* c.all(); }
}

const input = JSON.parse(fs.readFileSync(0, 'utf8'));
const html = fs.readFileSync(process.argv[2], 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];
const markup = html.replace(/<script>[\s\S]*<\/script>|<style>[\s\S]*<\/style>/g, '');

const store = new Map(Object.entries(input.storage));
const size = () => [...store].reduce((n, [k, v]) => n + k.length + v.length, 0);
const refuse = name => { const e = new Error(name); e.name = name; throw e; };
const b = {blocked: false, unreadable: false, full: false, quota: Infinity, ops: [], ...input.flags};

const storage = new Proxy({
  getItem(k) { if (b.unreadable) refuse('SecurityError'); return store.has(k) ? store.get(k) : null; },
  setItem(k, v) {
    b.ops.push(['set', k]);
    v = String(v);
    const after = size() + k.length + v.length - (store.has(k) ? k.length + store.get(k).length : 0);
    if (b.full || after > b.quota) refuse('QuotaExceededError');
    store.set(k, v);
  },
  removeItem(k) { b.ops.push(['remove', k]); store.delete(k); },
  clear() { b.ops.push(['clear', '']); store.clear(); },
}, {set() { refuse('the page must use setItem'); }});

b.get = k => store.has(k) ? store.get(k) : null;
b.put = (k, v) => store.set(k, v);                    // another page of the same origin writing
b.dump = () => Object.fromEntries(store);
b.size = size;

b.open = () => {
  const ids = {}, downloads = [], blobs = new Map();
  for (const [, tag, attrs, text] of markup.matchAll(/<(\w+)([^>]*\sid="\w+"[^>]*)>([^<]*)/g)) {
    const e = new El(tag);
    e.hidden = /\shidden\b/.test(attrs);
    if (text) e.textContent = text;
    ids[attrs.match(/\sid="(\w+)"/)[1]] = e;
  }
  const document = {
    getElementById: id => ids[id] ?? null,
    createElement: tag => {
      const e = new El(tag);
      e.click = () => click(e);
      return e;
    },
  };
  function click(e) {
    if (e.disabled) return;                           // A5
    if (e.tagName === 'a' && 'download' in e.attributes) {
      downloads.push({name: e.getAttribute('download'), text: blobs.get(e.getAttribute('href'))});
    }
    if (e.onclick) e.onclick();
  }
  class Blob { constructor(parts) { this.text = parts.join(''); } }
  const URL = {
    createObjectURL: blob => { const u = 'blob:' + (blobs.size + 1); blobs.set(u, blob.text); return u; },
    revokeObjectURL: () => {},
  };
  const context = {document, Blob, URL, setTimeout: () => {}, scrollTo: () => {}};
  Object.defineProperty(context, 'localStorage', {get: () => b.blocked ? refuse('SecurityError') : storage});
  vm.runInNewContext(script, context, {filename: 'rate.html'});

  const main = () => ids.m;
  const find = test => [...main().all()].filter(test);
  const cls = name => e => e.getAttribute('class') === name;
  const pressed = group => group.children.filter(c => c.getAttribute('aria-pressed') === 'true')
    .map(c => c.textContent);
  const group = title => {
    const g = find(e => e.getAttribute('aria-label') === 'Rating for ' + title);
    if (g.length !== 1) throw new Error(`${g.length} answer groups for ${title} on "${tab.heading()}"`);
    return g[0];
  };
  const tab = {
    heading: () => find(e => e.tagName === 'h1')[0].textContent,
    text: () => main().textContent,
    elements: () => [...main().all()].map(e => ({tag: e.tagName, class: e.getAttribute('class'),
      text: e.textContent, href: e.getAttribute('href')})),
    rows: () => find(cls('row')).map(row => {
      const link = row.children.find(c => c.tagName === 'a'), about = row.children.find(cls('about'));
      const options = row.children.find(cls('opts'));
      return {title: link.textContent, href: link.href, about: about ? about.textContent : null,
              aboutTags: about ? about.children.length : null,
              buttons: options.children.map(c => c.textContent), pressed: pressed(options)};
    }),
    pressed: title => pressed(group(title)),
    answer: (title, label) => {
      const hit = group(title).children.filter(c => c.textContent === label);
      if (hit.length !== 1) throw new Error(`no button ${label} under ${title}`);
      click(hit[0]);
    },
    press: id => click(ids[id]),
    label: id => ids[id].textContent,
    disabled: id => ids[id].disabled,
    warning: () => !ids.warn || ids.warn.hidden ? '' : ids.warn.textContent,
    export: () => { click(ids.save); return downloads[downloads.length - 1]; },
  };
  return tab;
};

const result = new Function('b', 'v', input.code)(b, input.v);
process.stdout.write(JSON.stringify({result: result ?? null, storage: b.dump(), ops: b.ops}));
