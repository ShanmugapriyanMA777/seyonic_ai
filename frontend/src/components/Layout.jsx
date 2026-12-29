import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  Bot,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  Clock,
  Cpu,
  FileCheck2,
  GitBranch,
  History,
  LayoutDashboard,
  Lock,
  LogIn,
  LogOut,
  Network,
  PlusCircle,
  Scale,
  SearchCode,
  Settings,
  Shield,
  Wrench,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_ITEMS = [
  { path: '/', label: 'Command Center', Icon: LayoutDashboard },
  { path: '/intake', label: 'Incident Intake', Icon: PlusCircle },
  { path: '/workspace', label: 'Investigation Workspace', Icon: Bot },
  { path: '/time-machine', label: 'Incident Time Machine', Icon: History },
  { path: '/evidence-dna', label: 'Evidence DNA Graph', Icon: GitBranch },
  { path: '/hypotheses', label: 'Hypothesis Tournament', Icon: Scale },
  { path: '/propagation', label: 'Failure Propagation Map', Icon: Network },
  { path: '/root-cause', label: 'Root Cause Analysis', Icon: SearchCode },
  { path: '/remediation', label: 'Remediation Advisor', Icon: Wrench },
  { path: '/approvals', label: 'Approval Center', Icon: CheckSquare },
  { path: '/audit', label: 'Audit Center', Icon: FileCheck2 },
  { path: '/agents', label: 'Agent Monitor', Icon: Activity },
  { path: '/settings', label: 'Settings', Icon: Settings },
];

