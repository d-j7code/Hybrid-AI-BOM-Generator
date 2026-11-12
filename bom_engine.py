"""Learning engine"""
import numpy as np, pandas as pd
from scipy import sparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import Ridge
from sklearn.preprocessing import OneHotEncoder

ORDINALS = {'Vehicle_Segment': ['A_SEGMENT', 'B_SEGMENT', 'C_SEGMENT', 'D_SEGMENT'],
            'Performance_Class': ['PERF_ECONOMY', 'PERF_STANDARD', 'PERF_HIGH', 'PERF_ULTRA'],
            'ADAS_Level': ['ADAS_L0', 'ADAS_L1', 'ADAS_L2'],
            'Tech_Tier': ['TIER_ECONOMY', 'TIER_STANDARD', 'TIER_PREMIUM', 'TIER_LUXURY']}
FAMILY_OF_PWR = {'ICE': 'ICE', 'PHEV': 'PHEV', 'EV_SINGLE': 'EV', 'EV_DUAL': 'EV'}
ATTR_SLOTS = ['Part_DriveUnit', 'Part_BatteryPack', 'Part_WheelAssembly']


def load_data(path='indian_vehicle_dataset2.csv'):
    df = pd.read_csv(path, dtype=str)
    return df, [c for c in df if not c.startswith('Part_')], [c for c in df if c.startswith('Part_')]


def load_catalog(path='parts_catalog.csv'):
    return pd.read_csv(path)


def mine(df, ante, cons, min_sup=40, min_conf=0.97, max_set=2, max_marg=0.6):
    """Mine rules  (A=a) => (B in S).  S = smallest value set covering >=min_conf of rows with A=a,
    |S|<=max_set, and S must be informative (cover <=max_marg of all rows). Returns {(A,a,B): (S, support, conf)}."""
    rules = {}
    for a in ante:
        for b in cons:
            if a == b: continue
            ct = pd.crosstab(df[a], df[b]); C = ct.values; sup = C.sum(1); marg = C.sum(0) / C.sum()
            order = np.argsort(-C, axis=1); cum = np.take_along_axis(C, order, 1).cumsum(1) / sup[:, None]
            k = (cum < min_conf).sum(1) + 1 ##how many cols/most common parts do i need to include before I cover 97% of the cases, added across the rows 
            for i in np.where((sup >= min_sup) & (k <= max_set))[0]:
                idx = order[i, :k[i]]
                if marg[idx].sum() <= max_marg:
                    rules[(a, ct.index[i], b)] = (frozenset(ct.columns[idx]), int(sup[i]), float(cum[i, k[i] - 1]))
    return rules


def find_violations(bom, rules):
    """Unordered-pair violations of mined rules in a BOM dict."""
    out, seen = [], set()
    for a, va in bom.items():
        for b, vb in bom.items():
            if a == b or frozenset((a, b)) in seen: continue
            r = rules.get((a, va, b))
            if r and vb not in r[0]:
                seen.add(frozenset((a, b))); out.append(dict(Slot_A=a, Part_A=va, Slot_B=b, Part_B=vb, Expected_B=sorted(r[0]), Support=r[1], Confidence=round(r[2], 3)))
    return out


