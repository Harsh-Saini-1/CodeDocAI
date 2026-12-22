import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Head, Card, Table, Drawer, Badge, Select, ErrorBox, Loading } from '../ui';
import { useFetch, jobLink, date } from '../data';
import { useSpace } from '../workspace';
import { targetLink, languageName } from '../data';
function Detail({ item, close }) {
  const { job, name, file, line, issue, review: r } = item;
  const { data, error } = useFetch(r ? '/api/jobs/' + r.job.id : null);
  const s = data?.result?.suggestions?.[r?.index];
  return (
    <Drawer title={name + '()'} close={close}>
      <p>
        {job.repo} · {languageName(item.language)} · {file} · line {line}
      </p>
      <Badge tone={issue === 'stale' ? 'bad' : 'warn'}>
        {issue === 'stale' ? 'High · Outdated' : 'Medium · Missing'}
      </Badge>
      {item.warnings?.map((w) => (
        <p key={w}>{w}</p>
      ))}
      <p>
        {issue === 'stale'
          ? 'Align parameter names and exception claims with the function.'
          : 'Add a summary and document parameters, return values and raised exceptions where applicable.'}
      </p>
      {r ? (
        <>
          <h3>Latest matching suggestion</h3>
          <small>
            Matched by file, function and line · {date(r.job.created)}. Check the source before
            applying.
          </small>
          {error ? (
            <ErrorBox error={error} />
          ) : s ? (
            <>
              <pre>{s.docstring}</pre>
              <p>{s.verification.reason}</p>
              <Link className="btn primary" to={jobLink(r.job) + '&index=' + r.index}>
                Review in studio
              </Link>
            </>
          ) : (
            <Loading />
          )}
        </>
      ) : item.supported === false ? (
        <p>Manual review required for destructured parameters.</p>
      ) : (
        <Link className="btn primary" to={targetLink(job.repo, item)}>
          Generate suggestion
        </Link>
      )}
    </Drawer>
  );
}
export default function Issues() {
  const { issues, stale, missing, reviews, repo, repos, select } = useSpace();
  const [query, search] = useState(''),
    [level, filter] = useState(''),
    [file, choose] = useState(''),
    [current, open] = useState(null),
    [tab, set] = useState('issues');
  const suggestions = tab === 'reviews';
  const list = suggestions
    ? reviews.map((r) => ({ ...r, review: r }))
    : issues.map((i) => ({
        ...i,
        review: reviews.find(
          (r) =>
            r.job.repo === i.job.repo &&
            r.file === i.file &&
            r.line === i.line &&
            r.name === i.name,
        ),
      }));
  const rows = list.filter(
    (i) =>
      (!level || i.issue === level) &&
      (!file || i.file === file) &&
      (i.file + i.name + i.job.repo).toLowerCase().includes(query.toLowerCase()),
  );
  return (
    <>
      <Head
        title="Issues & suggestions"
        desc="Issues reflect scanned source. A generated suggestion does not change the repository."
      />
      <div className="row">
        {[
          ['issues', 'Scan issues'],
          ['reviews', 'Suggestions'],
        ].map(([v, label]) => (
          <button
            key={v}
            aria-pressed={tab === v}
            onClick={() => {
              set(v);
              choose('');
            }}
          >
            {label}
          </button>
        ))}
      </div>
      <Card className="stack">
        <div className="filters">
          <input
            type="search"
            aria-label="Search issues"
            placeholder="Search functions or files"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
          <Select
            label="Severity"
            options={[
              ['', 'All severities'],
              ['stale', 'High · Outdated'],
              ['missing', 'Medium · Missing'],
            ]}
            value={level}
            onChange={filter}
          />
          <Select
            label="Filter repository"
            options={[['', 'All repositories'], ...repos]}
            value={repo}
            onChange={(v) => {
              select(v);
              choose('');
            }}
          />
          <Select
            label="File"
            options={[['', 'All files'], ...new Set(list.map((i) => i.file))]}
            value={file}
            onChange={choose}
          />
        </div>
        {!suggestions && issues.length < missing + stale && (
          <small>
            Showing up to 1,000 recent issues. Open individual scans for the full results.
          </small>
        )}
        <Table
          headers={['Function', 'Repository', 'Severity', 'Static', 'Verifier', '']}
          rows={rows.map((i) => [
            <>
              <code>{i.name}</code>
              <small>
                {i.file} · {i.line}
              </small>
            </>,
            i.job.repo,
            <Badge key="issue" tone={i.issue === 'stale' ? 'bad' : 'warn'}>
              {i.issue === 'stale' ? 'High · Outdated' : 'Medium · Missing'}
            </Badge>,
            i.review ? (i.review.valid ? 'Passed' : 'Failed') : '—',
            i.review ? (i.review.verified ? 'Approved' : 'Review') : '—',
            <button key="inspect" onClick={() => open(i)}>
              Inspect
            </button>,
          ])}
        />
      </Card>
      {current && <Detail item={current} close={() => open(null)} />}
    </>
  );
}
