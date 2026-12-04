/* The six tabs, by what you came to do -- not by which module a panel was written in.
 *
 * Before 0.17 a tab WAS a view: Play held the metronome and the loop station, Tools held
 * Chords & scales beside the pedal settings, and Practice opened on Jam. Testers could
 * not say where anything lived. The views are unchanged; a tab now mounts one or more of
 * them, stacked, and shows only the panels that belong to what the tab is for -- the
 * same mechanism pages.js uses for the pages you build yourself, so every panel works
 * exactly as it does anywhere else.
 *
 * Each view at most once per tab (they are singletons with document-wide ids; see
 * pages.js). `show` null means every panel the view has.
 *
 * `simple` is what the Simple setting leaves out: the panels that are about refining a
 * sound or a drill rather than doing it. Nothing is gone -- Full puts it back, and the
 * foot of the tab says what is hidden and offers to. */

export const TABS = [
  {
    id: 'play', label: 'Play', sub: 'pick a sound and play',
    panes: [
      { view: 'play', show: ['instruments', 'scale-highlighter', 'effects'], simple: ['effects'] },
    ],
  },
  {
    id: 'learn', label: 'Learn', sub: 'scales, chords, songs and jamming',
    panes: [
      { view: 'tools', show: ['chords-scales', 'chords-in-this-key'], simple: [] },
      { view: 'practice', show: ['jam', 'songs'], simple: [] },
    ],
  },
  {
    id: 'practice', label: 'Practice', sub: 'exercises, the metronome and your timing',
    panes: [
      { view: 'practice', show: ['exercises', 'now', 'timing'], simple: [] },
      { view: 'play', show: ['tempo', 'meter', 'tempo-ramp', 'click-kit'],
        simple: ['meter', 'tempo-ramp', 'click-kit'] },
    ],
  },
  {
    id: 'create', label: 'Create', sub: 'splits, layers, loops and backing tracks',
    panes: [
      { view: 'layers', show: null, simple: ['zone-editor'] },
      { view: 'play', show: ['loop-station'], simple: [] },
      { view: 'tools', show: ['backing-tracks'], simple: [] },
    ],
  },
  {
    id: 'progress', label: 'Progress', sub: 'what you have played, and when',
    panes: [
      { view: 'stats', show: null,
        simple: ['note-circle', 'chord-qualities', 'intervals', 'which-day', 'velocity',
          'notes-per-minute', 'session-length', 'sounds-you-reach-for'] },
    ],
  },
  {
    id: 'setup', label: 'Setup', sub: 'your piano, the pedal and the audio',
    panes: [
      { view: 'settings', show: ['midi-input', 'your-keyboard', 'audio-output', 'latency',
        'reading-key', 'startup-sound', 'soundfonts'],
        simple: ['latency', 'startup-sound', 'soundfonts'] },
      { view: 'tools', show: ['touch-response', 'pedal'], simple: [] },
    ],
  },
];

export const TAB_IDS = TABS.map((t) => t.id);
export const tabOf = (id) => TABS.find((t) => t.id === id) || null;

/* Readable names for the panels Simple hides, for the note at the foot of a tab. */
const NAMES = {
  effects: 'effects', meter: 'meter', 'tempo-ramp': 'tempo ramp', 'click-kit': 'click kit',
  'zone-editor': 'zone editor', latency: 'latency', 'startup-sound': 'startup sound',
  soundfonts: 'SoundFonts', 'note-circle': 'note circle', 'chord-qualities': 'chord qualities',
  intervals: 'intervals', 'which-day': 'which day', velocity: 'velocity',
  'notes-per-minute': 'notes per minute', 'session-length': 'session length',
  'sounds-you-reach-for': 'sounds you reach for',
};

export function hiddenInSimple(tab) {
  return tab.panes.flatMap((p) => p.simple).map((s) => NAMES[s] || s.replace(/-/g, ' '));
}

/* Hide every panel of a pane that is not shown on this tab at this level of detail.
   Hidden, not removed (pickPanels' rule): the view still owns them, and its status()
   still finds the nodes it paints. Cheap, so Simple/Full repaints in place. */
export function applyPaneDetail(root, pane, simple) {
  const show = pane.show ? new Set(pane.show) : null;
  const drop = new Set(simple ? pane.simple : []);
  for (const grid of root.querySelectorAll(':scope > .grid')) {
    for (const col of grid.children) {
      const id = col.dataset.panel || col.dataset.slot;
      if (!id) continue;
      col.classList.toggle('is-unpicked', (show && !show.has(id)) || drop.has(id));
    }
    grid.repack?.();
  }
}
