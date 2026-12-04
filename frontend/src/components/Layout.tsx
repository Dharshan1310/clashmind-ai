import React, { useState } from 'react';
import {
  BrainCircuit,
  Crosshair,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  Shield,
  Target,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export type NavTab =
  | 'dashboard'
  | 'optimizer'
  | 'war-room'
  | 'strategy'
  | 'history'
  | 'settings';

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'optimizer', label: 'War Allocation Optimizer', icon: Target },
  { id: 'war-room', label: 'AI War Room', icon: BrainCircuit },
  { id: 'strategy', label: 'Attack Strategy Planner', icon: Crosshair },
  { id: 'history', label: 'War History', icon: History },
  { id: 'settings', label: 'Settings', icon: Settings },
];

export function Layout({
  activeTab,
  onSelectTab,
  children,
}: {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  children: React.ReactNode;
}) {
  const { user, wars, activeWarId, setActiveWarId, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col md:flex-row">
      {/* Mobile Header */}
      <header className="md:hidden flex items-center justify-between border-b border-slate-800 bg-slate-900/90 px-4 py-3">
        <div className="flex items-center gap-2 font-bold text-amber-400">
          <Shield className="h-5 w-5" />
          <span>ClashMind AI</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileOpen(!mobileOpen)}
          aria-label="Toggle navigation menu"
          className="rounded-lg p-2 text-slate-300 hover:bg-slate-800"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </header>

      {/* Sidebar */}
      <aside
        className={`${
          mobileOpen ? 'block' : 'hidden'
        } md:flex md:w-64 md:flex-col border-r border-slate-800 bg-slate-900/70 shrink-0`}
      >
        <div className="hidden md:flex items-center gap-2.5 px-5 py-5 border-b border-slate-800">
          <div className="rounded-lg bg-amber-500/15 p-2 text-amber-400 border border-amber-500/30">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <div className="font-bold tracking-tight text-slate-100">ClashMind AI</div>
            <div className="text-[11px] uppercase tracking-wider text-slate-400">Tactical War Room</div>
          </div>
        </div>

        {/* Active War Selector */}
        <div className="px-4 py-3 border-b border-slate-800">
          <label htmlFor="active-war-select" className="block text-xs font-medium text-slate-400 mb-1">
            Active War Context
          </label>
          <select
            id="active-war-select"
            value={activeWarId ?? ''}
            onChange={(e) => setActiveWarId(e.target.value ? Number(e.target.value) : null)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm text-slate-100 focus:border-amber-500 focus:outline-none"
          >
            {wars.length === 0 ? (
              <option value="">No wars created yet</option>
            ) : (
              wars.map((w) => (
                <option key={w.id} value={w.id}>
                  vs {w.opponent_clan_name} ({w.war_size}v{w.war_size})
                </option>
              ))
            )}
          </select>
        </div>

        <nav
          className="flex-1 p-3 space-y-1"
          aria-label="Main navigation"
          onKeyDown={(e) => {
            const idx = NAV_ITEMS.findIndex((i) => i.id === activeTab);
            if (idx === -1) return;
            if (e.key === 'ArrowDown') {
              e.preventDefault();
              onSelectTab(NAV_ITEMS[(idx + 1) % NAV_ITEMS.length].id);
            } else if (e.key === 'ArrowUp') {
              e.preventDefault();
              onSelectTab(NAV_ITEMS[(idx - 1 + NAV_ITEMS.length) % NAV_ITEMS.length].id);
            } else if (e.key === 'Home') {
              e.preventDefault();
              onSelectTab(NAV_ITEMS[0].id);
            } else if (e.key === 'End') {
              e.preventDefault();
              onSelectTab(NAV_ITEMS[NAV_ITEMS.length - 1].id);
            }
          }}
        >
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onSelectTab(item.id);
                  setMobileOpen(false);
                }}
                className={`w-full flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-amber-500 ${
                  active
                    ? 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                    : 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 flex items-center justify-between gap-2">
          <div className="min-w-0">
            <div className="text-sm font-medium text-slate-200 truncate">{user?.username}</div>
            <div className="text-xs text-slate-400 capitalize">{user?.role}</div>
          </div>
          <button
            type="button"
            onClick={logout}
            title="Sign out"
            aria-label="Sign out"
            className="rounded-lg p-2 text-slate-400 hover:bg-slate-800 hover:text-rose-400 focus:outline-none focus:ring-2 focus:ring-amber-500"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 p-4 md:p-8 max-w-7xl mx-auto w-full">
        {children}
      </main>
    </div>
  );
}
