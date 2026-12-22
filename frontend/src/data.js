import { useState, useEffect, useCallback } from 'react';
import { apiFetch } from './services/api';
export function useFetch(url) {
  const [state, set] = useState({}),
    [version, bump] = useState(0);
  useEffect(() => {
    let live = true;
    if (url)
      apiFetch(url)
        .then((data) => live && set({ url, data }))
        .catch((e) => live && set({ url, error: e.message }));
    return () => {
      live = false;
    };
  }, [url, version]);
  return {
    ...(url && url === state.url ? state : {}),
    retry: useCallback(() => bump((x) => x + 1), []),
  };
}
export const pct = (a, b) => (b ? Math.round((100 * a) / b) + '%' : '—');
export const coverage = (s) => pct(s?.documented_functions, s?.total_functions);
export const mean = (a) => (a.length ? Math.round(a.reduce((x, y) => x + y, 0) / a.length) : null);
export const date = (t) =>
  new Date(t * 1000).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
export const jobLink = (j) => (j.kind === 'analyze' ? '/analyze' : '/generate') + '?job=' + j.id;
export const repoUrl = (r) => 'https://github.com/' + r;
export const targetLink = (repo, fn, regen = false) =>
  '/generate?' +
  new URLSearchParams({
    repo,
    file: fn.file,
    line: fn.line,
    name: fn.name || fn.function,
    ...(regen ? { fresh: '1' } : {}),
  });

export const languageName = (id) =>
  ({ python: 'Python', java: 'Java', javascript: 'JavaScript', typescript: 'TypeScript' })[id] ||
  'Python';
