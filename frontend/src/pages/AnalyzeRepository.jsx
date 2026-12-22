import { targetLink, languageName } from '../data';
import { useState, useEffect } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Github,
  ScanLine,
  Braces,
  Boxes,
  BookOpen,
  Files,
  FileCode2,
  Folder,
  LoaderCircle,
  ArrowRight,
} from 'lucide-react';
import { Card, Head, Table, Badge, Select, Stats, Loading, ErrorBox } from '../ui';
import { coverage, repoUrl, useFetch } from '../data';
import { sections, useSpace } from '../workspace';
import { apiFetch } from '../services/api';
export function Run({ generate = false, children }) {
  const [params] = useSearchParams(),
    id = params.get('job'),
    file = params.get('file');
  const { repo, scope, refresh, select } = useSpace();
  const chosen = params.get('repo') || repo;
  const [url, setUrl] = useState(chosen ? repoUrl(chosen) : ''),
    [type, setType] = useState(file ? 'all' : scope);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState('');
  const nav = useNavigate(),
    path = generate ? '/generate' : '/analyze';
  const {
    data,
    error: failed,
    retry,
  } = useFetch(id ? '/api/jobs/' + encodeURIComponent(id) : null);
  const waiting = data && ['queued', 'running'].includes(data.state);
  useEffect(() => {
    if (waiting) {
      const timer = setTimeout(retry, 2100);
      return () => clearTimeout(timer);
    }
    if (data) refresh();
  }, [data, waiting, retry, refresh]);
  async function submit(e) {
    e.preventDefault();
    const form = new FormData(e.currentTarget),
      body = { repo_path: url.trim(), file_type: type };
    if (generate)
      Object.assign(body, {
        max_items: file ? 1 : Number(form.get('limit')),
        consent: form.has('consent'),
        include_existing: !!file || form.has('existing'),
      });
    if (file)
      Object.assign(body, {
        target_file: file,
        target_name: params.get('name'),
        target_line: Number(params.get('line')),
        regenerate: params.has('fresh'),
      });
    setError('');
    setBusy(true);
    try {
      const job = await apiFetch('/api/jobs/' + (generate ? 'generate' : 'analyze'), {
        method: 'POST',
        body: JSON.stringify(body),
      });
      select('');
      refresh();
      nav(path + '?job=' + job.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  const title = generate ? 'Documentation generator' : 'New analysis';
  if (id)
    return (
      <>
        <Head
          title={generate ? 'Documentation studio' : 'Analysis results'}
          desc={data?.result?.repository || 'Repository job'}
        >
          <Link to={path} className="btn">
            {title}
          </Link>
        </Head>
        {failed ? (
          <ErrorBox error={failed} retry={retry} />
        ) : !data || waiting ? (
          <Loading label={data?.phase || 'Preparing results…'} />
        ) : data.state === 'failed' ? (
          <ErrorBox error={data.result.detail} />
        ) : (
          <>
            {data.result.errors?.map((e, i) => (
              <ErrorBox key={i} error={e.file + ' · ' + e.error} />
            ))}
            {children(data.result)}
          </>
        )}
      </>
    );
  return (
    <>
      <Head
        title={title}
        desc={
          generate
            ? 'Review language-specific documentation for public functions and methods.'
            : 'Inspect documentation coverage without executing repository code.'
        }
      />
      <div className="duo">
        <Card title="Public repository">
          <form onSubmit={submit} className="stack">
            <label>
              GitHub repository URL
              <input
                key={chosen}
                type="url"
                name="url"
                required
                readOnly={!!file}
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://github.com/owner/repository"
              />
            </label>
            {file ? (
              <div className="notice">
                <b>{params.get('name')}()</b>
                <p>
                  {file} · line {params.get('line')}
                </p>
                {params.has('fresh') && 'A fresh review will skip the saved result.'}
              </div>
            ) : (
              <label>
                Files to analyze
                <Select
                  label="Files to analyze"
                  options={sections}
                  value={type}
                  onChange={setType}
                />
              </label>
            )}
            {generate && (
              <>
                {!file && (
                  <>
                    <label>
                      Maximum functions
                      <input
                        required
                        type="number"
                        name="limit"
                        min="1"
                        max="10"
                        defaultValue="1"
                      />
                    </label>
                    <label className="row">
                      <input name="existing" type="checkbox" defaultChecked />
                      Include stale documentation
                    </label>
                  </>
                )}
                <label className="check">
                  <input type="checkbox" name="consent" required />I have permission to send this
                  public, non-confidential code to Gemini and store the reviewed functions in my
                  scan history. Free-tier submissions may be used to improve Google products.
                </label>
              </>
            )}
            <ErrorBox error={error} />
            <button disabled={busy} className="primary self-start">
              {busy ? <LoaderCircle className="spin" /> : <ScanLine />}
              {busy
                ? 'Submitting…'
                : generate
                  ? params.has('fresh')
                    ? 'Regenerate suggestion'
                    : 'Generate documentation'
                  : 'Scan repository'}
            </button>
          </form>
        </Card>
        <Card title="Scan details">
          <div className="stack">
            <b className="row">
              <Github />
              {url.replace(/^https:\/\/github.com\//i, '') || 'No repository selected'}
            </b>
            <p>Default branch · Python, JavaScript, TypeScript and Java</p>
            <p>Up to 500 files, 256 KB per file and 12 MB of source.</p>
            <hr />
            <p>
              {generate
                ? 'Each function gets static checks, an independent Gemini review and up to two revisions. Export patches only after review.'
                : 'No source is sent to Gemini during analysis. You can generate a suggestion for a specific issue after scanning.'}
            </p>
          </div>
        </Card>
      </div>
    </>
  );
}
function Tree({ files, choose, current }) {
  const tree = new Map();
  for (const file of files) {
    const parts = file.replaceAll('\\', '/').split('/');
    let node = tree;
    parts.forEach((part, i) => {
      if (!node.has(part)) node.set(part, i === parts.length - 1 ? file : new Map());
      node = node.get(part);
    });
  }
  const build = (map) =>
    Array.from(map, ([name, value]) =>
      typeof value === 'string' ? (
        <button
          key={name}
          className={current === value ? 'chosen' : ''}
          onClick={() => choose(value)}
        >
          <FileCode2 />
          {name}
        </button>
      ) : (
        <details open key={name}>
          <summary>
            <Folder />
            {name}
          </summary>
          <div className="pl-3">{build(value)}</div>
        </details>
      ),
    );
  return (
    <div className="tree">
      <button className={!current ? 'chosen' : ''} onClick={() => choose('')}>
        All files
      </button>
      {build(tree)}
    </div>
  );
}
function Results({ result: r }) {
  const [query, search] = useState(''),
    [file, set] = useState(''),
    [kind, filter] = useState('');
  const [language, changeLanguage] = useState('');
  const s = r.summary;
  const rows = [
    ...r.functions.map((f) => ({ ...f, kind: 'Function' })),
    ...r.classes.map((c) => ({ ...c, kind: 'Class' })),
  ].filter(
    (f) =>
      (!file || f.file === file) &&
      (!language || f.language === language) &&
      (!kind || kind === f.kind) &&
      (f.name + ' ' + f.file).toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <>
      <Stats
        items={[
          [Files, 'Files', s.total_files],
          [Braces, 'Functions', s.total_functions],
          [Boxes, 'Classes', s.total_classes],
          [BookOpen, 'Coverage', coverage(s)],
        ]}
      />
      <div className="row flex-wrap" role="group" aria-label="Filter symbols by language">
        <button aria-pressed={!language} onClick={() => changeLanguage('')}>
          All languages
        </button>
        {Object.entries(s.languages || {}).map(([key, n]) => (
          <button
            key={key}
            aria-pressed={language === key}
            onClick={() => {
              changeLanguage(key);
              set('');
            }}
          >
            {languageName(key)} · {n} {n === 1 ? 'file' : 'files'}
          </button>
        ))}
      </div>
      <div className="split">
        <Card title="File tree">
          <Tree
            files={r.files}
            current={file}
            choose={(value) => {
              set(value);
              changeLanguage('');
            }}
          />
        </Card>
        <Card
          title="Symbols"
          action={
            <Select
              label="Symbol type"
              options={[['', 'All symbols'], 'Function', 'Class']}
              value={kind}
              onChange={filter}
            />
          }
        >
          <p className="mb-4">
            {s.undocumented_functions} missing · {s.stale_functions} outdated functions across this
            scan
          </p>
          <input
            className="mb-4"
            type="search"
            aria-label="Search symbols"
            placeholder="Find a function, class or file"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
          <Table
            headers={['Symbol', 'Type', 'Documentation', '']}
            rows={rows.map((f) => [
              <>
                <code>{f.name}</code>
                <small>
                  {f.file} · {f.line}
                </small>
              </>,
              <>
                {f.kind}
                <small>{languageName(f.language)}</small>
              </>,
              <>
                <Badge tone={f.issue === 'stale' ? 'bad' : f.has_docstring ? 'good' : 'warn'}>
                  {f.issue === 'stale' ? 'Outdated' : f.has_docstring ? 'Present' : 'Missing'}
                </Badge>
                {f.warnings?.map((w) => (
                  <small key={w}>{w}</small>
                ))}
              </>,
              f.issue && f.supported !== false && (
                <Link to={targetLink(r.repository, f)}>
                  Generate <ArrowRight />
                </Link>
              ),
            ])}
          />
        </Card>
      </div>
    </>
  );
}
export default function Analysis() {
  const { repo } = useSpace();
  return <Run key={repo}>{(r) => <Results result={r} />}</Run>;
}
