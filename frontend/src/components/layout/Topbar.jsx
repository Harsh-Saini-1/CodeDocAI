import { auth } from '../../services/auth';
import { Menu, RefreshCw } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import { useBackendStatus } from '../../hooks/useBackendStatus';

const pageTitles = {
  '/': 'Overview',
  '/analyze': 'Analyze Repository',
  '/generate': 'Generate Documentation',
  '/history': 'Documentation History',
  '/summary': 'Project Summary',
  '/status': 'API Status',
};

export default function Topbar({ onMenuClick }) {
  const { pathname } = useLocation();
  const { status, check } = useBackendStatus();
  const title = pageTitles[pathname] || 'CodeDocAI';

  const statusColor =
    status === 'online'
      ? 'bg-emerald-500'
      : status === 'offline'
      ? 'bg-red-500'
      : 'bg-amber-500';

  return (
    <header className="sticky top-0 z-10 flex items-center gap-4 px-4 lg:px-6 h-14 bg-slate-900/90 backdrop-blur border-b border-slate-700/50">
      {/* Mobile hamburger */}
      <button
        onClick={onMenuClick}
        className="lg:hidden text-slate-400 hover:text-slate-200"
      >
        <Menu className="w-5 h-5" />
      </button>

      <h1 className="text-sm font-semibold text-slate-100 flex-1">{title}</h1>

      {/* Backend status indicator */}
      <button
        onClick={check}
        className="flex items-center gap-2 px-3 py-1.5 rounded-full border border-slate-700 bg-slate-800 text-xs text-slate-400 hover:text-slate-200 transition-colors"
        title="Click to refresh backend status"
      >
        <span className={`w-1.5 h-1.5 rounded-full ${statusColor} ${status === 'checking' ? 'animate-pulse' : ''}`} />
        <span className="hidden sm:inline">
          {status === 'online' ? 'Backend Online' : status === 'offline' ? 'Backend Offline' : 'Checking...'}
        </span>
        <RefreshCw className="w-3 h-3" />
      </button>

      <button className="text-xs text-slate-300 hover:text-white" onClick={async () => {
        if (auth) await auth.signOut({scope:'local'});
        sessionStorage.removeItem('demo');
        window.location.assign('/');
      }}>{auth ? 'Sign out' : 'Exit demo'}</button>
    </header>
  );
}
