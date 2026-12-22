import { lazy, Suspense, useState, useEffect } from 'react';
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  Link,
  useLocation,
  useNavigate,
  Navigate,
} from 'react-router-dom';
import {
  LayoutDashboard,
  FolderGit2,
  ScanLine,
  BookOpenText,
  ListChecks,
  History,
  ChartNoAxesCombined,
  Blocks,
  Settings,
  PanelLeft,
  Menu,
  UserRound,
  LogOut,
  ChevronDown,
  ChevronRight,
  RefreshCw,
  Check,
  X,
} from 'lucide-react';
import * as Dropdown from '@radix-ui/react-dropdown-menu';
import * as Tip from '@radix-ui/react-tooltip';
import { Logo, Loading, Select, ErrorBox, Hint } from './ui';
import { useFetch } from './data';
import { auth } from './services/auth';
import { Workspace, aggregate } from './workspace';
import Dashboard, {
  Repositories,
  HistoryPage,
  SettingsPage,
  Integrations,
} from './pages/Dashboard';
import Analysis from './pages/AnalyzeRepository';
import Studio from './pages/GenerateDocumentation';
import Issues from './pages/Issues';
const Analytics = lazy(() => import('./pages/ProjectSummary'));
const pages = [
  ['/', 'Overview', LayoutDashboard, Dashboard],
  ['/repositories', 'Repositories', FolderGit2, Repositories],
  ['/analyze', 'New analysis', ScanLine, Analysis],
  ['/generate', 'Documentation generator', BookOpenText, Studio],
  ['/issues', 'Issues & suggestions', ListChecks, Issues],
  ['/history', 'Scan history', History, HistoryPage],
  ['/analytics', 'Analytics', ChartNoAxesCombined, Analytics],
  ['/integrations', 'Integrations', Blocks, Integrations],
  ['/settings', 'Settings', Settings, SettingsPage],
  ['/account', 'Account settings', UserRound, SettingsPage],
];
export default function App({ user }) {
  return (
    <BrowserRouter>
      <Tip.Provider delayDuration={300}>
        <Shell user={user} />
      </Tip.Provider>
    </BrowserRouter>
  );
}
function Shell({ user }) {
  const { pathname, search } = useLocation(),
    navigate = useNavigate();
  const [collapsed, collapse] = useState(localStorage.sidebar === 'small'),
    [mobile, show] = useState(false),
    [repo, select] = useState(''),
    [toast, notify] = useState('');
  const [scope, setScope] = useState(localStorage.scope || 'all');
  const { data, error, retry } = useFetch('/api/workspace');
  const all = data || [],
    repos = [...new Set(all.map((j) => j.repo))].sort();
  const jobs = all.filter((j) => !repo || repo === j.repo);
  const account = user?.email || 'Local workspace';
  const active = pages.find((p) => p[0] === pathname);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname, search]);
  useEffect(() => {
    if (!toast) return;
    const id = setTimeout(() => notify(''), 3800);
    return () => clearTimeout(id);
  }, [toast]);
  useEffect(() => {
    const key = (e) => {
      if (e.key === 'Escape') show(false);
    };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, []);
  useEffect(() => {
    if (data?.some((j) => ['queued', 'running'].includes(j.state))) {
      const id = setTimeout(retry, 4000);
      return () => clearTimeout(id);
    }
  }, [data, retry]);
  async function logout() {
    if (auth) {
      const { error } = await auth.signOut({ scope: 'local' });
      if (error) return notify(error.message);
    }
    sessionStorage.removeItem('demo');
    window.location.assign('/');
  }
  const link = ([path, name, Icon]) => (
    <NavLink end key={path} to={path} aria-label={name} title={name} onClick={() => show(false)}>
      <Icon />
      <span>{name}</span>
    </NavLink>
  );
  return (
    <Workspace.Provider
      value={{
        user,
        account,
        logout,
        all,
        jobs,
        repo,
        repos,
        select,
        notify,
        scope,
        setScope,
        refresh: retry,
        ...aggregate(jobs),
      }}
    >
      <div className={'shell ' + (collapsed ? 'compact ' : '') + (mobile ? 'open' : '')}>
        {mobile && (
          <button className="scrim" aria-label="Dismiss navigation" onClick={() => show(false)} />
        )}
        <aside>
          <div className="brand">
            <Logo />
            <button
              className="mobile plain"
              onClick={() => show(false)}
              aria-label="Close navigation"
            >
              <X />
            </button>
          </div>
          <nav>
            <small>Workspace</small>
            {pages.slice(0, 6).map(link)}
            <small>Management</small>
            {pages.slice(6, 9).map(link)}
          </nav>
          <nav className="bottom">
            {link(pages[9])}
            <button className="plain" title="Sign out" aria-label="Sign out" onClick={logout}>
              <LogOut />
              <span>Sign out</span>
            </button>
          </nav>
        </aside>
        <div className="content">
          <header className="top">
            <button
              className="mobile plain"
              aria-label="Open navigation"
              onClick={() => show(true)}
            >
              <Menu />
            </button>
            <Hint label="Toggle sidebar">
              <button
                className="desktop plain"
                aria-label="Toggle sidebar"
                onClick={() => {
                  localStorage.sidebar = collapsed ? 'large' : 'small';
                  collapse(!collapsed);
                }}
              >
                <PanelLeft />
              </button>
            </Hint>
            <div className="crumb row">
              <Link to="/">Workspace</Link>
              <ChevronRight />
              <b>{active?.[1]}</b>
            </div>
            <div className="ml-auto row min-w-0">
              <Select
                label="Repository"
                options={[['', 'All repositories'], ...repos]}
                value={repo}
                onChange={(v) => {
                  select(v);
                  if (search) navigate(pathname);
                }}
              />
              <Hint label="Refresh workspace">
                <button className="plain" aria-label="Refresh workspace" onClick={retry}>
                  <RefreshCw />
                </button>
              </Hint>
              <Dropdown.Root>
                <Dropdown.Trigger className="avatar" aria-label="Profile menu">
                  {account[0].toUpperCase()}
                  <ChevronDown />
                </Dropdown.Trigger>
                <Dropdown.Portal>
                  <Dropdown.Content className="drop" align="end" sideOffset={10}>
                    <p>{account}</p>
                    <Dropdown.Item onSelect={() => navigate('/account')}>
                      Account settings
                    </Dropdown.Item>
                    <Dropdown.Item onSelect={logout}>Sign out</Dropdown.Item>
                  </Dropdown.Content>
                </Dropdown.Portal>
              </Dropdown.Root>
            </div>
          </header>
          <main className="work">
            <ErrorBox error={error} retry={retry} />
            {!data && !error ? (
              <Loading />
            ) : (
              <Suspense fallback={<Loading />}>
                <Routes>
                  {pages.map(([path, , , Page]) => (
                    <Route
                      key={path}
                      path={path}
                      element={
                        <Page key={pathname + search + (pathname === '/issues' ? repo : '')} />
                      }
                    />
                  ))}
                  <Route path="/summary" element={<Navigate replace to="/analytics" />} />
                  <Route path="/status" element={<Navigate replace to="/integrations" />} />
                  <Route path="*" element={<Navigate replace to="/" />} />
                </Routes>
              </Suspense>
            )}
          </main>
        </div>
        {toast && (
          <div role="status" className="toast">
            <Check />
            {toast}
          </div>
        )}
      </div>
    </Workspace.Provider>
  );
}
