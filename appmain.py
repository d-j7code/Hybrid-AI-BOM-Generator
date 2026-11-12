import os, hashlib
import numpy as np, pandas as pd, streamlit as st
from bom_engine import BOMModel, load_data, load_catalog, find_violations

st.set_page_config(page_title="Hybrid AI BOM Generator", page_icon="🚗", layout="wide")
if not (os.path.exists('indian_vehicle_dataset2.csv') and os.path.exists('parts_catalog.csv')):
    st.error("Run `python generate_dataset.py` first."); st.stop()

# ----------------------------------------------------------------------------- sidebar / model
st.sidebar.header("Engine settings")
lam = st.sidebar.slider("Constraint penalty λ (0 = ML only)", 0.0, 20.0, 4.0, 0.5)
min_conf = st.sidebar.slider("Rule-mining min confidence", 0.90, 1.00, 0.97, 0.01)
use_attr = st.sidebar.toggle("Attribute head (propose catalog parts for low-confidence slots)", True)
tau = st.sidebar.slider("Attribute-head trigger: RF confidence below", 0.0, 1.0, 0.6, 0.05)
review_thr = st.sidebar.slider("Flag for engineer review below confidence", 0.0, 1.0, 0.6, 0.05)


@st.cache_resource(show_spinner="Training model and mining rules from historical BOMs…")
def get_model(min_conf):
    df, feats, tg = load_data(); cat = load_catalog()
    m = BOMModel(n_estimators=100, min_conf=min_conf).fit(df, cat, feature_rules=True)
    return m, df


model, hist = get_model(min_conf)
model.lam, model.attr_tau = lam, tau
FEATS, TG = model.feats, model.tg
CAT = load_catalog()
ORDER = ['Vehicle_Segment', 'Body_Type', 'Powertrain_Architecture', 'Performance_Class', 'Tech_Tier', 'ADAS_Level',
         'Market_Region', 'Model_Year']
STATIONS = [("Station 10 · Powertrain & energy", ['Part_DriveUnit', 'Part_Transmission', 'Part_BatteryPack', 'Part_CoolingModule', 'Part_Aftertreatment']),
            ("Station 20 · Body, ADAS & safety", ['Part_ADAS_Computer', 'Part_SensorSuite', 'Part_CameraArray', 'Part_AirbagKit', 'Part_Headlamp']),
            ("Station 30 · Cockpit", ['Part_CockpitSoC', 'Part_MemoryStorage', 'Part_DisplayPanel', 'Part_AudioAmplifier', 'Part_HVAC']),
            ("Station 40 · Chassis & wheels", ['Part_WheelAssembly', 'Part_TyreSet', 'Part_SteeringAssembly', 'Part_SuspensionModule'])]
PACKAGES = {
    "Dark / Night Edition": dict(config={'ADAS_Level': 'ADAS_L2'}, fixed={'Part_WheelAssembly': 'WHL-18INCH-ALLOY', 'Part_Headlamp': 'HL-LED-MATRIX'}),
    "Track / Performance Pack": dict(config={'Performance_Class': 'PERF_HIGH'}, fixed={'Part_SuspensionModule': 'SUSP-MACPHERSON-MULTI-LINK', 'Part_WheelAssembly': 'WHL-17INCH-ALLOY'}),
    "Autonomous Executive Pack": dict(config={'ADAS_Level': 'ADAS_L2', 'Tech_Tier': 'TIER_LUXURY'}, fixed={}),
    "Big-wheel concept (part not in any historical BOM)": dict(config={}, fixed={'Part_WheelAssembly': 'WHL-20INCH-ALLOY'}),
}


def cascade(key):
    """Data-driven cascading selectors: options come from historical configs, not hand-written tables."""
    novel = st.checkbox("Allow novel combinations never built before", key=f"{key}_novel")
    sub, cfg, cols = hist, {}, st.columns(4)
    for i, col in enumerate(ORDER):
        opts = sorted(hist[col].unique()) if novel else sorted(sub[col].unique())
        cfg[col] = cols[i % 4].selectbox(col, opts, key=f"{key}_{col}")
        sub = sub[sub[col] == cfg[col]]
    return cfg


def run(cfg, fixed=None):
    return model.predict_unique(pd.DataFrame([cfg]), fixed=fixed or None, use_rules=lam > 0, use_attr=use_attr)[0]


def support_info(cfg):
    sup = int((hist[FEATS] == pd.Series(cfg)[FEATS]).all(axis=1).sum())
    uc = hist[FEATS].drop_duplicates(); d = (uc.to_numpy(dtype=object) != np.array([cfg[f] for f in FEATS], dtype=object)).sum(1)
    return sup, uc.assign(Hamming_distance=d).nsmallest(3, 'Hamming_distance')


def show_result(res, cfg):
    t = res['table'].copy(); t['Review'] = np.where(t.Confidence < review_thr, '⚠ review', '')
    sup, near = support_info(cfg)
    c = st.columns(5)
    c[0].metric("Historical builds of this config", sup, "novel variant" if sup == 0 else None, delta_color="off")
    c[1].metric("Rule violations remaining", len(res['violations']))
    c[2].metric("Slots repaired by constraints", int((t.Source == 'Constraint repair').sum()))
    c[3].metric("Slots needing review", int((t.Confidence < review_thr).sum()))
    c[4].metric("Mean slot confidence", f"{t.Confidence.mean():.0%}")
    st.dataframe(t, hide_index=True, use_container_width=True,
                 column_config={'Confidence': st.column_config.ProgressColumn('Confidence', min_value=0, max_value=1, format='%.2f')})
    if res['violations']:
        st.warning("Remaining violations of mined rules"); st.dataframe(pd.DataFrame(res['violations']), hide_index=True)
    with st.expander("Closest historical variants (what an engineer would copy manually)"): st.dataframe(near, hide_index=True)
    with st.expander("Manufacturing routing (mBOM view)"):
        for name, slots in STATIONS:
            st.markdown(f"**{name}**"); st.write(", ".join(f"`{res['bom'][s]}`" for s in slots if s in res['bom']))
    return t


