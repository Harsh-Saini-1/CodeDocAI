import { Coverage } from '../components/Scans';
import { useState } from 'react';
import { FolderSearch, AlertCircle, Files, FunctionSquare, Box, FileCode } from 'lucide-react';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import MetricCard from '../components/common/MetricCard';
import StatusBadge from '../components/common/StatusBadge';
import { analyzeRepository } from '../services/repositoryService';

export default function AnalyzeRepository() {
  const [repoPath, setRepoPath] = useState('');
  const [fileType, setFileType] = useState('all');
  const [phase,setPhase] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!repoPath.trim()) return;

    setPhase('Submitting…');
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await analyzeRepository(repoPath.trim(), fileType, setPhase);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-slate-100">Analyze Repository</h2>
        <p className="text-sm text-slate-400 mt-1">
          Scan a Python repository to discover files, functions, and classes.
        </p>
      </div>

      {/* Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-5 space-y-4"
      >
        <div>
          <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-1.5">
            Public GitHub repository URL <span className="text-red-400">*</span>
          </label>
          <input
            type="text"
            value={repoPath}
            onChange={(e) => setRepoPath(e.target.value)}
            placeholder="https://github.com/owner/repository"
            required
            className="w-full px-3 py-2.5 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500/50 transition-colors"
          />
          <p className="mt-1 text-xs text-slate-500">Public GitHub repositories only. Code is scanned without executing it.</p>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-1.5">
            File Type
          </label>
          <div className="flex gap-3">
            {[
              { value: 'all', label: 'All Files' },
              { value: 'application', label: 'Application Only' },
              { value: 'tests', label: 'Tests Only' },
            ].map(({ value, label }) => (
              <label key={value} className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="fileType"
                  value={value}
                  checked={fileType === value}
                  onChange={(e) => setFileType(e.target.value)}
                  className="accent-blue-500"
                />
                <span className="text-sm text-slate-300">{label}</span>
              </label>
            ))}
          </div>
        </div>

        <button
          type="submit"
          disabled={loading || !repoPath.trim()}
          className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 disabled:text-slate-500 text-white text-sm font-semibold transition-colors"
        >
          <FolderSearch className="w-4 h-4" />
          {loading ? 'Analyzing...' : 'Analyze Repository'}
        </button>
      </form>

      {/* Loading */}
      {loading && <Loading message={phase} />}

      {/* Error */}
      {error && <ErrorMessage message={error} />}

      {/* Results */}
      {result && !loading && (
        <div className="space-y-5">
          <div className="flex items-center gap-2">
            <h3 className="text-base font-semibold text-slate-100">Analysis Results</h3>
            <span className="text-sm text-slate-400">— {result.repository}</span>
            <StatusBadge status={fileType} />
          </div>

          {/* Summary metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <MetricCard
              title="Total Files"
              value={result.summary?.total_files ?? result.files?.length ?? 0}
              icon={Files}
              color="blue"
            />
            <MetricCard
              title="Total Functions"
              value={result.summary?.total_functions ?? result.functions?.length ?? 0}
              icon={FunctionSquare}
              color="violet"
            />
            <MetricCard
              title="Total Classes"
              value={result.summary?.total_classes ?? result.classes?.length ?? 0}
              icon={Box}
              color="cyan"
            />
            <MetricCard
              title="Documented Fns"
              value={result.summary?.documented_functions ?? '—'}
              subtitle={`of ${result.summary?.total_functions ?? '?'} total`}
              icon={FileCode}
              color="emerald"
            />
          </div>

          <Coverage result={result}/>
          {result.summary && (
            <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
              <h4 className="text-sm font-semibold text-slate-300 mb-3">Summary Details</h4>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-y-2 gap-x-6 text-sm">
                {[
                  ['Application Files', result.summary.application_files],
                  ['Test Files', result.summary.test_files],
                  ['Undocumented Functions', result.summary.undocumented_functions],
                  ['Documented Classes', result.summary.documented_classes],
                  ['Undocumented Classes', result.summary.undocumented_classes],
                ].map(([label, val]) => (
                  <div key={label} className="flex justify-between gap-2">
                    <span className="text-slate-400">{label}</span>
                    <span className="text-slate-200 font-medium">{val ?? '—'}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Files list */}
          {result.files?.length > 0 && (
            <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
              <h4 className="text-sm font-semibold text-slate-300 mb-3">
                Detected Files ({result.files.length})
              </h4>
              <div className="max-h-60 overflow-y-auto space-y-1">
                {result.files.map((f) => (
                  <div key={f} className="flex items-center gap-2 text-xs text-slate-400 font-mono">
                    <FileCode className="w-3 h-3 text-blue-400 flex-shrink-0" />
                    {f}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Errors */}
          {result.errors?.length > 0 && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
              <h4 className="text-sm font-semibold text-amber-400 mb-2 flex items-center gap-2">
                <AlertCircle className="w-4 h-4" />
                Parse Errors ({result.errors.length})
              </h4>
              <div className="space-y-1">
                {result.errors.map((e, i) => (
                  <p key={i} className="text-xs text-amber-300 font-mono">
                    {e.file}: {e.error}
                  </p>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
