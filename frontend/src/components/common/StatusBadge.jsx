const variants = {
  approved: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  needs_revision: 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  high: 'bg-blue-500/15 text-blue-400 border-blue-500/30',
  review_required: 'bg-orange-500/15 text-orange-400 border-orange-500/30',
  online: 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
  offline: 'bg-red-500/15 text-red-400 border-red-500/30',
  checking: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
  all: 'bg-slate-500/15 text-slate-400 border-slate-500/30',
  application: 'bg-violet-500/15 text-violet-400 border-violet-500/30',
  tests: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30',
};

const labels = {
  approved: 'Approved',
  needs_revision: 'Needs Revision',
  high: 'High Quality',
  review_required: 'Review Required',
  online: 'Online',
  offline: 'Offline',
  checking: 'Checking...',
  application: 'Application',
  tests: 'Tests',
  all: 'All',
};

export default function StatusBadge({ status, label: customLabel, size = 'sm' }) {
  const cls = variants[status] || 'bg-slate-500/15 text-slate-400 border-slate-500/30';
  const text = customLabel ?? labels[status] ?? status ?? '—';
  const sizeClass = size === 'xs' ? 'text-xs px-1.5 py-0.5' : 'text-xs px-2 py-1';
  return (
    <span className={`inline-flex items-center rounded-full border font-medium ${sizeClass} ${cls}`}>
      {text}
    </span>
  );
}
