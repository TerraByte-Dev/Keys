/* The scale you picked, kept lit on the docked keyboard wherever you go.
 *
 * Two panels pick scales -- Play's Scale highlighter and Learn's Chords & scales -- and
 * a tester wanted the one they chose to stay on the keys while they moved to Practice or
 * Jam, not vanish with the tab that set it. So the choice lives here, outside any view:
 * the router keeps the 'scale' highlight owner when it clears the dock, and the keyboard
 * re-derives it by pitch class when it is redrawn at a new range. The last panel to pick
 * wins; either can turn it off. */

const OWNER = 'scale';
let current = null;            // { pcs, label, source, meta } or null
const listeners = new Set();

export const dockScale = {
  OWNER,
  get: () => current,

  set(kb, pcs, label, source, meta = {}) {
    current = { pcs: [...pcs], label, source, meta };
    kb?.setHighlightPcs(current.pcs, OWNER);
    for (const fn of listeners) fn(current);
  },

  clear(kb) {
    current = null;
    kb?.setHighlightPcs([], OWNER);
    for (const fn of listeners) fn(null);
  },

  /* Returns the unsubscribe, for a view's unmount. */
  onChange(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },
};
