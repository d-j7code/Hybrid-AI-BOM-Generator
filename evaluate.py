"""Evaluation harness."""
import os, sys, time, numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier
from bom_engine import load_data, load_catalog, mine, BOMModel
from generate_dataset import oracle_violations, generate

METRICS = ['slot_acc', 'exact_bom', 'edits', 'violations', 'unseen_part_acc']


def make_splits(df, feats, fast):
    n = len(df); idx = np.random.RandomState(0).permutation(n); cut = int(.8 * n)
    yield 'random-row (leaky)', '0', idx[:cut], idx[cut:]
    g = df[feats].astype(str).agg('|'.join, axis=1)
    for k, (tr, te) in enumerate(GroupKFold(3 if fast else 5).split(df, groups=g)): yield 'unseen-config', str(k), tr, te
    for col, name in [('Vehicle_Segment', 'leave-segment-out'), ('Powertrain_Architecture', 'leave-powertrain-out')]:
        for v in sorted(df[col].unique()):
            m = (df[col] == v).values; yield name, v, np.where(~m)[0], np.where(m)[0]


def pred_majority(train, test, tg):
    return pd.DataFrame({t: [train[t].mode()[0]] * len(test) for t in tg}, index=test.index)


def pred_nearest(train, test, feats, tg):
    prof = train[feats].drop_duplicates().reset_index(drop=True)
    for t in tg:  # modal part per config, vectorised
        mode = (train.groupby(feats + [t]).size().reset_index(name='n').sort_values('n', ascending=False)
                .drop_duplicates(feats)[feats + [t]])
        prof = prof.merge(mode, on=feats, how='left')
    P = prof[feats].to_numpy(dtype=object)
    cfg = test[feats].drop_duplicates().reset_index(drop=True)
    rows = [prof.iloc[(P != cfg.loc[i, feats].to_numpy(dtype=object)).sum(1).argmin()][tg] for i in range(len(cfg))]
    tab = pd.concat([cfg, pd.DataFrame(rows).reset_index(drop=True)], axis=1)
    out = test[feats].merge(tab, on=feats, how='left'); out.index = test.index; return out[tg]


def pred_tree(train, test, feats, tg, seed):
    enc = OneHotEncoder(handle_unknown='ignore').fit(train[feats])
    m = DecisionTreeClassifier(min_samples_leaf=2, random_state=seed).fit(enc.transform(train[feats]), train[tg])
    return pd.DataFrame(m.predict(enc.transform(test[feats])), columns=tg, index=test.index)


def metrics(P, test, train, tg):
    eq = P[tg].values == test[tg].values; cache, tot = {}, 0
    for row in P[tg].itertuples(index=False, name=None):
        if row not in cache: cache[row] = oracle_violations(dict(zip(tg, row)))
        tot += cache[row]
    unseen = np.stack([~test[t].isin(set(train[t])).values for t in tg], 1)
    return dict(slot_acc=eq.mean(), exact_bom=eq.all(1).mean(), edits=(~eq).sum(1).mean(), violations=tot / len(P),
                unseen_part_acc=eq[unseen].mean() if unseen.any() else np.nan)


def rule_recovery(df, tg):
    pop = mine(generate(40000, seed=123, noise=0), tg, tg)  # noise-free population rules
    rows = []
    for n in [500, 1000, 2000, 4000, len(df)]:
        r = mine(df.sample(n, random_state=0), tg, tg); tp = sum(1 for k, v in r.items() if k in pop and pop[k][0] == v[0])
        rows.append(dict(n_rows=n, mined=len(r), population_rules=len(pop), precision=tp / max(len(r), 1), recall=tp / len(pop)))
    return pd.DataFrame(rows)


def run(fast=False):
    df, feats, tg = load_data(); cat = load_catalog(); seeds = [0] if fast else [0, 1, 2]; n_est = 40 if fast else 100
    rows = []; T0 = time.time()
    for split, fold, tr, te in make_splits(df, feats, fast):
        train, test = df.iloc[tr], df.iloc[te]; rules = mine(train, tg, tg)
        base = {'Majority': pred_majority(train, test, tg), 'NearestVariant': pred_nearest(train, test, feats, tg),
                'GroundTruth (noisy)': test[tg]}
        for seed in seeds:
            m = BOMModel(n_estimators=n_est, seed=seed).fit(train, cat, rules=rules)
            preds = dict(base); preds['DecisionTree'] = pred_tree(train, test, feats, tg, seed)
            preds['RF (unconstrained)'] = m.predict_df(test, use_rules=False)
            for lam in (0.5, 4, 50): preds[f'RF + mined rules (lam={lam})'] = m.predict_df(test, lam=lam)
            preds['RF + rules + attribute head'] = m.predict_df(test, use_attr=True)
            for name, P in preds.items():
                rows.append(dict(split=split, fold=fold, seed=seed, method=name, **metrics(P, test, train, tg)))
        print(f'done {split}/{fold} t={time.time()-T0:.0f}s test_cfgs={test[feats].drop_duplicates().shape[0]}', flush=True)
    raw = pd.DataFrame(rows); os.makedirs('results', exist_ok=True); raw.to_csv('results/raw.csv', index=False)
    summ = raw.groupby(['split', 'method'], sort=False)[METRICS].agg(['mean', 'std'])
    summ.columns = [f'{a}_{b}' for a, b in summ.columns]; summ.reset_index().to_csv('results/summary.csv', index=False)
    rule_recovery(df, tg).to_csv('results/rule_recovery.csv', index=False)
    print(summ[[f'{m}_mean' for m in METRICS]].round(3).to_string())


if __name__ == '__main__':
    run('--fast' in sys.argv)
