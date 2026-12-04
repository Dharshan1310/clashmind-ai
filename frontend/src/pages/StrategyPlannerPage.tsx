import React, { useCallback, useEffect, useState } from 'react';
import { ClipboardCheck, Crosshair } from 'lucide-react';
import { apiRequest } from '../api/client';
import { ProvenanceBadge } from '../components/ProvenanceBadge';
import { useAuth } from '../context/AuthContext';
import type { AttackOutcome, AttackPlan, Opponent, Player } from '../types';

export function StrategyPlannerPage() {
  const { activeWarId } = useAuth();
  const [opponents, setOpponents] = useState<Opponent[]>([]);
  const [players, setPlayers] = useState<Player[]>([]);
  const [catalog, setCatalog] = useState<Array<{ name: string; min_th: number; difficulty: string }>>([]);
  const [plans, setPlans] = useState<AttackPlan[]>([]);
  const [outcomes, setOutcomes] = useState<AttackOutcome[]>([]);

  // Plan Form
  const [opponentId, setOpponentId] = useState<number | ''>('');
  const [playerId, setPlayerId] = useState<number | ''>('');
  const [thLevel, setThLevel] = useState(15);
  const [strategyName, setStrategyName] = useState('Queen Charge Hybrid');
  const [troopsText, setTroopsText] = useState('Healer, Hog Rider, Miner');
  const [spellsText, setSpellsText] = useState('Rage, Heal, Freeze');
  const [heroesText, setHeroesText] = useState('Archer Queen, Grand Warden, Royal Champion');
  const [scoutingNotes, setScoutingNotes] = useState('');

  // Outcome Form
  const [outOppId, setOutOppId] = useState<number | ''>('');
  const [outPlayerId, setOutPlayerId] = useState<number | ''>('');
  const [plannedStrat, setPlannedStrat] = useState('Queen Charge Hybrid');
  const [actualStrat, setActualStrat] = useState('Queen Charge Hybrid');
  const [stars, setStars] = useState(3);
  const [destruction, setDestruction] = useState(100);
  const [execNotes, setExecNotes] = useState('');

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!activeWarId) return;
    try {
      const [warDetail, cat, planList, outcomeList] = await Promise.all([
        apiRequest<{ players: Player[]; opponents: Opponent[] }>(`/api/v1/wars/${activeWarId}`),
        apiRequest<Array<{ name: string; min_th: number; difficulty: string }>>('/api/v1/strategy/catalog'),
        apiRequest<AttackPlan[]>(`/api/v1/wars/${activeWarId}/strategy/plans`),
        apiRequest<AttackOutcome[]>(`/api/v1/wars/${activeWarId}/strategy/outcomes`),
      ]);
      setPlayers(warDetail.players);
      setOpponents(warDetail.opponents);
      setCatalog(cat);
      setPlans(planList);
      setOutcomes(outcomeList);
      if (warDetail.opponents.length > 0 && !opponentId) {
        setOpponentId(warDetail.opponents[0].id);
        setOutOppId(warDetail.opponents[0].id);
      }
      if (warDetail.players.length > 0 && !playerId) {
        setPlayerId(warDetail.players[0].id);
        setOutPlayerId(warDetail.players[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load strategy data');
    }
  }, [activeWarId, opponentId, playerId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreatePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWarId || !opponentId) return;
    setError(null);
    setSuccess(null);
    try {
      await apiRequest(`/api/v1/wars/${activeWarId}/strategy/plans`, {
        method: 'POST',
        body: JSON.stringify({
          opponent_id: Number(opponentId),
          player_id: playerId ? Number(playerId) : null,
          town_hall_level: thLevel,
          strategy_name: strategyName,
          available_troops: troopsText.split(',').map((s) => s.trim()).filter(Boolean),
          available_spells: spellsText.split(',').map((s) => s.trim()).filter(Boolean),
          hero_availability: heroesText.split(',').map((s) => s.trim()).filter(Boolean),
          manual_scouting_notes: scoutingNotes || null,
        }),
      });
      setSuccess('Structured attack plan generated and saved.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate attack plan');
    }
  };

  const handleRecordOutcome = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeWarId || !outOppId || !outPlayerId) return;
    setError(null);
    setSuccess(null);
    try {
      await apiRequest(`/api/v1/wars/${activeWarId}/strategy/outcomes`, {
        method: 'POST',
        body: JSON.stringify({
          opponent_id: Number(outOppId),
          player_id: Number(outPlayerId),
          planned_strategy: plannedStrat,
          actual_strategy: actualStrat,
          stars_achieved: stars,
          destruction_percentage: destruction,
          execution_notes: execNotes || null,
        }),
      });
      setExecNotes('');
      setSuccess('Attack outcome recorded and opponent/player stats updated.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to record outcome');
    }
  };

  if (!activeWarId) {
    return (
      <div className="rounded-xl border border-dashed border-slate-700 p-8 text-center text-slate-400">
        Select or create a war on the Dashboard to plan attacks.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Attack Strategy Planner &amp; Analyzer</h1>
        <p className="text-sm text-slate-400">
          Generate manual-scouting-based attack plans and record real attack outcomes.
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Generate Attack Plan */}
        <form onSubmit={handleCreatePlan} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <Crosshair className="h-4 w-4 text-amber-400" /> Generate Attack Plan
          </h2>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Opponent Target</label>
              <select
                required
                value={opponentId}
                onChange={(e) => setOpponentId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              >
                {opponents.map((o) => (
                  <option key={o.id} value={o.id}>#{o.map_position} {o.name} (TH{o.town_hall_level})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Strategy</label>
              <select
                value={strategyName}
                onChange={(e) => setStrategyName(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              >
                {catalog.map((c) => (
                  <option key={c.name} value={c.name}>{c.name} (TH{c.min_th}+)</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Attacker</label>
              <select
                value={playerId}
                onChange={(e) => setPlayerId(e.target.value ? Number(e.target.value) : '')}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              >
                <option value="">Unassigned</option>
                {players.map((p) => (
                  <option key={p.id} value={p.id}>{p.name} (TH{p.town_hall_level})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Attacker TH Level</label>
              <input
                type="number"
                min={1}
                max={17}
                value={thLevel}
                onChange={(e) => setThLevel(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Available Troops (comma-separated)</label>
            <input
              type="text"
              value={troopsText}
              onChange={(e) => setTroopsText(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Available Spells &amp; Heroes</label>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                value={spellsText}
                onChange={(e) => setSpellsText(e.target.value)}
                placeholder="Spells"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
              <input
                type="text"
                value={heroesText}
                onChange={(e) => setHeroesText(e.target.value)}
                placeholder="Heroes"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Manual Scouting Notes</label>
            <textarea
              rows={2}
              value={scoutingNotes}
              onChange={(e) => setScoutingNotes(e.target.value)}
              placeholder="Describe exposed defenses, inferno modes, CC lure path..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={!opponentId}
            className="w-full rounded-lg bg-amber-500 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            Generate Structured Plan
          </button>
        </form>

        {/* Record Attack Outcome */}
        <form onSubmit={handleRecordOutcome} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <ClipboardCheck className="h-4 w-4 text-emerald-400" /> Record Attack Outcome
          </h2>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Attacker</label>
              <select
                required
                value={outPlayerId}
                onChange={(e) => setOutPlayerId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              >
                {players.map((p) => (
                  <option key={p.id} value={p.id}>{p.name} (TH{p.town_hall_level})</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Target</label>
              <select
                required
                value={outOppId}
                onChange={(e) => setOutOppId(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              >
                {opponents.map((o) => (
                  <option key={o.id} value={o.id}>#{o.map_position} {o.name}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Planned Strategy</label>
              <input
                type="text"
                required
                value={plannedStrat}
                onChange={(e) => setPlannedStrat(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Actual Strategy Used</label>
              <input
                type="text"
                required
                value={actualStrat}
                onChange={(e) => setActualStrat(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Stars Achieved (0-3)</label>
              <input
                type="number"
                min={0}
                max={3}
                value={stars}
                onChange={(e) => setStars(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Destruction %</label>
              <input
                type="number"
                min={0}
                max={100}
                step={0.5}
                value={destruction}
                onChange={(e) => setDestruction(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Execution Notes</label>
            <textarea
              rows={2}
              value={execNotes}
              onChange={(e) => setExecNotes(e.target.value)}
              placeholder="What worked or failed during execution?"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={!outOppId || !outPlayerId}
            className="w-full rounded-lg bg-emerald-600 py-2 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            Record Outcome
          </button>
        </form>
      </div>

      {/* Saved Plans */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <h2 className="text-base font-semibold text-slate-100">Generated Attack Plans ({plans.length})</h2>
        {plans.length === 0 ? (
          <div className="text-sm text-slate-400">No attack plans generated for this war yet.</div>
        ) : (
          <div className="space-y-4">
            {plans.map((p) => (
              <div key={p.id} className="rounded-lg border border-slate-800 bg-slate-950/70 p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold text-amber-300">{p.strategy_name} (TH{p.town_hall_level})</div>
                  <div className="flex gap-1.5">
                    {Object.entries(p.data_provenance_json).map(([k, v]) => (
                      <ProvenanceBadge key={k} source={v} />
                    ))}
                  </div>
                </div>
                <p className="text-sm text-slate-200">{p.suitability_explanation}</p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2 pt-1">
                  {p.phases_json.map((ph) => (
                    <div key={ph.phase_number} className="rounded border border-slate-800 bg-slate-900 p-2.5 text-xs">
                      <div className="font-semibold text-slate-200">
                        {ph.phase_number}. {ph.phase_name} ({ph.timing_seconds})
                      </div>
                      <div className="text-slate-400 mt-1">{ph.objective}</div>
                    </div>
                  ))}
                </div>
                <div className="text-xs text-rose-300/90 space-y-0.5 pt-1">
                  {p.uncertainties_risks_json.map((r, i) => (
                    <div key={i}>⚠ {r}</div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recent Outcomes */}
      {outcomes.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <h2 className="text-base font-semibold text-slate-100">Recorded Attack Outcomes ({outcomes.length})</h2>
          <div className="space-y-2">
            {outcomes.map((o) => (
              <div key={o.id} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-sm flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="font-medium text-slate-100">{o.plan_vs_actual_diff}</div>
                  {o.execution_notes && <div className="text-xs text-slate-400 mt-0.5">{o.execution_notes}</div>}
                </div>
                <span className="text-amber-400 font-bold shrink-0">{o.stars_achieved} ★ · {o.destruction_percentage}%</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
