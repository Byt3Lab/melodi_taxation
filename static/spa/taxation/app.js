import{createApp as c}from"/static/base/melodiJS/index.js";import{store as o}from"./store.js";import{router as d}from"./router.js";function r(){const t=document.getElementById("melodi-taxation-i18n");if(!t)return{};try{return JSON.parse(t.textContent||"{}")}catch{return{}}}function b(t,s){const a=window._url;if(typeof a=="function")return a("icons",s?{name:t,fill:s}:{name:t});const l=new URLSearchParams({name:t});return s&&l.set("fill",s),`/static_base_icons?${l.toString()}`}function n(){if(!document.getElementById("melodi-taxation-app"))return;const s=r();let a=null;const l=c({store:o,router:d,data(){return{labels:s,modalType:null,editingId:null,taxForm:{code:"",name:"",description:"",rate:"19.25",tax_type:"percentage",scope:"both",country_code:"",is_default:!1,is_active:!0},zoneForm:{code:"",name:"",description:"",country_codes_text:"",is_active:!0},ruleForm:{name:"",tax_id:"",tax_zone_id:"",scope:"both",product_category:"",override_rate:"",priority:10,is_exempt:!1,is_active:!0},simForm:{amount:"10000",tax_id:"",price_includes_tax:!1}}},computed:{newBtnLabel(){const e=this.$store.state.activeTab;return e==="zones"?this.labels.newZone||"Nouvelle zone":e==="rules"?this.labels.newRule||"Nouvelle r\xE8gle":this.labels.newTax||"Nouvelle taxe"}},template:`
      <div>
        <div class="d-flex flex-column flex-md-row justify-content-between align-items-stretch align-items-md-center gap-3 mb-3">
          <div>
            <h1 class="h4 fw-bold mb-1">[[ labels.title ]]</h1>
            <p class="text-muted small mb-0">[[ labels.subtitle ]]</p>
          </div>
          <div class="d-flex flex-column flex-sm-row gap-2">
            <button type="button" class="ds-btn ds-btn-outline ds-btn-sm" :disabled="$store.state.seeding" @click="onSeed">
              <img :src="icon('auto_fix_high')" alt="" width="16" height="16">
              <span>[[ labels.seedDefaults ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-secondary ds-btn-sm" :disabled="$store.state.loading" @click="$store.dispatch('fetchAll')">
              <img :src="icon('refresh')" alt="" width="16" height="16">
              <span>[[ labels.refresh ]]</span>
            </button>
            <button type="button" class="ds-btn ds-btn-primary ds-btn-sm" @click="openNewModal">
              <img :src="icon('add', 'white')" alt="" width="16" height="16">
              <span>[[ newBtnLabel ]]</span>
            </button>
          </div>
        </div>

        <div v-if="$store.state.error" class="ds-alert ds-alert-danger mb-3 d-flex justify-content-between align-items-center">
          <span>[[ $store.state.error ]]</span>
          <button type="button" class="ds-close-btn" @click="$store.commit('SET_ERROR', null)">\u2715</button>
        </div>

        <!-- KPIs -->
        <div class="row g-2 g-md-3 mb-3">
          <div class="col-6 col-md-3">
            <div class="tax-kpi-card">
              <div class="tax-kpi-icon"><img :src="icon('percent', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="tax-kpi-value">[[ $store.state.stats.taxes ]]</div>
                <div class="tax-kpi-label">[[ labels.kpiTaxes ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="tax-kpi-card">
              <div class="tax-kpi-icon"><img :src="icon('check_circle', '#10b981')" alt="" width="20" height="20"></div>
              <div>
                <div class="tax-kpi-value">[[ $store.state.stats.active_taxes ]]</div>
                <div class="tax-kpi-label">[[ labels.kpiActive ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="tax-kpi-card">
              <div class="tax-kpi-icon"><img :src="icon('public', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="tax-kpi-value">[[ $store.state.stats.zones ]]</div>
                <div class="tax-kpi-label">[[ labels.kpiZones ]]</div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="tax-kpi-card">
              <div class="tax-kpi-icon"><img :src="icon('rule', '#4f46e5')" alt="" width="20" height="20"></div>
              <div>
                <div class="tax-kpi-value">[[ $store.state.stats.rules ]]</div>
                <div class="tax-kpi-label">[[ labels.kpiRules ]]</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Onglets -->
        <div class="ds-card p-3 mb-3">
          <div class="tax-tabs-scroll mb-3">
            <button type="button" class="ds-btn ds-btn-sm tax-tab-btn" :class="$store.state.activeTab === 'taxes' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('taxes')">[[ labels.tabTaxes ]]</button>
            <button type="button" class="ds-btn ds-btn-sm tax-tab-btn" :class="$store.state.activeTab === 'zones' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('zones')">[[ labels.tabZones ]]</button>
            <button type="button" class="ds-btn ds-btn-sm tax-tab-btn" :class="$store.state.activeTab === 'rules' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('rules')">[[ labels.tabRules ]]</button>
            <button type="button" class="ds-btn ds-btn-sm tax-tab-btn" :class="$store.state.activeTab === 'simulator' ? 'ds-btn-primary' : 'ds-btn-secondary'" @click="setTab('simulator')">[[ labels.tabSimulator ]]</button>
          </div>
          <div v-if="$store.state.activeTab === 'taxes'">
            <input type="search" class="ds-input w-100" :value="$store.state.search" :placeholder="labels.searchPlaceholder" @input="onSearch($event.target.value)" />
          </div>
        </div>

        <div v-if="$store.state.loading" class="ds-card p-3">
          <div class="ds-skeleton-line mb-2" style="height: 44px;"></div>
          <div class="ds-skeleton-line" style="height: 44px;"></div>
        </div>

        <!-- TAXES -->
        <div v-else-if="$store.state.activeTab === 'taxes'">
          <div v-if="$store.state.taxes.length === 0" class="ds-card p-4 text-center">
            <h2 class="h6 fw-bold mb-1">[[ labels.emptyTitle ]]</h2>
            <p class="text-muted small mb-0">[[ labels.emptyDesc ]]</p>
          </div>
          <div v-else class="ds-card p-0 overflow-hidden">
            <div class="table-responsive">
              <table class="ds-table w-100 mb-0">
                <thead>
                  <tr>
                    <th>[[ labels.colCode ]]</th>
                    <th>[[ labels.colName ]]</th>
                    <th>[[ labels.colRate ]]</th>
                    <th class="d-none d-md-table-cell">[[ labels.colCountry ]]</th>
                    <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                    <th>[[ labels.colStatus ]]</th>
                    <th class="text-end">[[ labels.colActions ]]</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="t in $store.state.taxes" :key="t.id">
                    <td><span class="ds-badge ds-badge-neutral tax-code-chip">[[ t.code ]]</span></td>
                    <td class="fw-semibold">[[ t.name ]]</td>
                    <td>[[ t.rate ]][[ t.tax_type === 'percentage' ? ' %' : '' ]]</td>
                    <td class="d-none d-md-table-cell">[[ t.country_code || '\u2014' ]]</td>
                    <td class="d-none d-md-table-cell"><span class="ds-badge ds-badge-info ds-badge-pill">[[ t.source_module ]]</span></td>
                    <td>
                      <span class="ds-badge ds-badge-pill" :class="t.is_active ? 'ds-badge-success' : 'ds-badge-neutral'">
                        [[ t.is_active ? labels.statusActive : labels.statusInactive ]]
                      </span>
                    </td>
                    <td class="text-end text-nowrap">
                      <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditTax(t)"><img :src="icon('edit')" alt="" width="16" height="16"></button>
                      <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete('taxes', t.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="px-3 pb-2">
              <ds-pagination
                :page="$store.state.taxesPage"
                :per-page="$store.state.taxesPerPage"
                :total="$store.state.taxesTotal"
                @page-change="onTaxesPageChange"
                @per-page-change="onTaxesPerPageChange"
              ></ds-pagination>
            </div>
          </div>
        </div>

        <!-- ZONES -->
        <div v-else-if="$store.state.activeTab === 'zones'" class="ds-card p-0 overflow-hidden">
          <div class="table-responsive">
            <table class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colCode ]]</th>
                  <th>[[ labels.colName ]]</th>
                  <th class="d-none d-sm-table-cell">[[ labels.colCountries ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="z in $store.state.zones" :key="z.id">
                  <td><span class="ds-badge ds-badge-info tax-code-chip">[[ z.code ]]</span></td>
                  <td class="fw-semibold">[[ z.name ]]</td>
                  <td class="d-none d-sm-table-cell">[[ (z.country_codes || []).join(', ') || '\u2014' ]]</td>
                  <td class="d-none d-md-table-cell"><span class="ds-badge ds-badge-info ds-badge-pill">[[ z.source_module ]]</span></td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="openEditZone(z)"><img :src="icon('edit')" alt="" width="16" height="16"></button>
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete('zones', z.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="px-3 pb-2">
            <ds-pagination
              :page="$store.state.zonesPage"
              :per-page="$store.state.zonesPerPage"
              :total="$store.state.zonesTotal"
              @page-change="onZonesPageChange"
              @per-page-change="onZonesPerPageChange"
            ></ds-pagination>
          </div>
        </div>

        <!-- R\xC8GLES -->
        <div v-else-if="$store.state.activeTab === 'rules'" class="ds-card p-0 overflow-hidden">
          <div class="table-responsive">
            <table class="ds-table w-100 mb-0">
              <thead>
                <tr>
                  <th>[[ labels.colName ]]</th>
                  <th>[[ labels.colTax ]]</th>
                  <th>[[ labels.colZone ]]</th>
                  <th class="d-none d-md-table-cell">[[ labels.colSource ]]</th>
                  <th class="text-end">[[ labels.colActions ]]</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in $store.state.rules" :key="r.id">
                  <td class="fw-semibold">[[ r.name ]]</td>
                  <td>[[ r.tax_name || r.tax_code ]]</td>
                  <td>[[ r.tax_zone_name || '\u2014' ]]</td>
                  <td class="d-none d-md-table-cell"><span class="ds-badge ds-badge-info ds-badge-pill">[[ r.source_module ]]</span></td>
                  <td class="text-end text-nowrap">
                    <button type="button" class="ds-btn ds-btn-ghost ds-btn-sm" @click="onDelete('rules', r.id)"><img :src="icon('delete', '#dc2626')" alt="" width="16" height="16"></button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="px-3 pb-2">
            <ds-pagination
              :page="$store.state.rulesPage"
              :per-page="$store.state.rulesPerPage"
              :total="$store.state.rulesTotal"
              @page-change="onRulesPageChange"
              @per-page-change="onRulesPerPageChange"
            ></ds-pagination>
          </div>
        </div>

        <!-- SIMULATEUR -->
        <div v-else class="ds-card p-3 p-md-4">
          <form @submit.prevent="onSimulate" class="row g-3 align-items-end">
            <div class="col-12 col-md-4">
              <label class="ds-label mb-1">[[ labels.simAmount ]]</label>
              <input type="number" step="any" class="ds-input w-100" v-model="simForm.amount" required />
            </div>
            <div class="col-12 col-md-5">
              <label class="ds-label mb-1">[[ labels.simTax ]]</label>
              <select class="ds-input w-100" v-model="simForm.tax_id" required>
                <option value="">--</option>
                <option v-for="t in $store.state.taxes" :key="t.id" :value="t.id">[[ t.name ]] ([[ t.rate ]][[ t.tax_type === 'percentage' ? '%' : '' ]])</option>
              </select>
            </div>
            <div class="col-12 col-md-3">
              <button type="submit" class="ds-btn ds-btn-primary w-100">[[ labels.simCalculate ]]</button>
            </div>
            <div class="col-12">
              <label class="d-flex align-items-center gap-2 small mb-0">
                <input type="checkbox" v-model="simForm.price_includes_tax" /> [[ labels.simInclusive ]]
              </label>
            </div>
          </form>

          <div v-if="$store.state.simResult" class="tax-sim-box mt-4 row g-3">
            <div class="col-4">
              <div class="small text-muted">[[ labels.simHt ]]</div>
              <div class="h5 fw-bold mb-0">[[ $store.state.simResult.subtotal_ht ]]</div>
            </div>
            <div class="col-4">
              <div class="small text-muted">[[ labels.simTaxTotal ]]</div>
              <div class="h5 fw-bold mb-0">[[ $store.state.simResult.total_tax ]]</div>
            </div>
            <div class="col-4">
              <div class="small text-muted">[[ labels.simTtc ]]</div>
              <div class="h5 fw-bold mb-0">[[ $store.state.simResult.total_ttc ]]</div>
            </div>
          </div>
        </div>

        <!-- MODALE -->
        <div v-if="modalType" class="tax-modal-backdrop" @click.self="modalType = null">
          <div class="tax-modal-dialog">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="h5 fw-bold mb-0">[[ editingId ? labels.edit : newBtnLabel ]]</h2>
              <button type="button" class="ds-close-btn" @click="modalType = null">\u2715</button>
            </div>

            <form v-if="modalType === 'taxes'" @submit.prevent="submitTax" class="row g-3">
              <div class="col-12 col-sm-5">
                <label class="ds-label mb-1">[[ labels.fieldCode ]] *</label>
                <input type="text" class="ds-input w-100" v-model="taxForm.code" required />
              </div>
              <div class="col-12 col-sm-7">
                <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="taxForm.name" required />
              </div>
              <div class="col-6 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldRate ]] *</label>
                <input type="number" step="any" min="0" class="ds-input w-100" v-model="taxForm.rate" required />
              </div>
              <div class="col-6 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldType ]]</label>
                <select class="ds-input w-100" v-model="taxForm.tax_type">
                  <option value="percentage">[[ labels.typePercentage ]]</option>
                  <option value="fixed">[[ labels.typeFixed ]]</option>
                </select>
              </div>
              <div class="col-12 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldScope ]]</label>
                <select class="ds-input w-100" v-model="taxForm.scope">
                  <option value="both">[[ labels.scopeBoth ]]</option>
                  <option value="sales">[[ labels.scopeSales ]]</option>
                  <option value="purchases">[[ labels.scopePurchases ]]</option>
                </select>
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldCountry ]]</label>
                <input type="text" maxlength="3" class="ds-input w-100" v-model="taxForm.country_code" placeholder="CMR" />
              </div>
              <div class="col-12 d-flex flex-wrap gap-3">
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="taxForm.is_default" /> [[ labels.fieldDefault ]]</label>
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="taxForm.is_active" /> [[ labels.fieldActive ]]</label>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>

            <form v-else-if="modalType === 'zones'" @submit.prevent="submitZone" class="row g-3">
              <div class="col-12 col-sm-4">
                <label class="ds-label mb-1">[[ labels.fieldCode ]] *</label>
                <input type="text" class="ds-input w-100" v-model="zoneForm.code" required />
              </div>
              <div class="col-12 col-sm-8">
                <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="zoneForm.name" required />
              </div>
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldCountries ]]</label>
                <input type="text" class="ds-input w-100" v-model="zoneForm.country_codes_text" placeholder="CMR, GAB, COG" />
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>

            <form v-else @submit.prevent="submitRule" class="row g-3">
              <div class="col-12">
                <label class="ds-label mb-1">[[ labels.fieldName ]] *</label>
                <input type="text" class="ds-input w-100" v-model="ruleForm.name" required />
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldTax ]] *</label>
                <select class="ds-input w-100" v-model="ruleForm.tax_id" required>
                  <option value="">--</option>
                  <option v-for="t in $store.state.taxes" :key="t.id" :value="t.id">[[ t.name ]]</option>
                </select>
              </div>
              <div class="col-12 col-sm-6">
                <label class="ds-label mb-1">[[ labels.fieldZone ]]</label>
                <select class="ds-input w-100" v-model="ruleForm.tax_zone_id">
                  <option value="">--</option>
                  <option v-for="z in $store.state.zones" :key="z.id" :value="z.id">[[ z.name ]]</option>
                </select>
              </div>
              <div class="col-12 d-flex flex-wrap gap-3">
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="ruleForm.is_exempt" /> [[ labels.fieldExempt ]]</label>
                <label class="d-flex align-items-center gap-2 small mb-0"><input type="checkbox" v-model="ruleForm.is_active" /> [[ labels.fieldActive ]]</label>
              </div>
              <div class="col-12 d-flex flex-column-reverse flex-sm-row justify-content-end gap-2 mt-3">
                <button type="button" class="ds-btn ds-btn-secondary" @click="modalType = null">[[ labels.cancel ]]</button>
                <button type="submit" class="ds-btn ds-btn-primary" :disabled="$store.state.saving">[[ labels.save ]]</button>
              </div>
            </form>
          </div>
        </div>
      </div>
    `,methods:{icon(e,i){return b(e,i)},setTab(e){this.$store.commit("SET_TAB",e),this.$router.push("/"+e)},onSearch(e){this.$store.commit("SET_SEARCH",e),a&&clearTimeout(a),a=setTimeout(()=>this.$store.dispatch("fetchAll"),250)},onTaxesPageChange(e){this.$store.commit("SET_TAXES_PAGE",Number(e?.detail?.page)||1),this.$store.dispatch("fetchAll")},onTaxesPerPageChange(e){this.$store.commit("SET_TAXES_PER_PAGE",Number(e?.detail?.perPage)||20),this.$store.dispatch("fetchAll")},onZonesPageChange(e){this.$store.commit("SET_ZONES_PAGE",Number(e?.detail?.page)||1),this.$store.dispatch("fetchAll")},onZonesPerPageChange(e){this.$store.commit("SET_ZONES_PER_PAGE",Number(e?.detail?.perPage)||20),this.$store.dispatch("fetchAll")},onRulesPageChange(e){this.$store.commit("SET_RULES_PAGE",Number(e?.detail?.page)||1),this.$store.dispatch("fetchAll")},onRulesPerPageChange(e){this.$store.commit("SET_RULES_PER_PAGE",Number(e?.detail?.perPage)||20),this.$store.dispatch("fetchAll")},openNewModal(){this.editingId=null;const e=this.$store.state.activeTab;e==="zones"?(this.zoneForm={code:"",name:"",description:"",country_codes_text:"",is_active:!0},this.modalType="zones"):e==="rules"?(this.ruleForm={name:"",tax_id:"",tax_zone_id:"",scope:"both",product_category:"",override_rate:"",priority:10,is_exempt:!1,is_active:!0},this.modalType="rules"):(this.taxForm={code:"",name:"",description:"",rate:"19.25",tax_type:"percentage",scope:"both",country_code:"",is_default:!1,is_active:!0},this.modalType="taxes")},openEditTax(e){this.editingId=e.id,this.taxForm={code:e.code,name:e.name,description:e.description||"",rate:String(e.rate),tax_type:e.tax_type||"percentage",scope:e.scope||"both",country_code:e.country_code||"",is_default:!!e.is_default,is_active:e.is_active!==!1},this.modalType="taxes"},openEditZone(e){this.editingId=e.id,this.zoneForm={code:e.code,name:e.name,description:e.description||"",country_codes_text:(e.country_codes||[]).join(", "),is_active:e.is_active!==!1},this.modalType="zones"},async submitTax(){await this.$store.dispatch("saveEntity",{type:"taxes",id:this.editingId,payload:this.taxForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async submitZone(){await this.$store.dispatch("saveEntity",{type:"zones",id:this.editingId,payload:{code:this.zoneForm.code,name:this.zoneForm.name,description:this.zoneForm.description,country_codes:this.zoneForm.country_codes_text,is_active:this.zoneForm.is_active},successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async submitRule(){await this.$store.dispatch("saveEntity",{type:"rules",id:this.editingId,payload:this.ruleForm,successMessage:this.labels.savedSuccess})&&(this.modalType=null)},async onDelete(e,i){window.confirm(this.labels.deleteConfirm||"Confirmer ?")&&await this.$store.dispatch("deleteEntity",{type:e,id:i,successMessage:this.labels.deletedSuccess})},async onSimulate(){this.simForm.tax_id&&await this.$store.dispatch("calculate",{amount:this.simForm.amount,tax_ids:[Number(this.simForm.tax_id)],price_includes_tax:this.simForm.price_includes_tax})},async onSeed(){window.confirm(this.labels.seedConfirm||"Initialiser ?")&&await this.$store.dispatch("seedDefaults",this.labels.seedSuccess)}},mounted(){const e=(window.location.hash||"").replace(/^#\/?/,"").split("?")[0];["taxes","zones","rules","simulator"].includes(e)&&this.$store.commit("SET_TAB",e),this.$store.dispatch("fetchAll")}});l.use(o),l.use(d),l.mount("#melodi-taxation-app")}document.readyState==="loading"?document.addEventListener("DOMContentLoaded",n):n();
//# sourceMappingURL=app.js.map
