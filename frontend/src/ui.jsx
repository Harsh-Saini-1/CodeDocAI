import { date, jobLink } from './data';
import { ArrowUpRight, X, CircleAlert, LoaderCircle, FolderGit2, ChevronDown } from 'lucide-react';
import * as Dialog from '@radix-ui/react-dialog';
import * as Tip from '@radix-ui/react-tooltip';
import { Link } from 'react-router-dom';

export function Logo() {
  return (
    <span className="logo">
      <svg width="31" height="31" viewBox="0 0 32 32" fill="none" aria-hidden="true">
        <path
          d="M15 2 3 9v14l12 7v-6l-7-4V12l7-4V2Zm2 0v6l7 4v8l-7 4v6l12-7V9Z"
          fill="currentColor"
        />
        <path d="m18 11-4 10" stroke="currentColor" strokeWidth="3" />
      </svg>
      CodeDocAI
    </span>
  );
}
export function Head({ title, desc, children }) {
  return (
    <div className="head">
      <div>
        <h1>{title}</h1>
        <p>{desc}</p>
      </div>
      {children}
    </div>
  );
}
export function Card({ title, action, children, className = '' }) {
  return (
    <section className={'card ' + className}>
      {title && (
        <header>
          <h2>{title}</h2>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}
export function Badge({ children, tone = '' }) {
  return <span className={'badge ' + tone}>{children}</span>;
}
export function Empty({ children, action }) {
  return (
    <div className="empty">
      <FolderGit2 />
      <p>{children}</p>
      {action}
    </div>
  );
}
export function ErrorBox({ error, retry }) {
  return error ? (
    <div role="alert" className="error">
      <CircleAlert />
      {error}
      {retry && <button onClick={retry}>Retry</button>}
    </div>
  ) : null;
}
export function Loading({ label = 'Loading workspace' }) {
  return (
    <div role="status" className="stack">
      <span className="row">
        <LoaderCircle className="spin" />
        {label}
      </span>
      <div className="skeleton" />
      <div className="skeleton" />
    </div>
  );
}
export function Select({ label, value, onChange, options }) {
  return (
    <label className="select">
      <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((o) => {
          let [v, t] = Array.isArray(o) ? o : [o, o];
          return (
            <option value={v} key={v}>
              {t}
            </option>
          );
        })}
      </select>
      <ChevronDown />
    </label>
  );
}
export function Hint({ label, children }) {
  return (
    <Tip.Root>
      <Tip.Trigger asChild>{children}</Tip.Trigger>
      <Tip.Portal>
        <Tip.Content sideOffset={6} className="tip">
          {label}
        </Tip.Content>
      </Tip.Portal>
    </Tip.Root>
  );
}
export function Drawer({ title, close, children }) {
  return (
    <Dialog.Root open onOpenChange={(v) => !v && close()}>
      <Dialog.Portal>
        <Dialog.Overlay className="shade" />
        <Dialog.Content aria-describedby={undefined} className="drawer">
          <div className="spread">
            <Dialog.Title>{title}</Dialog.Title>
            <Dialog.Close aria-label="Close">
              <X />
            </Dialog.Close>
          </div>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function Table({ headers, rows, empty = 'No matching results.' }) {
  return rows.length ? (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((c, j) => (
                <td key={j}>{c}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : (
    <Empty>{empty}</Empty>
  );
}
export function Stats({ items }) {
  return (
    <div className="stats">
      {items.map(([Icon, label, value]) => (
        <div key={label}>
          <span className="row">
            <Icon />
            {label}
          </span>
          <strong>{value ?? '—'}</strong>
        </div>
      ))}
    </div>
  );
}
export function Jobs({ jobs }) {
  return (
    <Table
      headers={['Repository', 'Run', 'Scope', 'Started', 'Status', '']}
      rows={jobs.map((j) => [
        <Link key="repo" to={jobLink(j)}>
          {j.repo}
        </Link>,
        j.kind === 'analyze' ? 'Analysis' : 'Generation',
        j.scope,
        date(j.created),
        <Badge
          key="status"
          tone={j.state === 'complete' ? 'good' : j.state === 'failed' ? 'bad' : ''}
        >
          {j.state}
        </Badge>,
        <Link key="open" to={jobLink(j)} aria-label={'Open ' + j.repo}>
          <ArrowUpRight />
        </Link>,
      ])}
      empty="No scans yet. Start with a public GitHub repository."
    />
  );
}
