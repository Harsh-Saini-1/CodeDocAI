import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Copy, Download, RefreshCw, FileCode2 } from 'lucide-react';
import Prism from 'prismjs';
import 'prismjs/components/prism-python';
import 'prismjs/components/prism-typescript';
import 'prismjs/components/prism-java';
import { targetLink, languageName } from '../data';
import { Run } from './AnalyzeRepository';
import { Card, Empty, Badge, Drawer } from '../ui';
import { useSpace } from '../workspace';
function Source({ s }) {
  const lang = s.language || 'python';
  const code = Prism.highlight(s.source, Prism.languages[lang] || Prism.languages.plain, lang);
  return (
    <div className="source">
      <pre aria-hidden>
        {s.source
          .split('\n')
          .map((_, i) => i + s.line)
          .join('\n')}
      </pre>
      <pre dangerouslySetInnerHTML={{ __html: code }} />
    </div>
  );
}
function download(name, text) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain' }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1200);
}
export function Review({ s, repo }) {
  const { notify } = useSpace();
  const [patch, open] = useState(false);
  const v = s.verification;
  return (
    <div className="stack">
      <div className="row flex-wrap">
        <Badge tone={s.final_status === 'approved' ? 'good' : 'warn'}>
          {s.final_status === 'approved' ? 'Approved' : 'Needs revision'}
        </Badge>
        {s.cached && <Badge>Cached</Badge>}
        <b>{v.quality_score}/100 · model estimate</b>
      </div>
      <pre>{s.docstring}</pre>
      <div className="row flex-wrap">
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(s.docstring);
              notify('Docstring copied');
            } catch {
              notify('Clipboard unavailable. Select and copy the text manually.');
            }
          }}
        >
          <Copy />
          Copy
        </button>
        <button onClick={() => download(s.function + '.txt', s.docstring)}>
          <Download />
          Text
        </button>
        <Link className="btn" to={targetLink(repo, s, true)}>
          <RefreshCw />
          Regenerate
        </Link>
      </div>
      <details open>
        <summary>Verification details</summary>
        <div className="stack mt-3">
          <b>Static validation · {s.validation.is_valid ? 'Passed' : 'Failed'}</b>
          {s.validation.warnings?.map((w) => (
            <p key={w}>{w}</p>
          ))}
          <b>Gemini · {v.approved ? 'Approved' : 'Review required'}</b>
          <p>{v.reason}</p>
          {v.issues?.map((i) => (
            <p key={i}>{i}</p>
          ))}
          <small>Revision attempts · {s.revision_attempts} / 2</small>
        </div>
      </details>
      {s.patch && (
        <button className="primary" onClick={() => open(true)}>
          Review patch
        </button>
      )}
      {patch && (
        <Drawer title="Review patch" close={() => open(false)}>
          <pre>{s.patch}</pre>
          <button
            className="primary"
            onClick={() => {
              download(s.function + '-' + s.line + '.patch', s.patch);
              open(false);
            }}
          >
            Approve and download
          </button>
        </Drawer>
      )}
    </div>
  );
}
function Studio({ result: r }) {
  const [params] = useSearchParams();
  const [index, set] = useState(Number(params.get('index')) || 0);
  const s = r.suggestions[index] || r.suggestions[0];
  if (!s)
    return <Empty>No suggestions returned. Check scan errors and the selected file scope.</Empty>;
  return (
    <>
      {r.usage && (
        <small>
          {r.usage.model} · {r.usage.calls} calls · {r.usage.tokens} reported tokens ·{' '}
          {r.usage.latency_ms} ms
        </small>
      )}
      <div className="studio">
        <Card title="Functions">
          <div className="tree">
            {[...new Set(r.suggestions.map((x) => x.file))].map((f) => (
              <div key={f}>
                <b className="row">
                  <FileCode2 />
                  {f}
                </b>
                {r.suggestions.map(
                  (x, i) =>
                    x.file === f && (
                      <button className={x === s ? 'chosen' : ''} key={i} onClick={() => set(i)}>
                        {x.function} · {x.line}
                      </button>
                    ),
                )}
              </div>
            ))}
          </div>
        </Card>
        <Card title={s.function + '()'}>
          <Badge tone="warn">{s.issue_type === 'stale' ? 'Outdated' : 'Missing'}</Badge>
          <h3 className="my-4">Existing documentation</h3>
          {s.original_docstring ? (
            <pre>{s.original_docstring}</pre>
          ) : (
            <p>No documentation present.</p>
          )}
          {s.source && (
            <>
              <h3 className="my-4">Source · {languageName(s.language)}</h3>
              <Source s={s} />
            </>
          )}
        </Card>
        <Card title={'Suggested ' + (s.style || 'docstring')}>
          <Review key={index} s={s} repo={r.repository} />
        </Card>
      </div>
    </>
  );
}
export default function Generate() {
  const { repo } = useSpace();
  return (
    <Run key={repo} generate>
      {(r) => <Studio result={r} />}
    </Run>
  );
}
