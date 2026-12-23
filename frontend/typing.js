/* Play on the computer's own keys, for when there is no piano plugged in.
 *
 * Two rows of a keyboard are two octaves: Z to M is the lower one with its sharps on the
 * row above, Q to P the upper with its sharps on the numbers. It is the layout trackers
 * and DAWs settled on, and it reaches 29 notes, which is enough for a right hand.
 *
 * Read by WHERE a key is (e.code), not what it prints, so the shape is the same on an
 * AZERTY or QWERTZ board; the letters drawn on the piano are what your keys really say.
 *
 * It only listens on the roll. Everywhere else S, F, 1 and the rest are shortcuts. While
 * it is on they are notes, and Esc, Space, Home and the arrows keep their meaning. */

export const SPAN = 28;                    // semitones from Z to P
const CODES = {
  KeyZ: 0, KeyS: 1, KeyX: 2, KeyD: 3, KeyC: 4, KeyV: 5, KeyG: 6, KeyB: 7, KeyH: 8, KeyN: 9, KeyJ: 10, KeyM: 11,
  KeyQ: 12, Digit2: 13, KeyW: 14, Digit3: 15, KeyE: 16, KeyR: 17, Digit5: 18, KeyT: 19, Digit6: 20, KeyY: 21,
  Digit7: 22, KeyU: 23, KeyI: 24, Digit9: 25, KeyO: 26, Digit0: 27, KeyP: 28,
};
const VELOCITY = 84;
const HOME = 48;                           // Z is C3 unless the song sits somewhere else

/* Which C to put Z on so the most of these notes are under your fingers. */
export function bestBase(notes) {
  let best = HOME;
  let most = -1;
  for (const base of [HOME, 60, 36, 72, 24]) {
    const n = notes.filter((m) => m >= base && m <= base + SPAN).length;
    if (n > most) { most = n; best = base; }
  }
  return best;
}

/**
 * `play(midi, velocity)` sounds a key, 0 letting go. `active()` says whether the letters
 * are notes right now. `kb` is the dock keyboard the letters are drawn on.
 */
export function createTyping({ kb, play, active }) {
  const down = new Map();                  // e.code -> midi, so a release matches its press
  let base = HOME;
  let shown = '';
  const names = {};                        // what each key prints, from the browser if it says
  for (const code of Object.keys(CODES)) names[code] = code.replace(/^(Key|Digit)/, '');
  navigator.keyboard?.getLayoutMap?.().then((map) => {
    for (const code of Object.keys(CODES)) if (map.get(code)) names[code] = map.get(code).toUpperCase();
    shown = '';
    paint();
  }).catch(() => {});

  function paint() {
    const on = active();
    const want = on ? `${base}:${kb.low}:${kb.high}` : 'off';
    if (want === shown) return;
    shown = want;
    if (!on) release();
    kb.setKeycaps(on ? Object.entries(CODES).map(([code, n]) => [base + n, names[code]]) : []);
  }

  function release() {
    for (const midi of down.values()) play(midi, 0);
    down.clear();
  }

  document.addEventListener('keydown', (e) => {
    const n = CODES[e.code];
    if (n === undefined || !active()) return;
    if (e.ctrlKey || e.altKey || e.metaKey) return;
    if (/^(INPUT|SELECT|TEXTAREA)$/.test(document.activeElement?.tagName || '')
        && document.activeElement.type !== 'range') return;
    e.preventDefault();
    e.stopImmediatePropagation();          // S is a note here, not the songs drawer
    if (e.repeat || down.has(e.code)) return;
    down.set(e.code, base + n);
    play(base + n, VELOCITY);
  }, true);
  document.addEventListener('keyup', (e) => {
    const midi = down.get(e.code);
    if (midi === undefined) return;
    down.delete(e.code);
    play(midi, 0);
  }, true);
  // Alt-Tab eats the keyup. A note that never ends is worse than one cut short.
  window.addEventListener('blur', release);

  return {
    /* Put the letters where these notes are, and draw or clear them. */
    fit(notes) { base = notes?.length ? bestBase(notes) : HOME; paint(); },
    paint,
    release,
  };
}
