import { Card, Head, Table, Empty } from '../ui';
import { useSpace, aggregate } from '../workspace';
import { Footnote, Metrics } from './Dashboard';
import Trends from './Trends';
function Bars({ values, total }) {
  return total ? (
    <div className="stack">
      {values.map(([t, n]) => (
        <div key={t}>
          <div className="spread">
            {t}
            <b>{n}</b>
          </div>
          <progress value={n} max={total} aria-label={t} />
        </div>
      ))}
    </div>
  ) : (
    <Empty>Generate documentation to see review data.</Empty>
  );
}
export default function Analytics() {
  const { jobs, reviews, approved } = useSpace();
  return (
    <>
      <Head
        title="Analytics"
        desc="Compare source coverage with model-estimated documentation quality."
      />
      <Metrics />
      <Card title="Coverage and quality">
        <Trends />
      </Card>
      <div className="grid sm:grid-cols-2 gap-5">
        <Card title="Suggestion outcomes">
          <Bars
            total={reviews.length}
            values={[
              ['Approved', approved],
              ['Needs revision', reviews.length - approved],
            ]}
          />
        </Card>
        <Card title="Revision frequency">
          <Bars
            total={reviews.length}
            values={[0, 1, 2].map((n) => [
              n + ' revisions',
              reviews.filter((r) => r.revisions === n).length,
            ])}
          />
        </Card>
      </div>
      <Card title="Repository performance">
        <Table
          headers={['Repository', 'Scope', 'Functions', 'Coverage', 'Approved', 'Model score']}
          rows={[...new Set(jobs.map((j) => j.repo))].map((repo) => {
            const a = aggregate(jobs.filter((j) => j.repo === repo));
            return [
              repo,
              a.latest[0]?.scope || '—',
              a.latest.length ? a.count : '—',
              a.coverage,
              a.approved + ' / ' + a.reviews.length,
              a.score ?? '—',
            ];
          })}
        />
      </Card>
      <Footnote />
    </>
  );
}
