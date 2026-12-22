import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from 'recharts';
import { useSpace } from '../workspace';
import { Empty } from '../ui';
import { mean, date } from '../data';
export default function Trends() {
  const { jobs, repo } = useSpace();
  const points = jobs
    .slice()
    .reverse()
    .map((j) => ({
      time: date(j.created),
      repo: j.repo,
      scope: j.scope,
      Coverage: j.summary?.total_functions
        ? Math.round((100 * j.summary.documented_functions) / j.summary.total_functions)
        : null,
      Quality: mean(j.reviews.map((r) => r.score).filter(Number.isFinite)),
    }));
  const keys = ['Coverage', 'Quality'].filter((k) => points.filter((p) => p[k] != null).length > 1);
  return keys.length ? (
    <>
      <small>
        {repo || 'All repositories'} · per run, chronological · quality is model-estimated
      </small>
      <div className="chart">
        <ResponsiveContainer width="100%" height={220}>
          <LineChart
            data={points.filter((p) => keys.some((k) => p[k] != null))}
            margin={{ top: 20, right: 18, left: -20 }}
          >
            <CartesianGrid vertical={false} stroke="#e1e4e8" />
            <XAxis
              dataKey="time"
              tickFormatter={(label) => label.split(', ').slice(-1)[0]}
              minTickGap={35}
              tickLine={false}
              axisLine={false}
            />
            <YAxis domain={[0, 100]} axisLine={false} tickLine={false} />
            <Tooltip
              labelFormatter={(l, p) =>
                l + ' · ' + (p?.[0]?.payload.repo || '') + ' · ' + (p?.[0]?.payload.scope || '')
              }
            />
            <Legend />
            {keys.map((k) => (
              <Line
                key={k}
                dataKey={k}
                name={k === 'Coverage' ? 'Coverage %' : 'Quality / 100'}
                stroke={k === 'Coverage' ? '#537593' : '#27272a'}
                strokeWidth={2}
                connectNulls
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </>
  ) : (
    <Empty>Trends appear after two scans with functions or two scored generation runs.</Empty>
  );
}
