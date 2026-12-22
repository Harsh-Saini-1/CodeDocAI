import { useState, lazy, Suspense } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  FolderGit2,
  Braces,
  BookOpenCheck,
  CheckCheck,
  TriangleAlert,
  ChartSpline,
  Plus,
  ArrowRight,
  GitBranch,
  Cloud,
  ShieldCheck,
  Cpu,
} from 'lucide-react';
import { Card, Head, Drawer, Empty, Jobs, Stats, Table, Select, ErrorBox, Loading } from '../ui';
import { coverage, date, jobLink, useFetch } from '../data';
import { useSpace, sections } from '../workspace';
const Trends = lazy(() => import('./Trends'));
const scan = (
  <Link className="btn primary" to="/analyze">
    <Plus />
    New analysis
  </Link>
);
export function Metrics() {
  const { jobs, count, coverage, stale, missing, approved, score, latest, reviews } = useSpace();
  return (
    <Stats
      items={[
        [FolderGit2, 'Repositories', new Set(jobs.map((j) => j.repo)).size],
        [Braces, 'Functions analyzed', latest.length ? count : null],
        [BookOpenCheck, 'Coverage', coverage],
        [CheckCheck, 'AI approved', reviews.length ? approved : null],
        [TriangleAlert, 'Open issues', latest.length ? missing + stale : null],
        [ChartSpline, 'Model score', score == null ? null : score + '/100'],
      ]}
    />
  );
}
export default function Dashboard() {
  const { jobs, stale, missing, count, documented, latest } = useSpace();
  return (
    <>
      <Head title="Overview" desc="Documentation health across your latest repository scans.">
        {scan}
      </Head>
      <Metrics />
      <div className="duo">
        <Card title="Documentation trends">
          <Suspense fallback={<Loading />}>
            <Trends />
          </Suspense>
        </Card>
        <Card
          title="Issue severity"
          action={
            <Link to="/issues">
              Review <ArrowRight />
            </Link>
          }
        >
          {!latest.length ? (
            <Empty>Run an analysis to check for issues.</Empty>
          ) : (
            <div className="stack">
              <div className="issueTotal">
                {stale + missing}
                <small> issues</small>
              </div>
              <div className="bar">
                {[stale, missing].map((n, i) => (
                  <i key={i} style={{ width: (100 * n) / (stale + missing || 1) + '%' }} />
                ))}
              </div>
              {[
                ['High · Outdated', stale],
                ['Medium · Missing', missing],
                ['Documented', documented + ' / ' + count],
              ].map(([k, v]) => (
                <div className="spread" key={k}>
                  {k}
                  <b>{v}</b>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
      <Card
        title="Recent scans"
        action={
          <Link to="/history">
            View history <ArrowRight />
          </Link>
        }
      >
        <Jobs jobs={jobs.slice(0, 5)} />
      </Card>
      <Footnote />
    </>
  );
}
export function Footnote() {
  return (
    <small>
      Based on the latest 60 workspace jobs. Coverage and issues use each repository’s latest
      analysis and its selected scope. Model scores are Gemini estimates, not measured accuracy.
    </small>
  );
}
export function Repositories() {
  const { jobs, select } = useSpace();
  return (
    <>
      <Head title="Repositories" desc="Public GitHub repositories in your recent activity.">
        {scan}
      </Head>
      <Card>
        <Table
          headers={['Repository', 'Latest activity', 'Files', 'Coverage', 'Actions']}
          rows={[...new Set(jobs.map((j) => j.repo))].map((r) => {
            const recent = jobs.find((j) => j.repo === r),
              s = jobs.find((j) => j.repo === r && j.summary);
            return [
              <Link key="repo" to="/" onClick={() => select(r)}>
                {r}
              </Link>,
              date(recent.created),
              s?.summary.total_files ?? '—',
              coverage(s?.summary),
              <div key="actions" className="row">
                {s && <Link to={jobLink(s)}>Results</Link>}
                <Link to="/analyze" onClick={() => select(r)}>
                  Scan
                </Link>
              </div>,
            ];
          })}
        />
      </Card>
      <Footnote />
    </>
  );
}
function SavedReviews() {
  const { repo } = useSpace();
  const [q, search] = useState(''),
    [status, filter] = useState(''),
    [item, open] = useState(null);
  const params = new URLSearchParams();
  if (repo) params.set('repository', repo);
  if (status) params.set('status', status);
  const { data, error, retry } = useFetch('/api/documentation/history?' + params);
  if (error) return <ErrorBox error={error} retry={retry} />;
  const results = data?.documentation.filter((r) =>
    (r.repository + ' ' + r.function_name + ' ' + r.file_path)
      .toLowerCase()
      .includes(q.toLowerCase()),
  );
  return (
    <Card className="stack">
      <div className="filters">
        <input
          type="search"
          placeholder="Search saved reviews"
          aria-label="Search saved reviews"
          value={q}
          onChange={(e) => search(e.target.value)}
        />
        <Select
          label="Review status"
          value={status}
          onChange={filter}
          options={[
            ['', 'All statuses'],
            ['approved', 'Approved'],
            ['needs_revision', 'Needs revision'],
          ]}
        />
      </div>
      <small>Up to 250 saved reviews, including older generations.</small>
      {results ? (
        <Table
          headers={['Repository', 'Function', 'Status', 'Model score', '']}
          rows={results.map((r) => [
            r.repository,
            r.function_name,
            r.final_status.replaceAll('_', ' '),
            r.verification_result.quality_score ?? '—',
            <button key="open" onClick={() => open(r)}>
              View
            </button>,
          ])}
        />
      ) : (
        <Loading />
      )}
      {item && (
        <Drawer title={item.function_name} close={() => open(null)}>
          <p>
            {item.repository} · {item.file_path} · line {item.line_number}
          </p>
          <small>
            {item.language || 'python'} · {item.model || 'Model unavailable'}
          </small>
          <pre>{item.docstring}</pre>
          <h3>Static validation</h3>
          <p>
            {item.validation_result.is_valid
              ? 'Passed'
              : item.validation_result.warnings?.join(' ') || 'Unavailable'}
          </p>
          <h3>Verification</h3>
          <p>{item.verification_result.reason}</p>
          <small>
            {item.revision_attempts} revisions · {item.created_at}
          </small>
        </Drawer>
      )}
    </Card>
  );
}
export function HistoryPage() {
  const { jobs } = useSpace();
  const [kind, set] = useState('');
  return (
    <>
      <Head title="Scan history" desc="Open an analysis or revisit generated suggestions.">
        <Select
          label="Run type"
          value={kind}
          onChange={set}
          options={[
            ['', 'All runs'],
            ['analyze', 'Analysis'],
            ['generate', 'Generation'],
            ['saved', 'Saved reviews'],
          ]}
        />
      </Head>
      {kind === 'saved' ? (
        <SavedReviews />
      ) : (
        <>
          <Card>
            <Jobs jobs={jobs.filter((j) => !kind || kind === j.kind)} />
          </Card>
          <Footnote />
        </>
      )}
    </>
  );
}
export function SettingsPage() {
  const { scope, setScope, account, user, logout, notify } = useSpace();
  return useLocation().pathname === '/account' ? (
    <>
      <Head title="Account settings" desc="Current workspace identity" />
      <Card className="stack">
        <b>{account}</b>
        <p>{user ? 'Signed in with Supabase' : 'Shared local demo'}</p>
        <button className="self-start" onClick={logout}>
          Sign out
        </button>
      </Card>
    </>
  ) : (
    <>
      <Head title="Settings" desc="Preferences saved on this device." />
      <Card title="Default analysis scope">
        <Select
          label="Default file type"
          value={scope}
          options={sections}
          onChange={(v) => {
            localStorage.scope = v;
            setScope(v);
            notify('Default scope saved');
          }}
        />
      </Card>
    </>
  );
}
export function Integrations() {
  const { data, error, retry } = useFetch('/');
  return (
    <>
      <Head title="Integrations" desc="Services used by this workspace.">
        <button onClick={retry}>Refresh status</button>
      </Head>
      <ErrorBox error={error} retry={retry} />
      {data ? (
        <div className="grid gap-5 sm:grid-cols-2">
          {[
            [Cloud, 'FastAPI', data.status],
            [ShieldCheck, 'Authentication', data.local ? 'Local demo' : 'Supabase · authenticated'],
            [GitBranch, 'GitHub', 'Public snapshots only. Access is checked on each scan.'],
            [
              Cpu,
              'Gemini',
              data.llm_configured
                ? data.model + ' · key configured, availability checked on use'
                : 'No API key configured',
            ],
          ].map(([Icon, t, v]) => (
            <Card key={t}>
              <div className="row">
                <Icon />
                <b>{t}</b>
              </div>
              <p className="mt-3">{v}</p>
            </Card>
          ))}
        </div>
      ) : (
        !error && <Loading />
      )}
    </>
  );
}