class BOMModel:
    def __init__(self, n_estimators=100, seed=0, lam=4.0, beam=32, min_conf=0.97, attr_tau=0.6, min_p=0.02):
        self.n_estimators, self.seed, self.lam, self.beam = n_estimators, seed, lam, beam
        self.min_conf, self.attr_tau, self.min_p = min_conf, attr_tau, min_p

    
    def fit(self, df, catalog=None, rules=None, feature_rules=False):
        self.feats = [c for c in df if not c.startswith('Part_')]; self.tg = [c for c in df if c.startswith('Part_')]
        self.pre = OneHotEncoder(handle_unknown='ignore'); X = self.pre.fit_transform(df[self.feats])
        self.rf = RandomForestClassifier(n_estimators=self.n_estimators, min_samples_leaf=2, random_state=self.seed,
                                         n_jobs=-1).fit(X, df[self.tg])
        self.rules = rules if rules is not None else mine(df, self.tg, self.tg, min_conf=self.min_conf)
        self.feature_rules = mine(df, self.feats, self.tg, min_conf=self.min_conf) if feature_rules else {}
        self.cat = None
        if catalog is not None:
            self.cat = {s: catalog[catalog.Slot == s].reset_index(drop=True) for s in ATTR_SLOTS}
            Xn = self._xnum(df); self.ridge = {}
            for s in ATTR_SLOTS:
                amap = dict(zip(self.cat[s].Part, self.cat[s].Attribute))
                y = df[s].map(amap).astype(float); ok = y.notna().values
                self.ridge[s] = Ridge(alpha=1.0).fit(Xn[ok], y[ok])
        return self

    def _xnum(self, df):
        ordv = np.column_stack([df[c].map({v: i / (len(vs) - 1) for i, v in enumerate(vs)}).astype(float)
                                for c, vs in ORDINALS.items()])
        return sparse.hstack([self.pre.transform(df[self.feats]), sparse.csr_matrix(ordv)]).tocsr()

    
    def _pen(self, asg, t, v): #catches the violation
        n = 0
        for a, va in asg.items():
            r1, r2 = self.rules.get((a, va, t)), self.rules.get((t, v, a))
            n += bool((r1 and v not in r1[0]) or (r2 and va not in r2[0]))
        return n

    def _beam(self, cand, fixed, lam): #acts as the decoder
        beams = [(0.0, {})]
        for t in sorted(cand, key=lambda t: -cand[t][0][1]):
            opts = [(fixed[t], 1.0)] if t in fixed else cand[t]
            new = [(sc + np.log(p + 1e-9) - lam * self._pen(asg, t, v), {**asg, t: v}) for sc, asg in beams for v, p in opts]
            new.sort(key=lambda x: -x[0]); beams = new[:self.beam]
        return beams[0][1]

    def _nearest(self, slot, hat, fam, probs):
        c = self.cat[slot]
        if c.Family.notna().any() and (c.Family == fam).any(): c = c[c.Family == fam]
        c = c.assign(d=(c.Attribute - hat).abs(), p=c.Part.map(lambda x: probs.get(x, 0.0)))
        return c.sort_values(['d', 'p'], ascending=[True, False]).iloc[0].Part

    def predict_unique(self, cfg, fixed=None, use_rules=True, use_attr=False, lam=None):  #runs the entire pipeline
        lam = self.lam if lam is None else lam
        cfg = cfg.reset_index(drop=True); P = self.rf.predict_proba(self.pre.transform(cfg[self.feats])); cls = self.rf.classes_
        attr = use_attr and self.cat is not None
        if attr: Xn = self._xnum(cfg); A = {s: self.ridge[s].predict(Xn) for s in ATTR_SLOTS}
        out = []
        for i in range(len(cfg)):
            probs = {t: {c: float(P[k][i][j]) for j, c in enumerate(cls[k])} for k, t in enumerate(self.tg)}
            argmax = {t: max(pr, key=pr.get) for t, pr in probs.items()} #The highest probability answer is selected as the raw prediction
            fx, src = {}, {}
            if attr:
                fam = FAMILY_OF_PWR[cfg.at[i, 'Powertrain_Architecture']]
                for s in ATTR_SLOTS:
                    if max(probs[s].values()) < self.attr_tau:
                        fx[s] = self._nearest(s, A[s][i], fam, probs[s]); src[s] = 'Attribute head'
            for s, v in (fixed or {}).items(): fx[s] = v; src[s] = 'User override'
            cand = {}
            for t, pr in probs.items():
                top = sorted(pr.items(), key=lambda x: -x[1])[:5]
                cand[t] = [x for x in top if x[1] >= self.min_p] or top[:1]
            bom = self._beam(cand, fx, lam) if use_rules else {**argmax, **fx}
            rows = []
            for t in self.tg:
                v = bom[t]; alts = sorted(probs[t].items(), key=lambda x: -x[1])[:3]
                source = src.get(t) or ('Model' if v == argmax[t] else 'Constraint repair')
                rows.append(dict(Slot=t, Part=v, Confidence=probs[t].get(v, 0.0), Source=source,
                                 Alternatives=', '.join(f'{c} ({p:.0%})' for c, p in alts if c != v)))
            out.append(dict(bom=bom, table=pd.DataFrame(rows), argmax=argmax, violations=find_violations(bom, self.rules)))
        return out

    def predict_df(self, test, **kw):
        cfg = test[self.feats].drop_duplicates().reset_index(drop=True)
        tab = pd.concat([cfg, pd.DataFrame([r['bom'] for r in self.predict_unique(cfg, **kw)])], axis=1)
        out = test[self.feats].merge(tab, on=self.feats, how='left'); out.index = test.index
        return out[self.tg]
