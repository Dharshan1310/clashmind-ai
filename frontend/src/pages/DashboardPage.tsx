import React, { useCallback, useEffect, useState } from 'react';
import { Plus, ShieldAlert, Sparkles, Swords, Trash2, Users } from 'lucide-react';
import { apiRequest } from '../api/client';
import { ConfirmModal } from '../components/ConfirmModal';
import { useAuth } from '../context/AuthContext';
import type { Clan, WarDetail } from '../types';

export function DashboardPage() {
  const { activeWarId, setActiveWarId, refreshWars } = useAuth();
  const [clans, setClans] = useState<Clan[]>([]);
  const [warDetail, setWarDetail] = useState<WarDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Forms
  const [clanName, setClanName] = useState('');
  const [clanTag, setClanTag] = useState('');
  const [oppClanName, setOppClanName] = useState('');
  const [warSize, setWarSize] = useState(15);
  const [selectedClanId, setSelectedClanId] = useState<number | ''>('');

  // Player form
  const [pName, setPName] = useState('');
  const [pTag, setPTag] = useState('');
  const [pTh, setPTh] = useState(15);
  const [pHero, setPHero] = useState(80);
  const [pOff, setPOff] = useState(82);

  // Opponent form
  const [oPos, setOPos] = useState(1);
  const [oName, setOName] = useState('');
  const [oTh, setOTh] = useState(15);
  const [oDef, setODef] = useState(78);

  const [confirmDelete, setConfirmDelete] = useState<{ type: 'player' | 'opponent'; id: number; label: string } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const clanList = await apiRequest<Clan[]>('/api/v1/clans');
      setClans(clanList);
      if (clanList.length > 0 && !selectedClanId) {
        setSelectedClanId(clanList[0].id);
      }
      if (activeWarId) {
        const detail = await apiRequest<WarDetail>(`/api/v1/wars/${activeWarId}`);
        setWarDetail(detail);
      } else {
        setWarDetail(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  }, [activeWarId, selectedClanId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSeedSample = async () => {
    setError(null);
    setSuccess(null);
    try {
      const res = await apiRequest<{ message: string; war_id?: number }>('/api/v1/settings/seed-sample', {
        method: 'POST',
      });
      await refreshWars();
      if (res.war_id) setActiveWarId(res.war_id);
      setSuccess(res.message);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to seed sample data');
    }
  };

  const handleCreateClan = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await apiRequest<Clan>('/api/v1/clans', {
        method: 'POST',
        body: JSON.stringify({ name: clanName, tag: clanTag, clan_level: 12 }),
      });
      setClanName('');
      setClanTag('');
      setSelectedClanId(created.id);
      setSuccess(`Clan '${created.name}' created.`);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create clan');
    }
  };

  const handleCreateWar = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedClanId) return;
    setError(null);
    try {
      const war = await apiRequest<{ id: number; opponent_clan_name: string }>('/api/v1/wars', {
        method: 'POST',
        body: JSON.stringify({
          clan_id: Number(selectedClanId),
          opponent_clan_name: oppClanName,
          war_size: warSize,
          attacks_per_member: 2,
        }),
      });
      setOppClanName('');
      await refreshWars();
      setActiveWarId(war.id);
      setSuccess(`War vs '${war.opponent_clan_name}' created.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create war');
    }
  };

  const handleAddPlayer = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!warDetail) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/clans/${warDetail.clan_id}/players`, {
        method: 'POST',
        body: JSON.stringify({
          name: pName,
          player_tag: pTag,
          town_hall_level: pTh,
          hero_strength_score: pHero,
          offense_score: pOff,
          war_opt_in: true,
          attacks_available: 2,
        }),
      });
      setPName('');
      setPTag('');
      setSuccess('Player added to clan roster.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add player');
    }
  };

  const handleAddOpponent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!warDetail) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/wars/${warDetail.id}/opponents`, {
        method: 'POST',
        body: JSON.stringify({
          map_position: oPos,
          name: oName,
          town_hall_level: oTh,
          defensive_strength: oDef,
          difficulty_rating: oDef,
          strategic_value: 1.2,
        }),
      });
      setOName('');
      setOPos((prev) => prev + 1);
      setSuccess('Enemy base added.');
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add opponent');
    }
  };

  const executeDelete = async () => {
    if (!confirmDelete) return;
    try {
      const path =
        confirmDelete.type === 'player'
          ? `/api/v1/players/${confirmDelete.id}`
          : `/api/v1/opponents/${confirmDelete.id}`;
      await apiRequest(path, { method: 'DELETE' });
      setSuccess(`${confirmDelete.label} removed.`);
      setConfirmDelete(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed');
      setConfirmDelete(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">War Command Dashboard</h1>
          <p className="text-sm text-slate-400">
            Manage your clan roster, active wars, and enemy map targets.
          </p>
        </div>
        <button
          type="button"
          onClick={handleSeedSample}
          className="inline-flex items-center gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-sm font-medium text-amber-300 hover:bg-amber-500/20"
        >
          <Sparkles className="h-4 w-4" />
          Load Sample War (Dev)
        </button>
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

      {/* Setup Clan & War */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleCreateClan} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <Users className="h-4 w-4 text-amber-400" /> Create Clan
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              required
              placeholder="Clan Name"
              value={clanName}
              onChange={(e) => setClanName(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              placeholder="Tag (e.g. #2Y89ABC)"
              value={clanTag}
              onChange={(e) => setClanTag(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-slate-100 hover:bg-slate-700 border border-slate-700"
          >
            <Plus className="h-4 w-4" /> Add Clan
          </button>
        </form>

        <form onSubmit={handleCreateWar} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
            <Swords className="h-4 w-4 text-amber-400" /> Start New War
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select
              required
              value={selectedClanId}
              onChange={(e) => setSelectedClanId(e.target.value ? Number(e.target.value) : '')}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              <option value="">Select Clan</option>
              {clans.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
            <input
              type="text"
              required
              placeholder="Opponent Clan Name"
              value={oppClanName}
              onChange={(e) => setOppClanName(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            />
            <select
              value={warSize}
              onChange={(e) => setWarSize(Number(e.target.value))}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              {[5, 10, 15, 20, 25, 30, 40, 50].map((s) => (
                <option key={s} value={s}>{s}v{s}</option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={!selectedClanId}
            className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" /> Create War
          </button>
        </form>
      </div>

      {/* Active War Roster & Opponents */}
      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center text-slate-400">
          Loading war command data...
        </div>
      ) : !warDetail ? (
        <div className="rounded-xl border border-dashed border-slate-700 bg-slate-900/30 p-8 text-center text-slate-400">
          No active war selected. Create a clan & war above or click <strong>Load Sample War (Dev)</strong>.
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          {/* Clan Roster */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-100">
                Clan Roster ({warDetail.players.length})
              </h2>
              <span className="text-xs text-slate-400">{warDetail.clan.name}</span>
            </div>

            <form onSubmit={handleAddPlayer} className="grid grid-cols-2 sm:grid-cols-6 gap-2">
              <input
                type="text"
                required
                placeholder="Player Name"
                value={pName}
                onChange={(e) => setPName(e.target.value)}
                className="col-span-2 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <input
                type="text"
                required
                placeholder="#TAG"
                value={pTag}
                onChange={(e) => setPTag(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <input
                type="number"
                min={1}
                max={17}
                value={pTh}
                onChange={(e) => setPTh(Number(e.target.value))}
                title="Town Hall Level"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <input
                type="number"
                min={0}
                max={100}
                value={pHero}
                onChange={(e) => { setPHero(Number(e.target.value)); setPOff(Number(e.target.value)); }}
                title="Hero/Offense Score"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <button
                type="submit"
                className="rounded-lg bg-amber-500 px-3 py-1.5 text-sm font-semibold text-slate-950 hover:bg-amber-400"
              >
                Add
              </button>
            </form>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs text-slate-400">
                  <tr>
                    <th className="py-2">Player</th>
                    <th className="py-2">TH</th>
                    <th className="py-2">Hero/Off</th>
                    <th className="py-2">Atks</th>
                    <th className="py-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {warDetail.players.map((p) => (
                    <tr key={p.id}>
                      <td className="py-2 font-medium text-slate-200">
                        {p.name} <span className="text-xs text-slate-500">{p.player_tag}</span>
                      </td>
                      <td className="py-2">TH{p.town_hall_level}</td>
                      <td className="py-2 text-slate-300">{p.hero_strength_score}/{p.offense_score}</td>
                      <td className="py-2">{p.attacks_available}</td>
                      <td className="py-2 text-right">
                        <button
                          type="button"
                          onClick={() => setConfirmDelete({ type: 'player', id: p.id, label: p.name })}
                          aria-label={`Delete ${p.name}`}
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
          </div>

          {/* Enemy Targets */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
                <ShieldAlert className="h-4 w-4 text-rose-400" />
                Enemy Map ({warDetail.opponents.length})
              </h2>
              <span className="text-xs text-slate-400">vs {warDetail.opponent_clan_name}</span>
            </div>

            <form onSubmit={handleAddOpponent} className="grid grid-cols-2 sm:grid-cols-6 gap-2">
              <input
                type="number"
                min={1}
                max={50}
                value={oPos}
                onChange={(e) => setOPos(Number(e.target.value))}
                placeholder="#"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <input
                type="text"
                required
                placeholder="Enemy Name"
                value={oName}
                onChange={(e) => setOName(e.target.value)}
                className="col-span-2 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <input
                type="number"
                min={1}
                max={17}
                value={oTh}
                onChange={(e) => setOTh(Number(e.target.value))}
                title="Enemy TH"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <input
                type="number"
                min={0}
                max={100}
                value={oDef}
                onChange={(e) => setODef(Number(e.target.value))}
                title="Defensive Strength"
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-sm"
              />
              <button
                type="submit"
                className="rounded-lg bg-rose-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-rose-500"
              >
                Add
              </button>
            </form>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-800 text-xs text-slate-400">
                  <tr>
                    <th className="py-2">#</th>
                    <th className="py-2">Base</th>
                    <th className="py-2">TH</th>
                    <th className="py-2">Stars</th>
                    <th className="py-2">Scouted</th>
                    <th className="py-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {warDetail.opponents.map((o) => (
                    <tr key={o.id}>
                      <td className="py-2 font-mono text-slate-400">#{o.map_position}</td>
                      <td className="py-2 font-medium text-slate-200">{o.name}</td>
                      <td className="py-2">TH{o.town_hall_level}</td>
                      <td className="py-2 text-amber-400">{o.stars_earned_against}/3 ★</td>
                      <td className="py-2">
                        {o.scouting ? (
                          <span className="text-xs text-emerald-400">Yes</span>
                        ) : (
                          <span className="text-xs text-slate-500">No</span>
                        )}
                      </td>
                      <td className="py-2 text-right">
                        <button
                          type="button"
                          onClick={() => setConfirmDelete({ type: 'opponent', id: o.id, label: o.name })}
                          aria-label={`Delete ${o.name}`}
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
          </div>
        </div>
      )}

      <ConfirmModal
        open={confirmDelete !== null}
        title="Confirm Removal"
        description={`Remove ${confirmDelete?.label} from this war? Associated assignments will be removed.`}
        confirmLabel="Remove"
        onConfirm={executeDelete}
        onCancel={() => setConfirmDelete(null)}
      />
    </div>
  );
}
