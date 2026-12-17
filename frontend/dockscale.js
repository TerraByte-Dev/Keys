/* The scale you picked, kept lit on the docked keyboard wherever you go.
 *
 * Two panels pick scales -- Play's Scale highlighter and Learn's Chords & scales -- and
 * a tester wanted the one they chose to stay on the keys while they moved to Practice or
 * Jam, not vanish with the tab that set it. So the choice lives here, outside any view:
 * the router keeps the 'scale' highlight owner when it clears the dock, and the keyboard
 * re-derives it by pitch class when it is redrawn at a new range. The last panel to pick
 * wins; either can turn it off.
 *
 * Except on a page that holds Jam (PR #15, option a). There Jam's own lights come first:
 * the sticky scale is not painted, a panel shows nothing until its Show on keys is
 * pressed, and what it picks there stays on that page -- each panel under its own owner,
 * so two of them light together, and the router clears them when you leave. The sticky
 * scale is kept, and comes back on the next tab. */

const OWNER = 'scale';
let current = null;            // { pcs, label, source, meta } or null
let besideJam = false;
const local = new Map();       // source -> pcs, picked on a page beside Jam
const listeners = new Set();
const localOwner = (source) => `${OWNER}:${source}`;

export const dockScale = {
  OWNER,
  /* The sticky scale, or null beside Jam, where it is not on the keys. */
  get: () => (besideJam ? null : current),
  /* Whether this panel's pick is what is lit (beside Jam: its own pick on this page). */
  has: (source) => (besideJam ? local.has(source) : current?.source === source),

  set(kb, pcs, label, source, meta = {}) {
    if (besideJam) {
      local.set(source, [...pcs]);
      kb?.setHighlightPcs(local.get(source), localOwner(source));
    } else {
      current = { pcs: [...pcs], label, source, meta };
      kb?.setHighlightPcs(current.pcs, OWNER);
    }
    for (const fn of listeners) fn(current);
  },

  clear(kb, source = null) {
    if (besideJam) {
      for (const s of source ? [source] : [...local.keys()]) {
        local.delete(s);
        kb?.setHighlightPcs([], localOwner(s));
      }
    } else {
      current = null;
      kb?.setHighlightPcs([], OWNER);
    }
    for (const fn of listeners) fn(current);
  },

  /* The router, on every route: on a page that holds Jam or not. Local picks are dropped
     either way; the router has already cleared their keys. */
  setBesideJam(kb, on) {
    local.clear();
    besideJam = !!on;
    kb?.setHighlightPcs(besideJam ? [] : current?.pcs || [], OWNER);
  },

  /* Returns the unsubscribe, for a view's unmount. */
  onChange(fn) {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },
};
