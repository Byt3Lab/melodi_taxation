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
    taxesTotal: 0,
    taxesPage: 1,
    taxesPerPage: 20,
    zones: [] as any[],
    zonesTotal: 0,
    zonesPage: 1,
    zonesPerPage: 20,
    rules: [] as any[],
    rulesTotal: 0,
    rulesPage: 1,
    rulesPerPage: 20,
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
    SET_TAXES_META(state, total: number) {
      state.taxesTotal = Math.max(0, Number(total) || 0);
    },
    SET_TAXES_PAGE(state, page: number) {
      state.taxesPage = Math.max(1, Number(page) || 1);
    },
    SET_TAXES_PER_PAGE(state, perPage: number) {
      state.taxesPerPage = Math.max(1, Number(perPage) || 20);
      state.taxesPage = 1;
    },
    SET_ZONES(state, items: any[]) {
      state.zones = Array.isArray(items) ? items : [];
    },
    SET_ZONES_META(state, total: number) {
      state.zonesTotal = Math.max(0, Number(total) || 0);
    },
    SET_ZONES_PAGE(state, page: number) {
      state.zonesPage = Math.max(1, Number(page) || 1);
    },
    SET_ZONES_PER_PAGE(state, perPage: number) {
      state.zonesPerPage = Math.max(1, Number(perPage) || 20);
      state.zonesPage = 1;
    },
    SET_RULES(state, items: any[]) {
      state.rules = Array.isArray(items) ? items : [];
    },
    SET_RULES_META(state, total: number) {
      state.rulesTotal = Math.max(0, Number(total) || 0);
    },
    SET_RULES_PAGE(state, page: number) {
      state.rulesPage = Math.max(1, Number(page) || 1);
    },
    SET_RULES_PER_PAGE(state, perPage: number) {
      state.rulesPerPage = Math.max(1, Number(perPage) || 20);
      state.rulesPage = 1;
    },
    SET_SEARCH(state, val: string) {
      state.search = val || '';
      state.taxesPage = 1;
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
        const tPerPage = Math.max(1, Number(state.taxesPerPage) || 20);
        const tPage = Math.max(1, Number(state.taxesPage) || 1);
        const taxParams = new URLSearchParams({
          limit: String(tPerPage),
          offset: String((tPage - 1) * tPerPage),
        });
        if (state.search.trim()) taxParams.set('search', state.search.trim());

        const zPerPage = Math.max(1, Number(state.zonesPerPage) || 20);
        const zPage = Math.max(1, Number(state.zonesPage) || 1);
        const zoneParams = new URLSearchParams({
          limit: String(zPerPage),
          offset: String((zPage - 1) * zPerPage),
        });

        const rPerPage = Math.max(1, Number(state.rulesPerPage) || 20);
        const rPage = Math.max(1, Number(state.rulesPage) || 1);
        const ruleParams = new URLSearchParams({
          limit: String(rPerPage),
          offset: String((rPage - 1) * rPerPage),
        });

        const [statsRes, taxesRes, zonesRes, rulesRes] = await Promise.all([
          api.get(`${API_BASE}/stats`, { notifyOnError: false }),
          api.get(`${API_BASE}/taxes?${taxParams.toString()}`, { notifyOnError: false }),
          api.get(`${API_BASE}/zones?${zoneParams.toString()}`, { notifyOnError: false }),
          api.get(`${API_BASE}/rules?${ruleParams.toString()}`, { notifyOnError: false }),
        ]);
        const taxes = unwrapData(taxesRes, []);
        const zones = unwrapData(zonesRes, []);
        const rules = unwrapData(rulesRes, []);
        commit('SET_STATS', unwrapData(statsRes, {}));
        commit('SET_TAXES', taxes);
        commit('SET_TAXES_META', taxesRes?.meta?.total ?? (Array.isArray(taxes) ? taxes.length : 0));
        commit('SET_ZONES', zones);
        commit('SET_ZONES_META', zonesRes?.meta?.total ?? (Array.isArray(zones) ? zones.length : 0));
        commit('SET_RULES', rules);
        commit('SET_RULES_META', rulesRes?.meta?.total ?? (Array.isArray(rules) ? rules.length : 0));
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
