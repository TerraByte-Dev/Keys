/* The songs drawer -- where music comes in, on the screen you play it on.
 *
 * Importing used to live three tabs away in Sheet music, and a .mid dropped there
 * came back as a page of engraved notation. That is the right answer if you wanted
 * to READ it and the wrong one every other time: a MIDI you found in order to learn
 * a song has no business being turned into a score you did not ask for, on a screen
 * you have to leave to start playing.
 *
 * So the drawer sits inside the roll, and a file dropped into it lands on the roll --
 * silent, falling, ready. Sheet music still engraves; it is just no longer the front
 * door.
 *
 * Two things worth knowing:
 *
 * **It never touches Verovio.** The engraver is 7 MB of WebAssembly loaded on demand,
 * and nothing here needs it -- a roll has no notation to draw. Someone who only ever
 * plays along never downloads it.
 *
 * **Drop works on the whole roll, not just the drawer.** Aiming for a 260px panel is
 * a worse target than the screen you are already looking at, and the roll has nothing
 * else a drop could mean.
 */

import { $, api, fill, h, toast } from './ui.js';
import { failureNote, importScores } from './import-scores.js';
import { listStarters, openStarter } from './starters.js';

export function createSongs(onPlay) {
  let scores = [];
  let starters = [];          // the songs Keys comes with, minus the ones already above
  let open = false;
  let sig = null;
  let playingId = '';
  let failed = [];

  const panel = $('#songs');
  const tab = $('#songs-tab');
  const list = $('#songs-list');

  async function load() {
    try {
      [scores, starters] = await Promise.all([
        api.get('/api/scores').then((r) => r.scores || []), listStarters().catch(() => [])]);
      // The reasons belong to the import run that produced them. Left standing they are
      // redrawn by the next repaint that moves the signature -- clicking a song, removing
      // one -- and the drawer opens on the failures of an hour ago. Clearing them has to
      // move the signature too, or the block they were drawn in stays on screen.
      if (failed.length) { failed = []; sig = null; }
      paint();
    } catch { /* the drawer still explains itself with an empty list */ }
  }

  function paint() {
    if (!list) return;
    const fresh = starters.filter((s) => !scores.some((m) => m.starter === s.id));
    const next = scores.map((s) => `${s.id}:${s.title}:${s.id === playingId}`)
      .concat(fresh.map((s) => s.id)).join('|');
    if (next === sig) return;
    sig = next;
    fill(list,
      failureNote(failed),
      scores.length ? scores.map((s) => h('div.song', {
        class: s.id === playingId ? 'is-on' : '',
      },
        h('button.song__go', { onclick: () => play(s) },
          h('span.song__name', null, s.title || s.name),
          h('span.song__meta', null,
            `${s.measures} bars`,
            s.staves && s.staves.length > 1 ? ' · 2 hands' : ' · 1 staff',
            s.from_midi ? ' · MIDI' : '')),
        h('button.song__x', {
          title: 'Remove from the library', onclick: (e) => { e.stopPropagation(); remove(s.id); },
        }, '×')))
        : null,
      fresh.length ? h('div.songs__sub', null, 'Included with Keys') : null,
      fresh.map((s) => h('div.song', null,
        h('button.song__go', { title: s.learn, onclick: () => playStarter(s.id) },
          h('span.song__name', null, s.title),
          h('span.song__meta', null, `${s.bars} bars · 2 hands`)))),
      scores.length || fresh.length ? null : h('div.empty', null, 'nothing imported yet'));
  }

  async function playStarter(id) {
    try {
      const { payload, meta, scores: all } = await openStarter(id);
      scores = all;
      playingId = meta.id;
      sig = null;
      paint();
      setOpen(false);          // first: the letters are notes again once it is shut
      onPlay(payload, meta, { play: true });
    } catch (err) { toast(err.message, 'bad', 9000); }
  }

  async function play(meta) {
    try {
      const payload = await api.get(`/api/scores/${meta.id}/notes`);
      playingId = meta.id;
      sig = null;
      paint();
      onPlay(payload, meta);
      setOpen(false);          // get out of the way of the thing you just started
    } catch (err) {
      toast(err.message, 'bad', 9000);
    }
  }

  async function remove(id) {
    try {
      scores = (await api.del(`/api/scores/${id}`)).scores || [];
      if (playingId === id) playingId = '';
      sig = null;
      paint();
    } catch (err) { toast(err.message, 'bad'); }
  }

  async function importFiles(files) {
    const picked = [...(files || [])];
    if (!picked.length) return;
    const solo = picked.length === 1;
    const busy = $('#songs-add');
    if (busy) busy.disabled = true;
    const run = await importScores(picked, (n, total) => {
      if (busy) busy.textContent = solo ? 'Reading…' : `Reading ${n}/${total}…`;
    });
    if (run.scores) scores = run.scores;
    failed = run.failed;
    if (busy) { busy.disabled = false; busy.innerHTML = 'Import a MIDI&hellip;'; }
    const input = $('#songs-file');
    if (input) input.value = '';          // so the same file can be picked again
    // A run where every file failed leaves `scores` byte-identical, so paint()'s
    // signature memo would early-return and the summary would never be drawn.
    sig = null;
    paint();
    // One toast for the run however big it is -- a toast per bad file buries the stack
    // under itself. The per-file reasons are in the block at the top of the list.
    if (failed.length) {
      toast(solo ? failed[0] : `${failed.length} of ${picked.length} could not be imported`, 'bad', 9000);
    }
    // Straight onto the roll. Importing a song IS asking to play it; making you
    // find it in a list you just watched it appear in is a step for nobody. A batch
    // is the opposite intent -- you are stocking the shelf, not choosing tonight's
    // piece -- so it plays nothing and shows you what landed instead.
    if (solo && run.landed) await play(run.landed);
    else if (!solo) setOpen(true);
  }

  function setOpen(want) {
    open = want === undefined ? !open : !!want;
    panel?.toggleAttribute('hidden', !open);
    tab?.setAttribute('aria-expanded', String(open));
    document.body.classList.toggle('is-drawer', open);
    if (open) load();
    return open;
  }

  /* ---- wiring ---------------------------------------------------------- */
  tab?.addEventListener('click', () => setOpen());
  $('#songs-close')?.addEventListener('click', () => setOpen(false));
  $('#songs-add')?.addEventListener('click', () => $('#songs-file')?.click());
  $('#songs-file')?.addEventListener('change', (e) => importFiles(e.target.files));

  // Drop anywhere on the roll. dragover must be cancelled or the browser navigates
  // to the file instead, which looks exactly like the app crashing.
  const roll = $('#roll');
  const stop = (e) => { e.preventDefault(); e.stopPropagation(); };
  roll?.addEventListener('dragover', (e) => { stop(e); document.body.classList.add('is-dropping'); });
  roll?.addEventListener('dragleave', (e) => { stop(e); document.body.classList.remove('is-dropping'); });
  roll?.addEventListener('drop', (e) => {
    stop(e);
    document.body.classList.remove('is-dropping');
    importFiles(e.dataTransfer?.files);
  });

  return {
    toggle: setOpen,
    isOpen: () => open,
    refresh: load,
    /* The roll tells us what it is playing, so the list can mark it. */
    setPlaying(id) {
      if (playingId === id) return;
      playingId = id || '';
      sig = null;
      paint();
    },
  };
}
