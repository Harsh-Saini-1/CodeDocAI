import { useState, useRef } from 'react';
import { Zap, AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import ErrorMessage from '../components/common/ErrorMessage';
import DocumentationCard from '../components/documentation/DocumentationCard';
import EmptyState from '../components/common/EmptyState';
import { generateDocumentation } from '../services/documentationService';

export default function GenerateDocumentation() {
  const [repoPath, setRepoPath] = useState('');
  const [consent, setConsent] = useState(false);
  const [includeExisting, setIncludeExisting] = useState(true);
  const [maxItems, setMaxItems] = useState(3);
  const [fileType, setFileType] = useState('all');

  const [phase,setPhase] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const submittingRef = useRef(false);

  async function handleSubmit(e) {
    e.preventDefault();
    if (submittingRef.current) return;
    if (!repoPath.trim()) return;

    const parsedMax = parseInt(maxItems, 10);
    if (isNaN(parsedMax) || parsedMax < 1 || parsedMax > 10) {
      setError('Maximum items must be between 1 and 10.');
      return;
    }

    submittingRef.current = true;
    setPhase('Submitting…');
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = await generateDocumentation({
        repoPath: repoPath.trim(),
        consent,
        includeExisting,
        maxItems: parsedMax,
        fileType,
      }, setPhase);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
      submittingRef.current = false;
    }
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h2 className="text-xl font-bold text-slate-100">Generate Documentation</h2>
        <p className="text-sm text-slate-400 mt-1">
          Use the multi-agent AI system to generate, verify, and revise Python docstrings.
        </p>
      </div>

      {/* Form */}
      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-5 space-y-5"
      >
        {/* Repo path */}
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
            disabled={loading}
            className="w-full px-3 py-2.5 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500/50 transition-colors disabled:opacity-50"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div className="rounded-lg border border-slate-700 bg-slate-900/50 p-4">
            <p className="text-xs font-semibold uppercase text-slate-400">AI provider</p>
            <p className="text-sm font-semibold text-slate-100 mt-1">Google Gemini · Cloud</p>
            <p className="mt-1 text-xs text-slate-500">Model configured on the server. No local GPU needed.</p>
          </div>

          {/* Max items */}
          <div>
            <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-1.5">
              Maximum Functions (1–10)
            </label>
            <input
              type="number"
              value={maxItems}
              onChange={(e) => setMaxItems(e.target.value)}
              min={1}
              max={10}
              disabled={loading}
              className="w-full px-3 py-2.5 rounded-lg border border-slate-600 bg-slate-900 text-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500/50 transition-colors disabled:opacity-50"
            />
          </div>
        </div>

        {/* File type */}
        <div>
          <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wide mb-1.5">
            File Type
          </label>
          <div className="flex flex-wrap gap-4">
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
                  disabled={loading}
                  className="accent-blue-500"
                />
                <span className="text-sm text-slate-300">{label}</span>
              </label>
            ))}
          </div>
        </div>

        <label className="flex gap-3 items-start text-sm text-slate-300">
          <input type="checkbox" checked={includeExisting} onChange={e => setIncludeExisting(e.target.checked)} className="mt-1 accent-violet-500" />
          Include existing Google-style docstrings with detected inconsistencies.
        </label>
        <label className="flex gap-3 items-start rounded-lg border border-amber-500/40 bg-amber-500/5 p-3 text-sm text-slate-300">
          <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} required className="mt-1 accent-violet-500" />
          I have permission to send this public, non-confidential source code to Gemini. Free-tier submissions may be used to improve Google's products.
        </label>
        {/* Submit */}
        <button
          type="submit"
          disabled={loading || !repoPath.trim() || !consent}
          className="flex items-center gap-2 px-5 py-2.5 rounded-lg bg-violet-600 hover:bg-violet-500 disabled:bg-slate-700 disabled:text-slate-500 text-white text-sm font-semibold transition-colors"
        >
          {loading ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Zap className="w-4 h-4" />
          )}
          {loading ? 'Generating...' : 'Generate Documentation'}
        </button>
      </form>

      {/* Loading state — honest indeterminate */}
      {loading && (
        <div className="rounded-xl border border-violet-500/30 bg-violet-500/5 p-6 flex flex-col items-center gap-4">
          <Loader2 className="w-10 h-10 animate-spin text-violet-400" />
          <div className="text-center">
            <p className="text-sm font-medium text-violet-300">{phase}</p>
            <p className="text-xs text-slate-500 mt-1">
              The AI agents are analyzing your code, generating docstrings, verifying accuracy, and revising as needed.
              This may take a few minutes depending on the number of functions.
            </p>
          </div>
        </div>
      )}

      {/* Error */}
      {error && !loading && <ErrorMessage message={error} />}

      {/* Results */}
      {result && !loading && (
        <div className="space-y-5">
          {/* Summary */}
          <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4 flex flex-wrap gap-6">
            <div>
              <p className="text-xs text-slate-400 uppercase tracking-wide font-semibold">Repository</p>
              <p className="text-sm font-medium text-slate-200 mt-0.5">{result.repository}</p>
              {result.usage && <p className="text-xs text-slate-400">{result.usage.model} · {result.usage.calls} calls · {result.usage.tokens} reported tokens · {result.usage.latency_ms} ms</p>}
            </div>
            <div>
              <p className="text-xs text-slate-400 uppercase tracking-wide font-semibold">Generated</p>
              <p className="text-sm font-medium text-slate-200 mt-0.5">{result.generated_count} functions</p>
            </div>
            <div>
              <p className="text-xs text-slate-400 uppercase tracking-wide font-semibold">File Type</p>
              <p className="text-sm font-medium text-slate-200 mt-0.5">{result.file_type}</p>
            </div>
            <div>
              <p className="text-xs text-slate-400 uppercase tracking-wide font-semibold">Errors</p>
              <p className="text-sm font-medium text-slate-200 mt-0.5">{result.errors?.length ?? 0}</p>
            </div>
          </div>

          {/* Errors from generation */}
          {result.errors?.length > 0 && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
              <h4 className="text-sm font-semibold text-amber-400 flex items-center gap-2 mb-2">
                <AlertCircle className="w-4 h-4" />
                Generation Errors ({result.errors.length})
              </h4>
              <div className="space-y-1 text-xs font-mono">
                {result.errors.map((e, i) => (
                  <p key={i} className="text-amber-300">
                    {e.file}{e.function ? ` → ${e.function}` : ''}: {e.error}
                  </p>
                ))}
              </div>
            </div>
          )}

          {/* Suggestions */}
          <div>
            <div className="flex items-center gap-2 mb-3">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              <h3 className="text-sm font-semibold text-slate-300">
                Generated Docstrings ({result.suggestions?.length ?? 0})
              </h3>
            </div>
            {result.suggestions?.length === 0 ? (
              <EmptyState
                title="No docstrings generated"
                description="All functions may already have docstrings, or no matching functions were found."
              />
            ) : (
              <div className="space-y-3">
                {result.suggestions.map((s, i) => (
                  <DocumentationCard key={s.database_id ?? i} suggestion={s} />
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
