import React, { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Cpu, Play, Plus, Trash2 } from 'lucide-react';
import { apiRequest } from '../api/client';
import { ProvenanceBadge } from '../components/ProvenanceBadge';
import { useAuth } from '../context/AuthContext';
import type { Assignment, Opponent, OptimizationRun, Player, WarDetail } from '../types';

export function OptimizerPage() {
  const { activeWarId } = useAuth();
  const [objective, setObjective] = useState<'maximize_stars' | 'maximize_win_prob' | 'safe_cleanup'>('maximize_stars');
  const [risk, setRisk] = useState<'conservative' | 'balanced' | 'aggressive'>('balanced');
  const [maxThGap, setMaxThGap] = useState(2);
  const [useHeuristic, setUseHeuristic] = useState(false);
  const [latestRun, setLatestRun] = useState<OptimizationRun | null>(null);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [players, setPlayers] = useState<Player[]>([]);
  const [opponents, setOpponents] = useState<Opponent[]>([]);
  const [manualPlayerId, setManualPlayerId] = useState<number | ''>('');
  const [manualOpponentId, setManualOpponentId] = useState<number | ''>('');
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadOptimizerState = useCallback(async () => {
    if (!activeWarId) return;
    setLoading(true);
    setError(null);
    try {
      const [runs, currentAssignments, warDetail] = await Promise.all([
        apiRequest<OptimizationRun[]>(`/api/v1/wars/${activeWarId}/optimization-runs`),
        apiRequest<Assignment[]>(`/api/v1/wars/${activeWarId}/assignments`),
        apiRequest<WarDetail>(`/api/v1/wars/${activeWarId}`),
      ]);
      setLatestRun(runs[0] ?? null);
      setAssignments(currentAssignments);
      setPlayers(warDetail.players);
      setOpponents(warDetail.opponents);
      if (warDetail.players.length > 0 && !manualPlayerId) {
        setManualPlayerId(warDetail.players[0].id);
      }
      if (warDetail.opponents.length > 0 && !manualOpponentId) {
        setManualOpponentId(warDetail.opponents[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load optimizer data');
    } finally {
      setLoading(false);
    }
  }, [activeWarId, manualOpponentId, manualPlayerId]);

  useEffect(() => {
    loadOptimizerState();
  }, [loadOptimizerState]);

  const handleRunOptimizer = async () => {
    if (!activeWarId) return;
    setRunning(true);
    setError(null);
    setSuccess(null);
    try {
      const run = await apiRequest<OptimizationRun>(`/api/v1/wars/${activeWarId}/optimize`, {
        method: 'POST',
        body: JSON.stringify({
          objective_mode: objective,
          risk_preference: risk,
          max_th_gap_up: maxThGap,
          prefer_heuristic_fallback: useHeuristic,
        }),
      });
      setLatestRun(run);
      setAssignments(run.assignments);
      setSuccess(`Optimization complete (${run.solver_used} — status: ${run.status}).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Optimization failed');
    } finally {
      setRunning(false);
    }
  };

  const handleCreateManualAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWarId || !manualPlayerId || !manualOpponentId) return;
    setError(null);
    setSuccess(null);
    try {
      await apiRequest(`/api/v1/wars/${activeWarId}/assignments`, {
        method: 'POST',
        body: JSON.stringify({
          player_id: Number(manualPlayerId),
          opponent_id: Number(manualOpponentId),
          attack_order: 1,
        }),
      });
      setSuccess('Manual assignment created and preserved.');
      await loadOptimizerState();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create manual assignment');
    }
  };

  const handleOverrideTarget = async (assignmentId: number, newOpponentId: number) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/assignments/${assignmentId}`, {
        method: 'PATCH',
        body: JSON.stringify({ opponent_id: newOpponentId }),
      });
      setSuccess('Assignment updated & score recalculated.');
      await loadOptimizerState();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update assignment');
    }
  };

  const handleDeleteAssignment = async (assignmentId: number) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/assignments/${assignmentId}`, { method: 'DELETE' });
      setSuccess('Assignment removed.');
      await loadOptimizerState();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete assignment');
    }
  };

  if (!activeWarId) {
    return (
      <div className="rounded-xl border border-dashed border-slate-700 p-8 text-center text-slate-400">
        Select or create a war on the Dashboard to run the War Allocation Optimizer.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">War Allocation Optimizer</h1>
        <p className="text-sm text-slate-400">
          Google OR-Tools CP-SAT mathematical solver for optimal, duplicate-free attack assignments.
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}
      {success && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {success}
        </div>
      )}

      {/* Controls */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div>
            <label htmlFor="opt-objective" className="block text-xs font-medium text-slate-400 mb-1">
              Allocation Objective
            </label>
            <select
              id="opt-objective"
              value={objective}
              onChange={(e) => setObjective(e.target.value as typeof objective)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              <option value="maximize_stars">Maximize Total Stars</option>
              <option value="maximize_win_prob">Maximize Win Probability</option>
              <option value="safe_cleanup">Safe Cleanup Priority</option>
            </select>
          </div>

          <div>
            <label htmlFor="opt-risk" className="block text-xs font-medium text-slate-400 mb-1">
              Risk Preference
            </label>
            <select
              id="opt-risk"
              value={risk}
              onChange={(e) => setRisk(e.target.value as typeof risk)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              <option value="conservative">Conservative</option>
              <option value="balanced">Balanced</option>
              <option value="aggressive">Aggressive</option>
            </select>
          </div>

          <div>
            <label htmlFor="opt-th-gap" className="block text-xs font-medium text-slate-400 mb-1">
              Max Town Hall Reach Up
            </label>
            <input
              id="opt-th-gap"
              type="number"
              min={0}
              max={5}
              value={maxThGap}
              onChange={(e) => setMaxThGap(Number(e.target.value))}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            />
          </div>

          <button
            type="button"
            onClick={handleRunOptimizer}
            disabled={running}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {running ? 'Solving...' : 'Run Optimizer'}
          </button>
        </div>

        <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
          <input
            type="checkbox"
            checked={useHeuristic}
            onChange={(e) => setUseHeuristic(e.target.checked)}
            className="rounded border-slate-700 bg-slate-950 text-amber-500 focus:ring-amber-500"
          />
          Use deterministic heuristic fallback instead of OR-Tools CP-SAT
        </label>
      </div>

      {/* Add Manual Assignment */}
      <form
        onSubmit={handleCreateManualAssignment}
        className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end"
      >
        <div>
          <label htmlFor="manual-player" className="block text-xs font-medium text-slate-400 mb-1">
            Manual Attacker
          </label>
          <select
            id="manual-player"
            value={manualPlayerId}
            onChange={(e) => setManualPlayerId(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
          >
            {players.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} (TH{p.town_hall_level}, {p.attacks_available} atk)
              </option>
            ))}
          </select>
        </div>
        <div className="md:col-span-2">
          <label htmlFor="manual-opponent" className="block text-xs font-medium text-slate-400 mb-1">
            Manual Target
          </label>
          <select
            id="manual-opponent"
            value={manualOpponentId}
            onChange={(e) => setManualOpponentId(Number(e.target.value))}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
          >
            {opponents.map((o) => (
              <option key={o.id} value={o.id}>
                #{o.map_position} {o.name} (TH{o.town_hall_level}, {o.stars_earned_against}/3★)
              </option>
            ))}
          </select>
        </div>
        <button
          type="submit"
          disabled={!manualPlayerId || !manualOpponentId}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-sky-500/40 bg-sky-500/15 px-4 py-2 text-sm font-medium text-sky-300 hover:bg-sky-500/25 disabled:opacity-50"
        >
          <Plus className="h-4 w-4" /> Add Manual Assignment
        </button>
      </form>

      {/* Latest Run Summary */}
      {latestRun && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Solver & Status</div>
              <div className="mt-1 flex items-center gap-2 text-base font-semibold text-slate-100">
                <Cpu className="h-4 w-4 text-amber-400" />
                <span className="capitalize">{latestRun.status}</span>
              </div>
              <div className="text-xs text-slate-500 mt-0.5">{latestRun.solver_used}</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Total Allocation Score</div>
              <div className="mt-1 text-2xl font-bold text-amber-400">{latestRun.total_score}</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Constraint Validation</div>
              <div className="mt-1 flex items-center gap-1.5 text-sm font-semibold text-emerald-400">
                <CheckCircle2 className="h-4 w-4" />
                {latestRun.constraints_valid ? 'All Constraints Valid' : 'Violations Detected'}
              </div>
              {latestRun.constraint_notes_json.length > 0 && (
                <div className="text-[11px] text-slate-400 mt-1">{latestRun.constraint_notes_json[0]}</div>
              )}
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <div className="text-xs text-slate-400">Unassigned</div>
              <div className="mt-1 text-sm text-slate-200">
                {latestRun.unassigned_players_json.length} players · {latestRun.unassigned_targets_json.length} targets
              </div>
            </div>
          </div>

          {(latestRun.unassigned_players_json.length > 0 || latestRun.unassigned_targets_json.length > 0) && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                  Unassigned Players ({latestRun.unassigned_players_json.length})
                </div>
                {latestRun.unassigned_players_json.length === 0 ? (
                  <div className="text-xs text-slate-500">All available attacks assigned.</div>
                ) : (
                  <ul className="space-y-1 text-xs text-slate-300">
                    {latestRun.unassigned_players_json.map((p) => (
                      <li key={p.player_id}>
                        {p.name} (TH{p.town_hall_level}) — {p.remaining_attacks} attack(s) remaining
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                  Unassigned Targets ({latestRun.unassigned_targets_json.length})
                </div>
                {latestRun.unassigned_targets_json.length === 0 ? (
                  <div className="text-xs text-slate-500">All unstarred targets covered.</div>
                ) : (
                  <ul className="space-y-1 text-xs text-slate-300">
                    {latestRun.unassigned_targets_json.map((t) => (
                      <li key={t.opponent_id}>
                        #{t.map_position} {t.name} (TH{t.town_hall_level})
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Assignments Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <h2 className="text-base font-semibold text-slate-100 mb-4">
          Recommended Attack Assignments ({assignments.length})
        </h2>
        {loading ? (
          <div className="py-6 text-center text-slate-400">Loading assignments...</div>
        ) : assignments.length === 0 ? (
          <div className="py-6 text-center text-slate-400">
            No assignments yet. Click <strong>Run Optimizer</strong> above to generate mathematically optimal matchups.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs text-slate-400">
                <tr>
                  <th className="py-2">Attacker</th>
                  <th className="py-2">Target (Override)</th>
                  <th className="py-2">Exp. Stars</th>
                  <th className="py-2">Success Prob</th>
                  <th className="py-2">Reasoning</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {assignments.map((a) => (
                  <tr key={a.id} className="align-top">
                    <td className="py-3 font-medium text-slate-100">
                      {a.player_name ?? `Player #${a.player_id}`}
                      <div className="text-xs text-slate-400">
                        TH{a.player_th ?? '?'} · Hit #{a.attack_order} · <span className="capitalize">{a.status}</span>
                      </div>
                    </td>
                    <td className="py-3">
                      <select
                        aria-label={`Target for ${a.player_name}`}
                        disabled={a.status === 'executed'}
                        value={a.opponent_id}
                        onChange={(e) => handleOverrideTarget(a.id, Number(e.target.value))}
                        className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-100 disabled:opacity-50"
                      >
                        {opponents.map((o) => (
                          <option key={o.id} value={o.id}>
                            #{o.map_position} {o.name} (TH{o.town_hall_level})
                          </option>
                        ))}
                      </select>
                      {a.is_manual_override && (
                        <div className="text-[11px] text-sky-400 mt-1">Manual Override</div>
                      )}
                    </td>
                    <td className="py-3 font-semibold text-amber-400">{a.expected_stars} ★</td>
                    <td className="py-3">
                      <div className="text-slate-200">{(a.estimated_success_prob * 100).toFixed(0)}%</div>
                      <div className="mt-1">
                        <ProvenanceBadge source={a.prob_source} />
                      </div>
                    </td>
                    <td className="py-3 text-xs text-slate-300 max-w-md">{a.reasoning}</td>
                    <td className="py-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDeleteAssignment(a.id)}
                        aria-label="Delete assignment"
                        className="text-slate-400 hover:text-rose-400 p-1"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