export function Layout({
  children,
  incidents = [],
  selectedIncidentId,
  onSelectIncident,
}) {
  const [collapsed, setCollapsed] = useState(false);
  const [loginOpen, setLoginOpen] = useState(false);
  const [username, setUsername] = useState('reviewer');
  const [password, setPassword] = useState('ReviewerPass!2026');
  const [authError, setAuthError] = useState('');
  const { user, login, logout, loading } = useAuth();

  const handleLogin = async (e) => {
    e.preventDefault();
    setAuthError('');
    try {
      await login(username, password);
      setLoginOpen(false);
    } catch (err) {
      setAuthError(err?.response?.data?.detail || 'Login failed');
    }
  };

  return (
    <div className="flex min-h-screen bg-[#080D18] text-[#F8FAFC]">
      {/* Sidebar: 250px expanded, 72px collapsed */}
      <aside
        className={`flex shrink-0 flex-col border-r border-[#1E2D44] bg-[#0A1020] transition-all duration-200 ${
          collapsed ? 'w-[72px]' : 'w-[250px]'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-[#1E2D44] px-4">
          {!collapsed ? (
            <div className="flex items-center gap-2.5 overflow-hidden">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-[#7C83FF]/15 text-[#7C83FF] border border-[#7C83FF]/40">
                <Shield className="h-4 w-4" />
              </div>
              <div className="truncate">
                <div className="text-sm font-semibold tracking-tight text-[#F8FAFC]">Seyonic AI</div>
                <div className="text-[10px] font-mono uppercase tracking-wider text-[#94A3B8]">
                  Advisory SRE
                </div>
              </div>
            </div>
          ) : (
            <div className="mx-auto flex h-8 w-8 items-center justify-center rounded-md bg-[#7C83FF]/15 text-[#7C83FF] border border-[#7C83FF]/40">
              <Shield className="h-4 w-4" />
            </div>
          )}
          <button
            onClick={() => setCollapsed((v) => !v)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="rounded p-1 text-[#94A3B8] hover:bg-[#172337] hover:text-[#F8FAFC]"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-2 py-3">
          {NAV_ITEMS.map(({ path, label, Icon }) => (
            <NavLink
              key={path}
              to={path}
              end={path === '/'}
              title={collapsed ? label : undefined}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-md px-3 py-2 text-xs font-medium transition-colors ${
                  isActive
                    ? 'bg-[#7C83FF]/15 text-[#F8FAFC] border border-[#7C83FF]/40'
                    : 'text-[#94A3B8] border border-transparent hover:bg-[#172337] hover:text-[#F8FAFC]'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0 text-[#7C83FF]" />
              {!collapsed && <span className="truncate">{label}</span>}
            </NavLink>
          ))}
        </nav>

        <div className="border-t border-[#1E2D44] p-3">
          {!collapsed ? (
            <div className="rounded-md border border-[#1E2D44] bg-[#0D1422] p-2.5 text-[11px] text-[#94A3B8]">
              <div className="flex items-center gap-1.5 font-medium text-[#F8FAFC]">
                <Lock className="h-3.5 w-3.5 text-[#22C55E]" />
                <span>Read-Only Advisory</span>
              </div>
              <p className="mt-1 font-mono text-[10px] text-[#94A3B8]">
                execution_permitted: false
              </p>
            </div>
          ) : (
            <div className="flex justify-center" title="Read-Only Advisory: execution_permitted = false">
              <Lock className="h-4 w-4 text-[#22C55E]" />
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar: 64px */}
        <header className="flex h-16 shrink-0 items-center justify-between gap-4 border-b border-[#1E2D44] bg-[#0D1422] px-6">
          <div className="flex min-w-0 items-center gap-4">
            <span className="hidden text-xs text-[#94A3B8] lg:inline">
              From Signal to Root Cause. From Diagnosis to Approved Action.
            </span>
            <span className="inline-flex items-center gap-1.5 rounded border border-[#FACC15]/30 bg-[#FACC15]/10 px-2 py-0.5 font-mono text-[11px] text-[#FACC15]">
              <Cpu className="h-3 w-3" />
              SYNTHETIC DEMO DATA
            </span>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 sm:flex">
              <span className="text-xs text-[#94A3B8]">Active Incident:</span>
              <select
                value={selectedIncidentId || ''}
                onChange={(e) => onSelectIncident(e.target.value)}
                className="max-w-[240px] rounded border border-[#1E2D44] bg-[#111B2B] px-2.5 py-1.5 font-mono text-xs text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
              >
                <option value="">Select incident...</option>
                {incidents.map((inc) => (
                  <option key={inc.id} value={inc.id}>
                    {inc.id} · {inc.component} ({inc.status})
                  </option>
                ))}
              </select>
            </div>

            {user ? (
              <div className="flex items-center gap-2 rounded border border-[#1E2D44] bg-[#111B2B] px-3 py-1.5 text-xs">
                <span className="font-medium text-[#F8FAFC]">{user.username}</span>
                <span className="rounded bg-[#7C83FF]/20 px-1.5 py-0.5 font-mono text-[10px] uppercase text-[#7C83FF]">
                  {user.role}
                </span>
                <button
                  onClick={logout}
                  title="Sign out"
                  className="ml-1 text-[#94A3B8] hover:text-[#EF4444]"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <button
                onClick={() => setLoginOpen(true)}
                className="inline-flex items-center gap-1.5 rounded bg-[#7C83FF] px-3 py-1.5 text-xs font-medium text-[#F8FAFC] hover:bg-[#7C83FF]/90"
              >
                <LogIn className="h-3.5 w-3.5" />
                <span>Sign In</span>
              </button>
            )}
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">{children}</main>
      </div>

      {/* Login Modal */}
      {loginOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-md rounded-lg border border-[#1E2D44] bg-[#111B2B] p-6 shadow-2xl">
            <h2 className="text-base font-semibold text-[#F8FAFC]">Seyonic AI Operator Sign In</h2>
            <p className="mt-1 text-xs text-[#94A3B8]">
              Reviewer role is required to record approval decisions.
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => {
                  setUsername('reviewer');
                  setPassword('ReviewerPass!2026');
                }}
                className="rounded border border-[#7C83FF]/40 bg-[#7C83FF]/10 px-2.5 py-1 text-xs text-[#7C83FF] hover:bg-[#7C83FF]/20"
              >
                Preset: Reviewer
              </button>
              <button
                type="button"
                onClick={() => {
                  setUsername('analyst');
                  setPassword('AnalystPass!2026');
                }}
                className="rounded border border-[#1E2D44] bg-[#172337] px-2.5 py-1 text-xs text-[#94A3B8] hover:text-[#F8FAFC]"
              >
                Preset: Analyst
              </button>
              <button
                type="button"
                onClick={() => {
                  setUsername('viewer');
                  setPassword('ViewerPass!2026');
                }}
                className="rounded border border-[#1E2D44] bg-[#172337] px-2.5 py-1 text-xs text-[#94A3B8] hover:text-[#F8FAFC]"
              >
                Preset: Viewer
              </button>
            </div>
            <form onSubmit={handleLogin} className="mt-4 space-y-3">
              <div>
                <label className="block text-xs text-[#94A3B8]">Username</label>
                <input
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="mt-1 w-full rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 text-sm text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs text-[#94A3B8]">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="mt-1 w-full rounded border border-[#1E2D44] bg-[#0D1422] px-3 py-2 text-sm text-[#F8FAFC] focus:border-[#7C83FF] focus:outline-none"
                />
              </div>
              {authError && <p className="text-xs text-[#EF4444]">{authError}</p>}
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setLoginOpen(false)}
                  className="rounded border border-[#1E2D44] px-3 py-1.5 text-xs text-[#94A3B8] hover:bg-[#172337]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="rounded bg-[#7C83FF] px-4 py-1.5 text-xs font-medium text-[#F8FAFC] hover:bg-[#7C83FF]/90"
                >
                  {loading ? 'Signing in...' : 'Sign In'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