# ----------------------------------------------------------------------------- tabs
st.title("Hybrid AI Vehicle BOM Generator")
st.caption("Rules are mined from historical BOMs; the ML model supplies probabilities; a constraint-aware decoder assembles the BOM.")
tab1, tab2, tab3, tab4 = st.tabs(["New variant", "Special edition", "Mined rules", "Evaluation"])

with tab1:
    cfg = cascade("v"); code = "IN" + hashlib.md5("|".join(cfg.values()).encode()).hexdigest().upper()[:10]
    st.info(f"Build code: `{code}`")
    if st.button("Generate BOM", type="primary"):
        t = show_result(run(cfg), cfg)
        st.download_button("📥 Export eBOM (CSV)", t.to_csv(index=False), f"eBOM_{code}.csv", "text/csv")

with tab2:
    st.markdown("Pick a base variant and a package. Package *config changes* feed the model; *forced parts* are hard overrides, "
                "and the constraint decoder propagates **knock-on changes** (e.g. wheel → tyre).")
    base = cascade("se"); pkg_name = st.selectbox("Package", list(PACKAGES)); pkg = PACKAGES[pkg_name]
    extra = st.multiselect("Additional forced parts (slots)", TG)
    forced = dict(pkg['fixed'])
    for s in extra: forced[s] = st.selectbox(s, CAT[CAT.Slot == s].Part.tolist(), key=f"force_{s}")
    if st.button("Build special edition", type="primary"):
        scfg = {**base, **pkg['config']}; b, s_ = run(base), run(scfg, forced)
        if support_info(scfg)[0] == 0: st.warning("This edition's configuration has never been built — extrapolating.")
        rows = []
        for slot in TG:
            kind = ('Forced by package' if slot in forced else 'Knock-on change') if b['bom'][slot] != s_['bom'][slot] else 'Unchanged'
            rows.append(dict(Slot=slot, Baseline=b['bom'][slot], SpecialEdition=s_['bom'][slot], Change=kind,
                             Confidence=s_['table'].set_index('Slot').Confidence[slot]))
        d = pd.DataFrame(rows); st.dataframe(d.sort_values('Change'), hide_index=True, use_container_width=True)
        st.caption(f"{(d.Change == 'Forced by package').sum()} forced · {(d.Change == 'Knock-on change').sum()} knock-on · "
                   f"{len(s_['violations'])} rule violations remaining")
        if s_['violations']: st.dataframe(pd.DataFrame(s_['violations']), hide_index=True)

with tab3:
    st.markdown(f"**{len(model.rules)}** cross-slot rules and **{len(model.feature_rules)}** config→slot rules mined from "
                f"{len(hist):,} historical BOMs (min support 40, min confidence {min_conf:.0%}). Edit nothing by hand.")
    kind = st.radio("Rule type", ["Slot → Slot (used in decoding)", "Config → Slot"], horizontal=True)
    R = model.rules if kind.startswith("Slot") else model.feature_rules
    rd = pd.DataFrame([dict(If_slot=a, Equals=va, Then_slot=b, Must_be_one_of=', '.join(sorted(S)), Support=sup, Confidence=round(cf, 3))
                       for (a, va, b), (S, sup, cf) in R.items()])
    pick = st.selectbox("Filter by consequent slot", ['(all)'] + TG)
    if pick != '(all)': rd = rd[rd.Then_slot == pick]
    st.dataframe(rd.sort_values('Support', ascending=False), hide_index=True, use_container_width=True)
    if os.path.exists('results/rule_recovery.csv'):
        st.markdown("##### Rule recovery vs. noise-free population (precision / recall by training-set size)")
        rr = pd.read_csv('results/rule_recovery.csv').set_index('n_rows'); st.line_chart(rr[['precision', 'recall']])

with tab4:
    if not os.path.exists('results/summary.csv'):
        st.info("Run `python evaluate.py` to produce results (computed, never hard-coded).")
    else:
        S = pd.read_csv('results/summary.csv')
        st.markdown("All numbers are produced by `evaluate.py` (mean over folds/seeds). **Note:** the generator is stochastic, so even the "
                    "ground truth cannot be predicted exactly — slot accuracy and exact-BOM match have a ceiling below 100%. "
                    "`violations` = average ground-truth cross-slot compatibility errors per BOM (the noisy ground truth itself scores ≈0.1).")
        split = st.selectbox("Split", S.split.unique())
        metric = st.selectbox("Metric", ['slot_acc', 'exact_bom', 'edits', 'violations'])
        v = S[S.split == split].set_index('method')[[f'{metric}_mean', f'{metric}_std']]
        st.bar_chart(v[f'{metric}_mean']); st.dataframe(v.round(4), use_container_width=True)
        with st.expander("Full table"): st.dataframe(S.round(4), hide_index=True)
        st.markdown("**Splits:** *random-row* leaks near-identical variants; *unseen-config* holds out whole configurations; "
                    "*leave-segment/powertrain-out* tests true generalisation to unseen platforms.")
