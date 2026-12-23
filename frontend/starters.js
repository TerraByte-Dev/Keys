/* The songs that come with Keys, for the three places that offer them: Home, the songs
 * drawer and the Songs panel. Opening one puts it in the library and hands back the same
 * two things an import does: its notes and what the library knows about it. */

import { api } from './ui.js';

export const listStarters = async () => (await api.get('/api/starters')).starters || [];

export async function openStarter(id) {
  const { score, scores } = await api.post(`/api/starters/${id}`);
  const payload = await api.get(`/api/scores/${score.id}/notes`);
  return { payload, meta: score, scores };
}
