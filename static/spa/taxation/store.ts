// @ts-nocheck
import { MelodiStore } from '/static/base/melodiJS/index.js';

const API_BASE = '/api/melodi_taxation';

function unwrapData(res: any, fallback: any = []): any {
  if (!res) return fallback;
  if (typeof res === 'object' && 'data' in res && res.data !== undefined) return res.data;
  return res;
}

function extractError(err: any, fallback: string): string {
  return err?.data?.error?.message || err?.response?.error?.message || err?.message || fallback;
}

export const store = new MelodiStore({
  state: {
    activeTab: 'taxes', // taxes | zones | rules | simulator
    stats: { taxes: 0, active_taxes: 0, zones: 0, rules: 0 },
    taxes: [] as any[],
    zones: [] as any[],
    rules: [] as any[],
    search: '',
    simResult: null as any,
    loading: false,
    saving: false,
    seeding: false,
    error: null as string | null,
  },

  mutations: {
    SET_TAB(state, tab: string) {
      state.activeTab = ['taxes', 'zones', 'rules', 'simulator'].includes(tab) ? tab : 'taxes';
    },
    SET_STATS(state, stats: any) {
      state.stats = {
        taxes: Number(stats?.taxes || 0),
        active_taxes: Number(stats?.active_taxes || 0),
        zones: Number(stats?.zones || 0),
        rules: Number(stats?.rules || 0),
      };
    },
    SET_TAXES(state, items: any[]) {
      state.taxes = Array.isArray(items) ? items : [];
    },
    SET_ZONES(state, items: any[]) {
      state.zones = Array.isArray(items) ? items : [];
    },
    SET_RULES(state, items: any[]) {
      state.rules = Array.isArray(items) ? items : [];
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
    },
    SET_SIM_RESULT(state, res: any) {
      state.simResult = res;
    },
    SET_LOADING(state, flag: boolean) {
      state.loading = Boolean(flag);
    },
    SET_SAVING(state, flag: boolean) {
      state.saving = Boolean(flag);
    },
    SET_SEEDING(state, flag: boolean) {
      state.seeding = Boolean(flag);
    },
    SET_ERROR(state, err: string | null) {
      state.error = err;
    },
  },

  actions: {
    async fetchAll({ state, commit }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_LOADING', true);
      commit('SET_ERROR', null);
      try {
        const params = new URLSearchParams({ limit: '200' });
        if (state.search.trim()) params.set('search', state.search.trim());
        const [statsRes, taxesRes, zonesRes, rulesRes] = await Promise.all([
          api.get(`${API_BASE}/stats`, { notifyOnError: false }),
          api.get(`${API_BASE}/taxes?${params.toString()}`, { notifyOnError: false }),
          api.get(`${API_BASE}/zones?limit=200`, { notifyOnError: false }),
          api.get(`${API_BASE}/rules?limit=200`, { notifyOnError: false }),
        ]);
        commit('SET_STATS', unwrapData(statsRes, {}));
        commit('SET_TAXES', unwrapData(taxesRes, []));
        commit('SET_ZONES', unwrapData(zonesRes, []));
        commit('SET_RULES', unwrapData(rulesRes, []));
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Erreur lors du chargement de la fiscalité.'));
      } finally {
        commit('SET_LOADING', false);
      }
    },

    async saveEntity({ commit, dispatch }: any, { type, id, payload, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_SAVING', true);
      commit('SET_ERROR', null);
      try {
        const base = `${API_BASE}/${type}`;
        if (id) {
          await api.put(`${base}/${encodeURIComponent(String(id))}`, payload, { notifyOnSuccess: successMessage });
        } else {
          await api.post(base, payload, { notifyOnSuccess: successMessage });
        }
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Enregistrement impossible.'));
        return false;
      } finally {
        commit('SET_SAVING', false);
      }
    },

    async deleteEntity({ commit, dispatch }: any, { type, id, successMessage }: any) {
      const api = (window as any).melodi?.api;
      if (!api) return false;
      commit('SET_ERROR', null);
      try {
        await api.delete(`${API_BASE}/${type}/${encodeURIComponent(String(id))}`, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
        return true;
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Suppression impossible.'));
        return false;
      }
    },

    async calculate({ commit }: any, payload: any) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_ERROR', null);
      try {
        const res = await api.post(`${API_BASE}/calculate`, payload, { notifyOnError: false });
        commit('SET_SIM_RESULT', unwrapData(res, null));
      } catch (err: any) {
        commit('SET_SIM_RESULT', null);
        commit('SET_ERROR', extractError(err, 'Calcul impossible.'));
      }
    },

    async seedDefaults({ commit, dispatch }: any, successMessage: string) {
      const api = (window as any).melodi?.api;
      if (!api) return;
      commit('SET_SEEDING', true);
      commit('SET_ERROR', null);
      try {
        await api.post(`${API_BASE}/seed`, {}, { notifyOnSuccess: successMessage });
        await dispatch('fetchAll');
      } catch (err: any) {
        commit('SET_ERROR', extractError(err, 'Initialisation impossible.'));
      } finally {
        commit('SET_SEEDING', false);
      }
    },
  },
});
