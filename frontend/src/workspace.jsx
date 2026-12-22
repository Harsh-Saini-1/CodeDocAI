import { createContext, useContext } from 'react';
import { mean, pct } from './data';
export const Workspace = createContext(null);
export const useSpace = () => useContext(Workspace);
export const sections = [
  ['all', 'All supported files'],
  ['application', 'Application only'],
  ['tests', 'Tests only'],
];
export function aggregate(jobs) {
  const scans = jobs.filter((j) => j.summary);
  const latest = scans.filter((j) => j.issues);
  const reviews = jobs.flatMap((job) => job.reviews.map((r) => ({ ...r, job })));
  const sum = (k) => latest.reduce((n, j) => n + (j.summary[k] || 0), 0);
  const count = sum('total_functions'),
    documented = sum('documented_functions');
  const stale = sum('stale_functions'),
    missing = sum('undocumented_functions');
  const approved = reviews.filter((r) => r.approved).length;
  const score = mean(reviews.map((r) => r.score).filter(Number.isFinite));
  const issues = latest.flatMap((job) => job.issues.map((f) => ({ ...f, job })));
  return {
    scans,
    latest,
    reviews,
    count,
    documented,
    coverage: pct(documented, count),
    stale,
    missing,
    approved,
    score,
    issues,
  };
}
