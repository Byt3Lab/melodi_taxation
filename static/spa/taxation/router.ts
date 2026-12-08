// @ts-nocheck
import { MelodiRouter } from '/static/base/melodiJS/index.js';

const EmptyView = { template: '<div></div>' };

export const router = new MelodiRouter({
  mode: 'hash',
  routes: [
    { path: '/', name: 'taxation-root', component: EmptyView },
    { path: '/taxes', name: 'taxation-taxes', component: EmptyView },
    { path: '/zones', name: 'taxation-zones', component: EmptyView },
    { path: '/rules', name: 'taxation-rules', component: EmptyView },
    { path: '/simulator', name: 'taxation-simulator', component: EmptyView },
    { path: '*', name: 'taxation-fallback', component: EmptyView },
  ],
});
