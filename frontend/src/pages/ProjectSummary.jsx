import { useState, useEffect, useCallback } from 'react';
import {
  FileText, CheckCircle2, AlertTriangle, TrendingUp, Search
} from 'lucide-react';
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend
} from 'recharts';
import MetricCard from '../components/common/MetricCard';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import { getDocumentationSummary, getDocumentationHistory } from '../services/documentationService';
import { formatScore } from '../utils/formatters';

const PIE_COLORS = ['#34d399', '#f59e0b'];

export default function ProjectSummary() {
  const [repoInput, setRepoInput] = useState('');
  const [appliedRepo, setAppliedRepo] = useState('');
  const [summary, setSummary] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = useCallback(async (repo) => {
    setLoading(true);
    setError(null);
    try {
      const [sumData, histData] = await Promise.all([
        getDocumentationSummary(repo || undefined),
        getDocumentationHistory(repo || undefined),
      ]);
      setSummary(sumData.summary);
      setHistory(histData.documentation || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadData(''); }, [loadData]);

  const handleSearch = (e) => {
    e.preventDefault();
    setAppliedRepo(repoInput.trim());
    loadData(repoInput.trim());
  };

  const pieData = summary
    ? [
        { name: 'Approved', value: summary.approved_functions || 0 },
        { name: 'Needs Revision', value: summary.needs_revision || 0 },
      ]
    : [];

  // Build bar chart data from history grouped by repository
  const repoCounts = {};
  history.forEach((r) => {
    if (!r.repository) return;
    if (!repoCounts[r.repository]) repoCounts[r.repository] = { name: r.repository, approved: 0, needs_revision: 0 };
    if (r.final_status === 'approved') repoCounts[r.repository].approved++;
    if (r.final_status === 'needs_revision') repoCounts[r.repository].needs_revision++;
  });
  const barData = Object.values(repoCounts);

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-slate-100">Project Summary</h2>
        <p className="text-sm text-slate-400 mt-1">
          Documentation statistics and quality overview.
        </p>
      </div>

      {/* Repository filter */}
      <form onSubmit={handleSearch} className="flex gap-3">
        <div className="relative flex-1 max-w-sm">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-500" />
          <input
            type="text"
            value={repoInput}
            onChange={(e) => setRepoInput(e.target.value)}
            placeholder="Filter by repository name..."
            className="w-full pl-8 pr-3 py-2 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500/40 transition-colors"
          />
        </div>
        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium transition-colors"
        >
          Filter
        </button>
        {appliedRepo && (
          <button
            type="button"
            onClick={() => { setRepoInput(''); setAppliedRepo(''); loadData(''); }}
            className="px-3 py-2 rounded-lg border border-slate-600 text-slate-400 hover:text-slate-200 text-sm transition-colors"
          >
            Clear
          </button>
        )}
      </form>

      {appliedRepo && (
        <p className="text-xs text-slate-500">Showing summary for: <span className="text-blue-400">{appliedRepo}</span></p>
      )}

      {loading && <Loading message="Loading summary..." />}
      {error && <ErrorMessage message={error} onRetry={() => loadData(appliedRepo)} />}

      {!loading && !error && summary && (
        <>
          {/* Metric cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <MetricCard title="Total Functions" value={summary.total_functions} icon={FileText} color="blue" />
            <MetricCard title="Approved" value={summary.approved_functions} icon={CheckCircle2} color="emerald" />
            <MetricCard title="Needs Revision" value={summary.needs_revision} icon={AlertTriangle} color="amber" />
            <MetricCard
              title="Avg Quality Score"
              value={formatScore(summary.average_quality_score)}
              subtitle="Out of 100"
              icon={TrendingUp}
              color="violet"
            />
          </div>

          {/* Charts — only if there's data */}
          {summary.total_functions > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {/* Pie chart */}
              <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
                <h4 className="text-sm font-semibold text-slate-300 mb-4">Status Distribution</h4>
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie
                      data={pieData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={80}
                      dataKey="value"
                      label={({ name, percent }) =>
                        `${name} ${(percent * 100).toFixed(0)}%`
                      }
                      labelLine={false}
                    >
                      {pieData.map((_, index) => (
                        <Cell key={`cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#e2e8f0', fontSize: 12 }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              {/* Bar chart — only show if multiple repos */}
              {barData.length > 1 && (
                <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
                  <h4 className="text-sm font-semibold text-slate-300 mb-4">By Repository</h4>
                  <ResponsiveContainer width="100%" height={200}>
                    <BarChart data={barData} margin={{ top: 0, right: 10, left: -20, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                      <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#94a3b8' }} />
                      <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} />
                      <Tooltip
                        contentStyle={{ background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', color: '#e2e8f0', fontSize: 12 }}
                      />
                      <Legend wrapperStyle={{ fontSize: 11, color: '#94a3b8' }} />
                      <Bar dataKey="approved" name="Approved" fill="#34d399" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="needs_revision" name="Needs Revision" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          )}

          {summary.total_functions === 0 && (
            <EmptyState
              title="No documentation data yet"
              description="Generate documentation for a repository to see summary statistics here."
            />
          )}
        </>
      )}
    </div>
  );
}
