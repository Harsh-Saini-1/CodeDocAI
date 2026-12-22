import { useState } from 'react';
import { RefreshCw, Wifi, WifiOff, Server, Clock, Globe } from 'lucide-react';
import { useBackendStatus } from '../hooks/useBackendStatus';
import { BASE_URL } from '../services/api';
import { formatDate } from '../utils/formatters';

export default function ApiStatus() {
  const { status, lastChecked, response, check } = useBackendStatus();

  const isOnline = status === 'online';
  const isChecking = status === 'checking';

  return (
    <div className="space-y-6 max-w-2xl">
      <div>
        <h2 className="text-xl font-bold text-slate-100">API Status</h2>
        <p className="text-sm text-slate-400 mt-1">
          Real-time backend connection status and health information.
        </p>
      </div>

      {/* Main status card */}
      <div className={`rounded-xl border p-6 flex items-center gap-5 ${
        isOnline
          ? 'border-emerald-500/30 bg-emerald-500/5'
          : isChecking
          ? 'border-slate-600 bg-slate-800/50'
          : 'border-red-500/30 bg-red-500/5'
      }`}>
        <div className={`w-14 h-14 rounded-full flex items-center justify-center ${
          isOnline ? 'bg-emerald-500/15' : isChecking ? 'bg-slate-700' : 'bg-red-500/15'
        }`}>
          {isOnline ? (
            <Wifi className="w-7 h-7 text-emerald-400" />
          ) : (
            <WifiOff className={`w-7 h-7 ${isChecking ? 'text-slate-400' : 'text-red-400'}`} />
          )}
        </div>
        <div>
          <p className="text-lg font-bold text-slate-100">
            {isChecking ? 'Checking connection...' : isOnline ? 'Backend Online' : 'Backend Offline'}
          </p>
          <p className="text-sm text-slate-400 mt-0.5">
            {isOnline
              ? 'The CodeDocAI API server is reachable and responding.'
              : isChecking
              ? 'Attempting to reach the backend server...'
              : 'Cannot connect to the backend server. Make sure it is running.'}
          </p>
        </div>
      </div>

      {/* Detail cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* API URL */}
        <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Globe className="w-4 h-4 text-blue-400" />
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wide">API Base URL</span>
          </div>
          <p className="text-sm font-mono text-slate-200 break-all">{BASE_URL}</p>
        </div>

        {/* Last checked */}
        <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Clock className="w-4 h-4 text-violet-400" />
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Last Checked</span>
          </div>
          <p className="text-sm text-slate-200">
            {lastChecked ? formatDate(lastChecked.toISOString()) : '—'}
          </p>
        </div>

        {/* Backend response */}
        {isOnline && response && (
          <div className="sm:col-span-2 rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
            <div className="flex items-center gap-2 mb-2">
              <Server className="w-4 h-4 text-cyan-400" />
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Backend Response</span>
            </div>
            <pre className="text-sm text-slate-300 font-mono bg-slate-900/60 rounded-lg p-3 overflow-x-auto text-xs border border-slate-700/40">
              {JSON.stringify(response, null, 2)}
            </pre>
          </div>
        )}
      </div>

      {/* Refresh button */}
      <button
        onClick={check}
        disabled={isChecking}
        className="flex items-center gap-2 px-5 py-2.5 rounded-lg border border-slate-600 text-slate-300 hover:text-slate-100 hover:border-slate-500 text-sm font-medium transition-colors disabled:opacity-50"
      >
        <RefreshCw className={`w-4 h-4 ${isChecking ? 'animate-spin' : ''}`} />
        {isChecking ? 'Checking...' : 'Refresh Status'}
      </button>

      {/* Offline help */}
      {!isOnline && !isChecking && (
        <div className="rounded-xl border border-slate-700/50 bg-slate-800/50 p-4">
          <p className="text-sm font-semibold text-slate-300 mb-2">How to start the backend</p>
          <pre className="text-xs text-slate-400 font-mono bg-slate-900/60 rounded p-3 border border-slate-700/40 overflow-x-auto">{`cd backend
uvicorn app.main:app --reload`}</pre>
          <p className="text-xs text-slate-500 mt-2">
            Make sure Python and all backend dependencies are installed in the virtual environment.
          </p>
        </div>
      )}
    </div>
  );
}
