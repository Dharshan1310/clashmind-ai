import { useEffect, useState } from 'react';
import { BarChart3, History } from 'lucide-react';
import { apiRequest } from '../api/client';
import { useAuth } from '../context/AuthContext';
import type { PerformanceAnalytics } from '../types';

export function WarHistoryPage() {
  const { wars, activeWarId, setActiveWarId } = useAuth();
  const [analytics, setAnalytics] = useState<PerformanceAnalytics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<PerformanceAnalytics>('/api/v1/strategy/analytics')
      .then(setAnalytics)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load analytics'));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">War History &amp; Performance Analytics</h1>
        <p className="text-sm text-slate-400">
          Metrics computed strictly from recorded attack outcomes — never fabricated.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {analytics && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
              <BarChart3 className="h-4 w-4 text-amber-400" /> Historical Attack Performance
            </h2>
            <span className="text-xs text-slate-400">{analytics.data_note}</span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <div className="text-xs text-slate-400">Recorded Attacks</div>
              <div className="text-xl font-bold text-slate-100 mt-1">{analytics.total_outcomes}</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <div className="text-xs text-slate-400">Avg Stars</div>
              <div className="text-xl font-bold text-amber-400 mt-1">
                {analytics.avg_stars !== null && analytics.avg_stars !== undefined ? `${analytics.avg_stars} ★` : '—'}
              </div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <div className="text-xs text-slate-400">Avg Destruction</div>
              <div className="text-xl font-bold text-sky-400 mt-1">
                {analytics.avg_destruction_pct !== null && analytics.avg_destruction_pct !== undefined ? `${analytics.avg_destruction_pct}%` : '—'}
              </div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-950 p-3">
              <div className="text-xs text-slate-400">Plan Adherence</div>
              <div className="text-xl font-bold text-emerald-400 mt-1">
                {analytics.plan_adherence_rate !== null && analytics.plan_adherence_rate !== undefined ? `${analytics.plan_adherence_rate}%` : '—'}
              </div>
            </div>
          </div>

          {analytics.strategy_breakdown.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs text-slate-400">
                  <tr>
                    <th className="py-2">Strategy</th>
                    <th className="py-2">Attempts</th>
                    <th className="py-2">Avg Stars</th>
                    <th className="py-2">Avg Destruction</th>
                    <th className="py-2">3-Star Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {analytics.strategy_breakdown.map((row) => (
                    <tr key={row.strategy_name}>
                      <td className="py-2 font-medium text-slate-200">{row.strategy_name}</td>
                      <td className="py-2">{row.attempts}</td>
                      <td className="py-2 text-amber-400">{row.avg_stars} ★</td>
                      <td className="py-2">{row.avg_destruction_pct}%</td>
                      <td className="py-2 text-emerald-400">{row.three_star_rate}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
          <History className="h-4 w-4 text-amber-400" /> All Recorded Wars ({wars.length})
        </h2>
        {wars.length === 0 ? (
          <div className="text-sm text-slate-400">No wars recorded yet.</div>
        ) : (
          <div className="space-y-2">
            {wars.map((w) => (
              <div
                key={w.id}
                className={`rounded-lg border p-3 flex items-center justify-between ${
                  w.id === activeWarId ? 'border-amber-500/50 bg-amber-500/5' : 'border-slate-800 bg-slate-950/60'
                }`}
              >
                <div>
                  <div className="font-medium text-slate-100">
                    vs {w.opponent_clan_name} ({w.war_size}v{w.war_size})
                  </div>
                  <div className="text-xs text-slate-400 capitalize">
                    Status: {w.status} · Objective: {w.objective} · Risk: {w.risk_preference}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setActiveWarId(w.id)}
                  className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
                >
                  {w.id === activeWarId ? 'Active' : 'Select War'}
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
