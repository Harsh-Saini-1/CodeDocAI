import { useState } from 'react';
import { Copy, Check, ChevronDown, ChevronUp, FileCode, Hash } from 'lucide-react';
import StatusBadge from '../common/StatusBadge';
import { formatScore } from '../../utils/formatters';

function VerificationDetails({ verification }) {
  if (!verification) return null;
  return (
    <div className="mt-3 p-3 rounded-lg bg-slate-900/70 border border-slate-700/50 text-xs space-y-1.5">
      <p className="font-semibold text-slate-300 mb-2">Verification Details</p>
      {verification.reason && (
        <p className="text-slate-400">
          <span className="text-slate-300 font-medium">Reason: </span>
          {verification.reason}
        </p>
      )}
      {verification.issues?.length > 0 && (
        <div>
          <p className="text-slate-300 font-medium mb-1">Issues:</p>
          <ul className="list-disc list-inside space-y-0.5">
            {verification.issues.map((issue, i) => (
              <li key={i} className="text-amber-400">{issue}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function ValidationDetails({ validation }) {
  if (!validation) return null;
  return (
    <div className="mt-2 p-3 rounded-lg bg-slate-900/70 border border-slate-700/50 text-xs space-y-1.5">
      <p className="font-semibold text-slate-300 mb-2">Validation Details</p>
      <p className="text-slate-400">
        <span className="text-slate-300 font-medium">Valid: </span>
        {validation.is_valid ? '✓ Yes' : '✗ No'}
      </p>
      {validation.warnings?.length > 0 && (
        <div>
          <p className="text-slate-300 font-medium mb-1">Warnings:</p>
          <ul className="list-disc list-inside space-y-0.5">
            {validation.warnings.map((w, i) => (
              <li key={i} className="text-amber-400">{w}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default function DocumentationCard({ suggestion }) {
  const [copied, setCopied] = useState(false);
  const [expanded, setExpanded] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(suggestion.docstring || '').then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  };

  return (
    <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4 space-y-3">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 flex-wrap">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-sm font-semibold text-blue-400 font-mono">
              {suggestion.function}
            </span>
            {suggestion.final_status && (
              <StatusBadge status={suggestion.final_status} />
            )}
            {suggestion.quality_status && (
              <StatusBadge status={suggestion.quality_status} />
            )}
            {suggestion.file_type && (
              <StatusBadge status={suggestion.file_type} size="xs" />
            )}
          </div>
          <div className="flex items-center gap-3 mt-1 text-xs text-slate-500">
            {suggestion.file && (
              <span className="flex items-center gap-1">
                <FileCode className="w-3 h-3" />
                {suggestion.file}
              </span>
            )}
            {suggestion.line && (
              <span className="flex items-center gap-1">
                <Hash className="w-3 h-3" />
                Line {suggestion.line}
              </span>
            )}
            {suggestion.verification?.quality_score != null && (
              <span className="text-blue-400">
                Model score · {formatScore(suggestion.verification.quality_score)}
              </span>
            )}
            {suggestion.revision_attempts != null && (
              <span>Revisions: {suggestion.revision_attempts}</span>
            )}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleCopy}
            className="flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg border border-slate-600 text-slate-400 hover:text-slate-200 hover:border-slate-500 transition-colors"
            title="Copy docstring"
          >
            {copied ? <Check className="w-3 h-3 text-emerald-400" /> : <Copy className="w-3 h-3" />}
            {copied ? 'Copied' : 'Copy'}
          </button>
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg border border-slate-600 text-slate-400 hover:text-slate-200 hover:border-slate-500 transition-colors"
          >
            {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            {expanded ? 'Collapse' : 'Details'}
          </button>
        </div>
      </div>

      {suggestion.issue_type && <div className="space-y-2 text-xs">
        <p className="text-amber-300 capitalize">{suggestion.severity} · {suggestion.issue_type} {suggestion.cached && '· cached review'}</p>
        <p className="text-slate-400">Before</p>
        <pre className="whitespace-pre-wrap break-words bg-slate-950 rounded-lg p-3">{suggestion.original_docstring || 'No docstring'}</pre>
        <p className="text-slate-400">Proposed docstring</p>
      </div>}
      {suggestion.docstring && (
        <pre className="text-xs text-slate-300 bg-slate-900/60 rounded-lg p-3 overflow-x-auto whitespace-pre-wrap font-mono leading-relaxed border border-slate-700/40">
          {`"""\n${suggestion.docstring}\n"""`}
        </pre>
      )}

      {suggestion.patch && <details className="text-sm">
        <summary className="cursor-pointer text-blue-300">Review patch</summary>
        <pre className="my-3 text-xs bg-slate-950 p-4 overflow-auto">{suggestion.patch}</pre>
        <button className="rounded-lg px-3 py-2 bg-blue-600 text-white" onClick={()=>{
          const link=document.createElement('a');
          link.href=URL.createObjectURL(new Blob([suggestion.patch],{type:'text/plain'}));
          link.download=suggestion.function+'-'+suggestion.line+'.patch';
          link.click();
          setTimeout(()=>URL.revokeObjectURL(link.href),1000);
        }}>Approve and download patch</button>
      </details>}
      {expanded && (
        <div>
          <ValidationDetails validation={suggestion.validation} />
          <VerificationDetails verification={suggestion.verification} />
        </div>
      )}
    </div>
  );
}
