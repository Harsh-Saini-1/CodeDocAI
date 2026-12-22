import { useState, useEffect, useCallback } from 'react';
import { RefreshCw, Search, Filter } from 'lucide-react';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import DocumentationTable from '../components/documentation/DocumentationTable';
import { getDocumentationHistory } from '../services/documentationService';

export default function DocumentationHistory() {
  const [records, setRecords] = useState([]);
  const [totalRecords, setTotalRecords] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters
  const [repositoryFilter, setRepositoryFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getDocumentationHistory(
        repositoryFilter || undefined,
        statusFilter || undefined
      );
      setRecords(data.documentation || []);
      setTotalRecords(data.total_records ?? 0);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [repositoryFilter, statusFilter]);

  useEffect(() => { loadHistory(); }, [loadHistory]);

  // Local search filter (function name / file path)
  const filteredRecords = searchQuery
    ? records.filter(
        (r) =>
          r.function_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          r.file_path?.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : records;

  // Collect unique repositories from loaded data for the filter dropdown
  const uniqueRepos = [...new Set(records.map((r) => r.repository).filter(Boolean))];

  return (
    <div className="space-y-5 max-w-7xl">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div>
          <h2 className="text-xl font-bold text-slate-100">Documentation History</h2>
          <p className="text-sm text-slate-400 mt-1">
            All generated documentation records stored in the database.
          </p>
        </div>
        <button
          onClick={loadHistory}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 rounded-lg border border-slate-600 text-slate-400 hover:text-slate-200 hover:border-slate-500 text-sm transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4 flex flex-wrap gap-3 items-end">
        {/* Search */}
        <div className="flex-1 min-w-48">
          <label className="block text-xs text-slate-400 font-semibold uppercase tracking-wide mb-1.5">
            Search
          </label>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-500" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Function or file path..."
              className="w-full pl-8 pr-3 py-2 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500/40 transition-colors"
            />
          </div>
        </div>

        {/* Repository filter */}
        <div className="min-w-40">
          <label className="block text-xs text-slate-400 font-semibold uppercase tracking-wide mb-1.5">
            Repository
          </label>
          <select
            value={repositoryFilter}
            onChange={(e) => setRepositoryFilter(e.target.value)}
            className="w-full px-3 py-2 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/40 transition-colors"
          >
            <option value="">All Repositories</option>
            {uniqueRepos.map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </div>

        {/* Status filter */}
        <div className="min-w-40">
          <label className="block text-xs text-slate-400 font-semibold uppercase tracking-wide mb-1.5">
            Status
          </label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full px-3 py-2 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/40 transition-colors"
          >
            <option value="">All Statuses</option>
            <option value="approved">Approved</option>
            <option value="needs_revision">Needs Revision</option>
          </select>
        </div>

        <button
          onClick={loadHistory}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 disabled:text-slate-500 text-white text-sm font-medium transition-colors"
        >
          <Filter className="w-3.5 h-3.5" />
          Apply
        </button>
      </div>

      {/* Stats */}
      {!loading && !error && (
        <p className="text-xs text-slate-500">
          Showing {filteredRecords.length} of {totalRecords} records
          {searchQuery ? ` matching "${searchQuery}"` : ''}
        </p>
      )}

      {loading && <Loading message="Loading documentation history..." />}
      {error && <ErrorMessage message={error} onRetry={loadHistory} />}

      {!loading && !error && filteredRecords.length === 0 && (
        <EmptyState
          title="No records found"
          description={
            repositoryFilter || statusFilter || searchQuery
              ? 'Try adjusting your filters.'
              : 'Generate documentation for a repository to see records here.'
          }
        />
      )}

      {!loading && !error && filteredRecords.length > 0 && (
        <DocumentationTable records={filteredRecords} />
      )}
    </div>
  );
}
