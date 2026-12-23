/* Home -- three ways in, for the three people who open Keys.
 *
 * Someone who wants to play, someone learning, and someone working on their playing
 * open the same app and want different first screens. Before 0.17 all three landed on
 * Play's eight panels, and the first-run tour opened on top of that: 18 chapters
 * before a note. Home asks one question instead, and each answer is a tab.
 *
 * Under the doors is a shorter way in: four songs that come with Keys, one click from
 * playing. A first launch used to have nothing to play until you found a MIDI file.
 *
 * It is not a dashboard and it measures nothing. It is also skippable: "Open where I
 * left off" makes a launch go straight to your last tab (ui.start_on). */

import { api, h, toast } from '../ui.js';
import { startTour } from '../tour.js';
import { tabOf } from '../tabs.js';
import { startGhost } from '../app.js';
import { listStarters, openStarter } from '../starters.js';

const ICON = {
  play: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M8 5v8M12 5v8M16 5v8M6.5 13h3M10.5 13h3M14.5 13h3"/>',
  learn: '<path d="M3 8l9-4 9 4-9 4-9-4z"/><path d="M7 10v5c0 1.4 2.2 3 5 3s5-1.6 5-3v-5"/><path d="M21 8v6"/>',
  practice: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r=".6" fill="currentColor"/>',
};

/* The doors. `detail` is what a first choice sets Simple/Full to, once, if you have
   never picked one: someone here to work on their playing wants every knob; someone
   here to play or learn wants the essentials first. */
const DOORS = [
  {
    tab: 'play', title: 'Just play',
    line: 'Pick a sound and play. Hundreds of instruments, with the scale you are in lit on the keys.',
    who: 'For a casual session',
    detail: 'simple',
  },
  {
    tab: 'learn', title: 'Learn something',
    line: 'Scales and chords taught by their shapes, a band to solo over that lights the notes that fit, and songs you follow note by note.',
    who: 'For building your ear and your hands',
    detail: 'simple',
  },
  {
    tab: 'practice', title: 'Work on my playing',
    line: 'Scales, arpeggios and sight reading in any key, and a metronome that measures your drift, not just your misses.',
    who: 'For focused practice',
    detail: 'full',
  },
];

function svg(paths) {
  return new DOMParser().parseFromString(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`,
    'image/svg+xml').documentElement;
}

/* Filled when the list arrives, and gone if there is none: a missing folder should cost
   you the row, not leave an empty box. */
function songsRow() {
  const list = h('div.home__songs', null);
  const el = h('section.home__play', { 'aria-label': 'Songs to play now', hidden: true },
    h('h2.home__h2', null, 'Or play a song now'),
    h('p.home__sub', null, 'It waits for you at every note. No piano? Your computer keys work too.'),
    list);
  const open = async (s, btn) => {
    btn.disabled = true;
    try {
      const { payload, meta } = await openStarter(s.id);
      startGhost(payload, meta, { play: true });
    } catch (err) { toast(err.message, 'bad', 9000); }
    btn.disabled = false;
  };
  listStarters().then((songs) => {
    list.append(...songs.map((s) => h('button.home__song', {
      type: 'button', 'data-song': s.id, onclick: (e) => open(s, e.currentTarget),
    },
      h('span.home__stitle', null, s.title),
      h('span.home__sline', null, s.learn))));
    el.hidden = !songs.length;
  }).catch(() => {});
  return el;
}

export default {
  mount(root, ctx) {
    const ui = ctx.state?.settings?.ui || {};
    const last = tabOf(ui.last_tab);

    const go = (door) => {
      if (!ui.detail) ctx.setDetail?.(door.detail);
      location.hash = door.tab;
    };

    const startOn = h('input', {
      type: 'checkbox', id: 'home-start-last', checked: ui.start_on === 'last',
      onchange: async (e) => {
        try {
          ctx.state.settings = await api.post('/api/settings',
            { ui: { start_on: e.target.checked ? 'last' : 'home' } });
        } catch (err) { toast(err.message, 'bad'); }
      },
    });

    root.append(h('div.home', null,
      h('div.home__head', null,
        h('h1.home__title', null, 'What are you here to do?'),
        h('p.home__sub', null, 'Every tab is one click away down the left, and nothing is locked. ',
          'This just gets you to the right one.')),
      h('div.home__doors', null, DOORS.map((d) =>
        h('button.home__door', { type: 'button', 'data-door': d.tab, onclick: () => go(d) },
          h('span.home__icon', null, svg(ICON[d.tab])),
          h('span.home__who', null, d.who),
          h('span.home__dtitle', null, d.title),
          h('span.home__line', null, d.line),
          h('span.home__goto', null, `Open ${tabOf(d.tab).label} →`)))),
      songsRow(),
      h('div.home__more', null,
        last ? h('button.btn', { type: 'button', id: 'home-resume', onclick: () => { location.hash = last.id; } },
          `Pick up where you left off: ${last.label}`) : null,
        h('button.btn', { type: 'button', onclick: () => { location.hash = 'create'; } },
          'Splits, layers and loops'),
        h('button.btn', { type: 'button', onclick: () => { location.hash = 'progress'; } },
          'See your progress'),
        !ui.tour_seen
          ? h('button.btn.btn--primary', { type: 'button', id: 'home-tour', onclick: () => startTour(ctx) },
            'New here? Take the tour')
          : null),
      h('label.toggle.home__start', null, startOn, h('span.toggle__track'),
        'Skip this screen and open Keys where I left off')));
  },
};
