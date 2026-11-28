import { strict as assert } from 'node:assert';
import { createCockpitLayer } from '../toolkit/carbin_editor/cockpit_layer.mjs';

// Minimal stand-ins for THREE.Group: children, add/remove, traverse, userData, geometry to dispose.
function node(name, geometry = null) {
  return {name, userData: {}, children: [], geometry, parent: null,
    add(c) { this.children.push(c); c.parent = this; },
    remove(c) { this.children = this.children.filter(x => x !== c); c.parent = null; },
    traverse(fn) { fn(this); this.children.forEach(c => c.traverse(fn)); }};
}
function geo() { return {disposed: false, dispose() { this.disposed = true; }}; }
function cockpit(name) { const g = node(name); g.add(node(name + '-mesh', geo())); return g; }

const overlay = node('overlay');
const layer = createCockpitLayer(overlay);
const light = node('light marker');           // other overlay content must be left alone
overlay.add(light);

// show() then clear() removes the cockpit
const a = layer.show(cockpit('a'));
assert.equal(layer.group, a);
assert.ok(overlay.children.includes(a));
layer.clear();
assert.equal(layer.group, null);
assert.ok(!overlay.children.includes(a));
assert.ok(a.children[0].geometry.disposed, 'geometry is freed');
assert.deepEqual(overlay.children, [light], 'other overlay objects stay');

// The bug: the car is reloaded after an edit, so a second cockpit is shown. Unload must leave NO interior behind.
const first = layer.show(cockpit('first'));
const second = layer.show(cockpit('second'));
assert.ok(!overlay.children.includes(first), 'the second cockpit replaces the first, never stacks');
assert.equal(overlay.children.filter(c => c.userData.isCockpit).length, 1);
layer.clear();                                  // "Unload car"
assert.equal(overlay.children.filter(c => c.userData.isCockpit).length, 0, 'no interior left after unload');
assert.ok(first.children[0].geometry.disposed && second.children[0].geometry.disposed);

// Even a stray tagged group that this layer no longer tracks is removed by clear()
const stray = cockpit('stray'); stray.userData.isCockpit = true; overlay.add(stray);
layer.clear();
assert.ok(!overlay.children.includes(stray));
assert.deepEqual(overlay.children, [light]);

// clear() twice is harmless
layer.clear(); layer.clear();
console.log('cockpit_layer: ok');
