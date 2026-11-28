// The cockpit (sharp interior) preview lives in the scene's overlay group, apart from the driving model's parts.
// Every cockpit group is tagged, and clear() removes EVERY tagged group in the overlay, not only the one that was
// shown last. Loading the car again after an edit shows a second cockpit; if the first were only forgotten
// (not removed), it would stay on screen after "Unload car".
export function createCockpitLayer(overlay) {
  let current = null;
  const dispose = group => group.traverse(o => o.geometry && o.geometry.dispose());
  function clear() {
    for (const child of [...overlay.children]) {
      if (child.userData?.isCockpit) { overlay.remove(child); dispose(child); }
    }
    current = null;
  }
  function show(group) {
    clear();                                  // replace, never stack
    group.userData = {...group.userData, isCockpit: true};
    overlay.add(group);
    current = group;
    return group;
  }
  return {clear, show, get group() { return current; }};
}
