"""Quick tests."""
import pandas as pd
from bom_engine import BOMModel, load_data, load_catalog, find_violations
from generate_dataset import generate, oracle_violations

df, FEATS, TG = load_data(); cat = load_catalog()
model = BOMModel(n_estimators=60).fit(df, cat)
rows = []


def record(tid, feature, inp, expected, actual, ok):
    rows.append(dict(ID=tid, Feature=feature, Input=inp, Expected=expected, Actual=actual, Result='PASS' if ok else 'FAIL'))


def cfg(seg, body, pwr, perf, tech, adas, reg='IN_METRO', yr='2024'):
    return dict(Vehicle_Segment=seg, Body_Type=body, Powertrain_Architecture=pwr, Performance_Class=perf,
                ADAS_Level=adas, Tech_Tier=tech, Market_Region=reg, Model_Year=yr)


def predict(c, fixed=None, **kw):
    return model.predict_unique(pd.DataFrame([c]), fixed=fixed, **kw)[0]


def history_count(c):
    return int((df[FEATS] == pd.Series(c)[FEATS]).all(axis=1).sum())


# T1 normal case
c = cfg('C_SEGMENT', 'MID_SUV', 'ICE', 'PERF_STANDARD', 'TIER_PREMIUM', 'ADAS_L1')
r = predict(c); v = oracle_violations(r['bom'])
record('T1', 'R1,R3,R5 normal BOM', 'C-segment ICE, premium tech, ADAS L1', '19 slots filled, 0 compatibility violations',
       f"{len(r['bom'])} slots, {v} violations", len(r['bom']) == 19 and v == 0)

# T2 boundary: smallest and largest configuration
lo = predict(cfg('A_SEGMENT', 'HATCHBACK', 'ICE', 'PERF_ECONOMY', 'TIER_ECONOMY', 'ADAS_L0'))
hi = predict(cfg('D_SEGMENT', 'LARGE_SUV', 'EV_DUAL', 'PERF_ULTRA', 'TIER_LUXURY', 'ADAS_L2'))
record('T2', 'R1,R5 boundary', 'Smallest (A/economy/L0) and largest (D/EV dual/luxury/L2) config',
       'Both give 19 slots and 0 violations',
       f"{len(lo['bom'])}/{len(hi['bom'])} slots, {oracle_violations(lo['bom'])}/{oracle_violations(hi['bom'])} violations",
       len(lo['bom']) == len(hi['bom']) == 19 and oracle_violations(lo['bom']) + oracle_violations(hi['bom']) == 0)

# T3 negative: configuration never built (small A-segment with luxury tech and dual-motor EV)
c = cfg('A_SEGMENT', 'HATCHBACK', 'EV_DUAL', 'PERF_ECONOMY', 'TIER_LUXURY', 'ADAS_L2')
n = history_count(c)
try:
    r = predict(c); ok = n == 0 and len(r['bom']) == 19; actual = f"history count {n}, BOM returned with {len(r['bom'])} slots, no crash"
except Exception as e:
    ok, actual = False, f'crashed: {e}'
record('T3', 'R9 negative (novel variant)', 'A-segment + dual-motor EV + luxury + ADAS L2 (never built)',
       'No crash; flagged as novel (0 historical builds); BOM still returned', actual, ok)

# T4 rule mining 
rule = model.rules.get(('Part_WheelAssembly', 'WHL-15INCH-ALLOY', 'Part_TyreSet'))
record('T4', 'R4 rule mining', 'Mined rules from 8,000 noisy records', 'Rule: 15-inch alloy wheel => tyre TYR-185-65R15',
       f"{sorted(rule[0])}, support {rule[1]}, confidence {rule[2]:.3f}" if rule else 'rule not found',
       bool(rule) and rule[0] == frozenset({'TYR-185-65R15'}))

# T5 special edition: forced wheel causes knock-on tyre change
c = cfg('C_SEGMENT', 'MID_SUV', 'ICE', 'PERF_STANDARD', 'TIER_PREMIUM', 'ADAS_L1')
base = predict(c)['bom']; ed = predict(c, fixed={'Part_WheelAssembly': 'WHL-16INCH-ALLOY'})['bom']
record('T5', 'R8 special edition', 'Force 16-inch alloy wheel on a C-segment base (base wheel differs)',
       'Wheel = 16-inch (forced) and tyre changes to TYR-205-55R16 (knock-on)',
       f"wheel {base['Part_WheelAssembly']} -> {ed['Part_WheelAssembly']}, tyre {base['Part_TyreSet']} -> {ed['Part_TyreSet']}",
       ed['Part_WheelAssembly'] == 'WHL-16INCH-ALLOY' and ed['Part_TyreSet'] == 'TYR-205-55R16' and base['Part_TyreSet'] != ed['Part_TyreSet'])

# T6 negative: validator catches a deliberately wrong BOM
bad = dict(predict(cfg('C_SEGMENT', 'MID_SUV', 'ICE', 'PERF_STANDARD', 'TIER_PREMIUM', 'ADAS_L1'))['bom'])
bad['Part_WheelAssembly'], bad['Part_TyreSet'] = 'WHL-15INCH-ALLOY', 'TYR-255-50R19'
found = find_violations(bad, model.rules)
record('T6', 'R6 validation (negative)', '15-inch wheel deliberately paired with 19-inch tyre', 'At least 1 violation reported',
       f'{len(found)} violation(s) found', len(found) >= 1)

# T7 constraints help on an unseen segment (train without D-segment, test on D-segment)
train, test = df[df.Vehicle_Segment != 'D_SEGMENT'], df[df.Vehicle_Segment == 'D_SEGMENT']
m2 = BOMModel(n_estimators=60).fit(train, cat)
cf = test[FEATS].drop_duplicates().sample(150, random_state=0)
avg = lambda use: sum(oracle_violations(x['bom']) for x in m2.predict_unique(cf, use_rules=use)) / len(cf)
v_off, v_on = avg(False), avg(True)
record('T7', 'R14 constraints reduce violations', '150 unseen D-segment configs, model trained without D',
       'Violations per BOM with rules < without rules', f'{v_off:.3f} without rules vs {v_on:.3f} with rules', v_on < v_off)

# T8 reproducibility
a, b = generate(500, seed=1), generate(500, seed=1)
record('T8', 'R18 reproducibility', 'Generate 500 rows twice with the same seed', 'Identical datasets',
       'identical' if a.equals(b) else 'different', a.equals(b))

# T9 noise level of generated data
clean, noisy = generate(2000, seed=3, noise=0), generate(2000, seed=3, noise=0.015)
frac = (clean[TG].values != noisy[TG].values).mean()
record('T9', 'R12,R15 noise injection', 'Same seed, noise 0 vs 0.015', 'About 1.5% of cells differ (0.5% to 2.5% allowed)',
       f'{frac:.2%} of cells differ', 0.005 < frac < 0.025)

out = pd.DataFrame(rows)
pd.set_option('display.width', 250, 'display.max_colwidth', 70)
print(out.to_string(index=False))
print(f"\nTotal: {len(out)}   Passed: {(out.Result == 'PASS').sum()}   Failed: {(out.Result == 'FAIL').sum()}")
out.to_csv('results/test_results.csv', index=False)