import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import StatusBadge from '../common/StatusBadge';
import { formatDate, formatScore } from '../../utils/formatters';

function ExpandedRow({ record }) {
  const validation = record.validation_result;
  const verification = record.verification_result;

  return (
    <tr className="bg-slate-900/40">
      <td colSpan={9} className="px-4 py-3">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          {/* Docstring */}
          {record.docstring && (
            <div className="col-span-full">
              <p className="text-slate-300 font-semibold mb-1">Docstring</p>
              <pre className="text-slate-400 bg-slate-800 rounded p-2 overflow-x-auto whitespace-pre-wrap font-mono text-xs leading-relaxed border border-slate-700">
                {record.docstring}
              </pre>
            </div>
          )}
          {/* Validation */}
          {validation && Object.keys(validation).length > 0 && (
            <div>
              <p className="text-slate-300 font-semibold mb-1">Validation</p>
              <div className="space-y-1 text-slate-400">
                <p>Valid: {validation.is_valid ? '✓ Yes' : '✗ No'}</p>
                {validation.warnings?.map((w, i) => (
                  <p key={i} className="text-amber-400">⚠ {w}</p>
                ))}
              </div>
            </div>
          )}
          {/* Verification */}
          {verification && Object.keys(verification).length > 0 && (
            <div>
              <p className="text-slate-300 font-semibold mb-1">Verification</p>
              <div className="space-y-1 text-slate-400">
                {verification.approved != null && (
                  <p>Approved: {verification.approved ? '✓ Yes' : '✗ No'}</p>
                )}
                {verification.reason && <p>{verification.reason}</p>}
                {verification.issues?.map((issue, i) => (
                  <p key={i} className="text-amber-400">• {issue}</p>
                ))}
              </div>
            </div>
          )}
        </div>
      </td>
    </tr>
  );
}

export default function DocumentationTable({ records }) {
  const [expandedId, setExpandedId] = useState(null);

  if (!records || records.length === 0) return null;

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-700/50">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-slate-800/60 border-b border-slate-700/50">
            {['ID', 'Repository', 'File', 'Function', 'Score', 'Status', 'Quality', 'Revisions', 'Created'].map((h) => (
              <th key={h} className="text-left text-xs font-semibold text-slate-400 uppercase tracking-wide px-4 py-3 whitespace-nowrap">
                {h}
              </th>
            ))}
            <th className="px-4 py-3" />
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <>
              <tr
                key={record.id}
                className="border-b border-slate-700/30 hover:bg-slate-800/30 transition-colors"
              >
                <td className="px-4 py-3 text-slate-500 font-mono text-xs">{record.id}</td>
                <td className="px-4 py-3 text-slate-300 font-medium max-w-[120px] truncate">{record.repository}</td>
                <td className="px-4 py-3 text-slate-400 font-mono text-xs max-w-[180px] truncate" title={record.file_path}>{record.file_path}</td>
                <td className="px-4 py-3 text-blue-400 font-mono text-xs font-medium">{record.function_name}</td>
                <td className="px-4 py-3 text-slate-300">
                  {record.verification_result?.quality_score != null
                    ? formatScore(record.verification_result.quality_score)
                    : '—'}
                </td>
                <td className="px-4 py-3">
                  {record.final_status ? <StatusBadge status={record.final_status} /> : '—'}
                </td>
                <td className="px-4 py-3">
                  {record.quality_status ? <StatusBadge status={record.quality_status} /> : '—'}
                </td>
                <td className="px-4 py-3 text-center text-slate-400">{record.revision_attempts ?? '—'}</td>
                <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">{formatDate(record.created_at)}</td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => setExpandedId(expandedId === record.id ? null : record.id)}
                    className="text-slate-500 hover:text-slate-300 transition-colors"
                  >
                    {expandedId === record.id ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                  </button>
                </td>
              </tr>
              {expandedId === record.id && <ExpandedRow key={`exp-${record.id}`} record={record} />}
            </>
          ))}
        </tbody>
      </table>
    </div>
  );
}
