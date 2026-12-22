import Scans from '../components/Scans';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileText, CheckCircle2, AlertTriangle, TrendingUp,
  FolderSearch, Zap, History as HistoryIcon, ArrowRight
} from 'lucide-react';
import MetricCard from '../components/common/MetricCard';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import StatusBadge from '../components/common/StatusBadge';
import { getDocumentationSummary, getDocumentationHistory } from '../services/documentationService';
import { formatDate, formatScore } from '../utils/formatters';

export default function Dashboard() {
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [recentHistory, setRecentHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function loadData() {
    setLoading(true);
    setError(null);
    try {
      const [summaryData, historyData] = await Promise.all([
        getDocumentationSummary(),
        getDocumentationHistory(),
      ]);
      setSummary(summaryData.summary);
      setRecentHistory((historyData.documentation || []).slice(0, 5));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadData(); }, []);

  if (loading) return <Loading message="Loading dashboard..." />;

  return (
    <div className="space-y-6 max-w-7xl">
      <div>
        <h2 className="text-xl font-bold text-slate-100">Documentation overview</h2>
        <p className="text-sm text-slate-400 mt-1">Track reviews across repositories and reopen recent scans.</p>
      </div>

      {error && <ErrorMessage message={error} onRetry={loadData} />}

      {/* Metric cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard
          title="Saved reviews"
          value={summary?.total_functions ?? '—'}
          icon={FileText}
          color="blue"
        />
        <MetricCard
          title="Approved"
          value={summary?.approved_functions ?? '—'}
          icon={CheckCircle2}
          color="emerald"
        />
        <MetricCard
          title="Needs Revision"
          value={summary?.needs_revision ?? '—'}
          icon={AlertTriangle}
          color="amber"
        />
        <MetricCard
          title="Avg model score"
          value={summary ? formatScore(summary.average_quality_score) : '—'}
          subtitle="Gemini estimate / 100"
          icon={TrendingUp}
          color="violet"
        />
      </div>

      <Scans />
      {/* Quick actions */}
      <div>
        <h3 className="text-sm font-semibold text-slate-300 mb-3">Quick Actions</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {[
            { label: 'Analyze Repository', icon: FolderSearch, to: '/analyze', color: 'blue' },
            { label: 'Generate Documentation', icon: Zap, to: '/generate', color: 'violet' },
            { label: 'View History', icon: HistoryIcon, to: '/history', color: 'cyan' },
          ].map(({ label, icon: Icon, to, color }) => (
            <button
              key={to}
              onClick={() => navigate(to)}
              className="flex items-center justify-between gap-3 px-4 py-3 rounded-xl border border-slate-700/50 bg-slate-800/50 hover:bg-slate-800 hover:border-slate-600 transition-colors text-left group"
            >
              <div className="flex items-center gap-3">
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                  color === 'blue' ? 'bg-blue-500/10 text-blue-400' :
                  color === 'violet' ? 'bg-violet-500/10 text-violet-400' :
                  'bg-cyan-500/10 text-cyan-400'
                }`}>
                  <Icon className="w-4 h-4" />
                </div>
                <span className="text-sm font-medium text-slate-300 group-hover:text-slate-100 transition-colors">
                  {label}
                </span>
              </div>
              <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-slate-300 transition-colors" />
            </button>
          ))}
        </div>
      </div>

      {/* Recent activity */}
      <div>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-slate-300">Recent Documentation</h3>
          <button
            onClick={() => navigate('/history')}
            className="text-xs text-blue-400 hover:text-blue-300 transition-colors"
          >
            View all →
          </button>
        </div>

        {recentHistory.length === 0 ? (
          <EmptyState
            title="No documentation yet"
            description="Generate documentation for a repository to see activity here."
          />
        ) : (
          <div className="rounded-xl border border-slate-700/50 overflow-hidden">
            {recentHistory.map((record, idx) => (
              <div
                key={record.id}
                className={`flex items-center gap-4 px-4 py-3 ${
                  idx < recentHistory.length - 1 ? 'border-b border-slate-700/30' : ''
                } hover:bg-slate-800/30 transition-colors`}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-medium text-blue-400 font-mono truncate">
                      {record.function_name}
                    </span>
                    <span className="text-xs text-slate-500 truncate">{record.repository}</span>
                  </div>
                  <p className="text-xs text-slate-500 truncate mt-0.5">{record.file_path}</p>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  {record.final_status && <StatusBadge status={record.final_status} size="xs" />}
                  <span className="text-xs text-slate-600">{formatDate(record.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
