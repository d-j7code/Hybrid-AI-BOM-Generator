"""Stochastic synthetic Indian-market BOM generator.
"""
import re, sys
import numpy as np, pandas as pd

SEGMENT_RULES = {
    'A_SEGMENT': dict(body=['HATCHBACK', 'COMPACT_SUV'], pwr=['ICE', 'EV_SINGLE'], perf=['PERF_ECONOMY'],
                      adas=['ADAS_L0', 'ADAS_L1'], tech=['TIER_ECONOMY', 'TIER_STANDARD']),
    'B_SEGMENT': dict(body=['HATCHBACK', 'COMPACT_SUV', 'SEDAN'], pwr=['ICE', 'PHEV', 'EV_SINGLE'],
                      perf=['PERF_ECONOMY', 'PERF_STANDARD', 'PERF_HIGH'], adas=['ADAS_L0', 'ADAS_L1', 'ADAS_L2'],
                      tech=['TIER_ECONOMY', 'TIER_STANDARD', 'TIER_PREMIUM']),
    'C_SEGMENT': dict(body=['MID_SUV', 'SEDAN', 'MPV'], pwr=['ICE', 'PHEV', 'EV_SINGLE', 'EV_DUAL'],
                      perf=['PERF_STANDARD', 'PERF_HIGH'], adas=['ADAS_L0', 'ADAS_L1', 'ADAS_L2'],
                      tech=['TIER_STANDARD', 'TIER_PREMIUM', 'TIER_LUXURY']),
    'D_SEGMENT': dict(body=['LARGE_SUV', 'SEDAN', 'MPV'], pwr=['ICE', 'PHEV', 'EV_SINGLE', 'EV_DUAL'],
                      perf=['PERF_STANDARD', 'PERF_HIGH', 'PERF_ULTRA'], adas=['ADAS_L0', 'ADAS_L1', 'ADAS_L2'],
                      tech=['TIER_STANDARD', 'TIER_PREMIUM', 'TIER_LUXURY']),
}
REGIONS = ['IN_METRO', 'IN_REGIONAL', 'IN_HIGHWAY_TERRAIN']
YEARS = ['2021', '2022', '2023', '2024', '2025']

ICE_DU = {
    ('A_SEGMENT', 'PERF_ECONOMY'): {'DU-ICE-1.0L-NA': .9, 'DU-ICE-1.2L-NA': .1},
    ('B_SEGMENT', 'PERF_ECONOMY'): {'DU-ICE-1.2L-NA': .85, 'DU-ICE-1.0L-NA': .15},
    ('B_SEGMENT', 'PERF_STANDARD'): {'DU-ICE-1.2L-NA': .4, 'DU-ICE-1.2L-TURBO': .6},
    ('B_SEGMENT', 'PERF_HIGH'): {'DU-ICE-1.2L-TURBO': .5, 'DU-ICE-1.5L-TURBO': .5},
    ('C_SEGMENT', 'PERF_STANDARD'): {'DU-ICE-1.5L-TURBO': .65, 'DU-ICE-1.5L-DIESEL': .35},
    ('C_SEGMENT', 'PERF_HIGH'): {'DU-ICE-1.5L-TURBO': .5, 'DU-ICE-2.0L-DIESEL': .3, 'DU-ICE-2.0L-TURBO': .2},
    ('D_SEGMENT', 'PERF_STANDARD'): {'DU-ICE-2.0L-DIESEL': .7, 'DU-ICE-2.0L-TURBO': .3},
    ('D_SEGMENT', 'PERF_HIGH'): {'DU-ICE-2.0L-DIESEL': .55, 'DU-ICE-2.0L-TURBO': .45},
    ('D_SEGMENT', 'PERF_ULTRA'): {'DU-ICE-2.0L-DIESEL': .3, 'DU-ICE-2.0L-TURBO': .7},
}
DU_KW = {'DU-ICE-1.0L-NA': 50, 'DU-ICE-1.2L-NA': 60, 'DU-ICE-1.2L-TURBO': 85, 'DU-ICE-1.5L-TURBO': 118,
         'DU-ICE-1.5L-DIESEL': 80, 'DU-ICE-2.0L-DIESEL': 125, 'DU-ICE-2.0L-TURBO': 150, 'DU-PHEV-1.5L-ATK': 110,
         'DU-EV-SINGLE-70KW': 70, 'DU-EV-SINGLE-110KW': 110, 'DU-EV-DUAL-200KW': 200, 'DU-EV-SINGLE-150KW': 150}
EV_BAT = {'A_SEGMENT': {'BAT-EV-24KWH': .7, 'BAT-EV-40KWH': .3}, 'B_SEGMENT': {'BAT-EV-40KWH': .7, 'BAT-EV-55KWH': .3},
          'C_SEGMENT': {'BAT-EV-55KWH': .65, 'BAT-EV-40KWH': .1, 'BAT-EV-72KWH': .25},
          'D_SEGMENT': {'BAT-EV-72KWH': .9, 'BAT-EV-55KWH': .1}, 'DUAL': {'BAT-EV-72KWH': .7, 'BAT-EV-90KWH': .3}}
WHEELS = {'A_SEGMENT': {(14, 'STEEL'): .8, (14, 'ALLOY'): .2},
          'B_SEGMENT': {(15, 'ALLOY'): .5, (15, 'STEEL'): .2, (16, 'ALLOY'): .3},
          'C_SEGMENT': {(16, 'ALLOY'): .25, (17, 'ALLOY'): .6, (18, 'ALLOY'): .15},
          'D_SEGMENT': {(17, 'ALLOY'): .15, (18, 'ALLOY'): .55, (19, 'ALLOY'): .3}}
TYRE = {14: 'TYR-155-80R14', 15: 'TYR-185-65R15', 16: 'TYR-205-55R16', 17: 'TYR-215-60R17',
        18: 'TYR-235-55R18', 19: 'TYR-255-50R19', 20: 'TYR-255-45R20'}
TARGETS = ['Part_DriveUnit', 'Part_Transmission', 'Part_BatteryPack', 'Part_CockpitSoC', 'Part_MemoryStorage',
           'Part_ADAS_Computer', 'Part_SensorSuite', 'Part_CameraArray', 'Part_DisplayPanel', 'Part_AudioAmplifier',
           'Part_WheelAssembly', 'Part_SteeringAssembly', 'Part_SuspensionModule', 'Part_Aftertreatment',
           'Part_CoolingModule', 'Part_AirbagKit', 'Part_Headlamp', 'Part_HVAC', 'Part_TyreSet']

#a simple dice roller, that returns a simple option
def _pick(rng, d):
    k = list(d); w = np.array([d[x] for x in k], float)
    return k[rng.choice(len(k), p=w / w.sum())]


def kwh(bat):
    m = re.search(r'(\d+)KWH', bat); return float(m.group(1)) if m else 0.06


def ats_for(du):
    if du.startswith('DU-EV'): return 'ATS-NONE'
    if 'DIESEL' in du: return 'ATS-DOC-DPF-SCR'
    return 'ATS-TWC' if du in ('DU-ICE-1.0L-NA', 'DU-ICE-1.2L-NA') else 'ATS-TWC-GPF'

#this function helps make a random car configuration
def sample_config(rng):
    seg = _pick(rng, {'A_SEGMENT': .2, 'B_SEGMENT': .35, 'C_SEGMENT': .3, 'D_SEGMENT': .15})
    r = SEGMENT_RULES[seg]; pw = {'ICE': .6, 'PHEV': .08, 'EV_SINGLE': .22, 'EV_DUAL': .10}
    tech = _pick(rng, {t: 1 for t in r['tech']})
    adas = {a: 1 for a in r['adas'] if not (tech == 'TIER_ECONOMY' and a != 'ADAS_L0')
            and not (tech == 'TIER_STANDARD' and a == 'ADAS_L2')}
    return dict(Vehicle_Segment=seg, Body_Type=_pick(rng, {b: 1 for b in r['body']}),
                Powertrain_Architecture=_pick(rng, {p: pw[p] for p in r['pwr']}),
                Performance_Class=_pick(rng, {x: 1 for x in r['perf']}), ADAS_Level=_pick(rng, adas), Tech_Tier=tech,
                Market_Region=_pick(rng, dict(zip(REGIONS, [.5, .3, .2]))),
                Model_Year=_pick(rng, dict(zip(YEARS, [.1, .15, .2, .3, .25]))))


def build_bom(c, rng):
    s, pw, pf, ad, t, rg = (c[k] for k in ['Vehicle_Segment', 'Powertrain_Architecture', 'Performance_Class',
                                           'ADAS_Level', 'Tech_Tier', 'Market_Region'])
    old = int(c['Model_Year']) <= 2022; lux = t == 'TIER_LUXURY'; b = {}
    if pw == 'ICE':
        d = dict(ICE_DU[(s, pf)])
        if rg == 'IN_HIGHWAY_TERRAIN': d = {k: v * (1.6 if 'DIESEL' in k else 1) for k, v in d.items()}
        b['Part_DriveUnit'] = _pick(rng, d)
        if s == 'A_SEGMENT': td = {'TR-5MT': .6, 'TR-AMT': .4}
        elif s == 'B_SEGMENT':
            td = {'TR-5MT': .35, 'TR-AMT': .35, 'TR-CVT': .3} if pf == 'PERF_ECONOMY' else \
                {'TR-6MT': .2, 'TR-6AT': .35, 'TR-7DCT': .3, 'TR-CVT': .15}
        elif s == 'C_SEGMENT': td = {'TR-6AT': .45, 'TR-7DCT': .35, 'TR-6MT': .2}
        else: td = {'TR-8AT': .7, 'TR-7DCT': .3}
        b['Part_Transmission'] = _pick(rng, td)
        b['Part_BatteryPack'] = _pick(rng, {'BAT-12V-LEAD': .4, 'BAT-12V-AGM': .6} if t in ('TIER_PREMIUM', 'TIER_LUXURY')
                                      else {'BAT-12V-LEAD': .85, 'BAT-12V-AGM': .15})
        b['Part_CoolingModule'] = _pick(rng, {'CLG-RAD-HD': .7, 'CLG-RAD-STD': .3} if rg == 'IN_HIGHWAY_TERRAIN'
                                        else {'CLG-RAD-STD': .9, 'CLG-RAD-HD': .1})
    elif pw == 'PHEV':
        b['Part_DriveUnit'] = 'DU-PHEV-1.5L-ATK'; b['Part_Transmission'] = _pick(rng, {'TR-7DCT': .85, 'TR-6AT': .15})
        b['Part_BatteryPack'] = _pick(rng, {'BAT-PHEV-15KWH': .8, 'BAT-PHEV-18KWH': .2})
        b['Part_CoolingModule'] = 'CLG-DUAL-LOOP'
    else:
        if pw == 'EV_DUAL': b['Part_DriveUnit'] = 'DU-EV-DUAL-200KW'
        elif s in ('A_SEGMENT', 'B_SEGMENT'): b['Part_DriveUnit'] = _pick(rng, {'DU-EV-SINGLE-70KW': .9, 'DU-EV-SINGLE-110KW': .1})
        else: b['Part_DriveUnit'] = _pick(rng, {'DU-EV-SINGLE-110KW': .85, 'DU-EV-SINGLE-70KW': .15})
        b['Part_Transmission'] = 'TR-1SPD-EV'
        b['Part_BatteryPack'] = _pick(rng, EV_BAT['DUAL' if pw == 'EV_DUAL' else s])
        b['Part_CoolingModule'] = 'CLG-BATT-PASSIVE' if kwh(b['Part_BatteryPack']) <= 40 else 'CLG-BATT-LIQUID'
    b['Part_Aftertreatment'] = ats_for(b['Part_DriveUnit'])
    b['Part_CockpitSoC'] = _pick(rng, {'TIER_ECONOMY': {'SOC-BASIC-MCU': 1}, 'TIER_STANDARD': {'SOC-MID-TI': .85, 'SOC-MID-NXP': .15},
                                       'TIER_PREMIUM': {'SOC-QUALCOMM-SA8155P': .8, 'SOC-QUALCOMM-SA8295P': .2},
                                       'TIER_LUXURY': {'SOC-QUALCOMM-SA8295P': 1}}[t])
    b['Part_MemoryStorage'] = _pick(rng, {'TIER_ECONOMY': {'MEM-4GB-32GB-eMMC': 1}, 'TIER_STANDARD': {'MEM-8GB-64GB-eMMC': .85, 'MEM-4GB-32GB-eMMC': .15},
                                          'TIER_PREMIUM': {'MEM-16GB-128GB-UFS': 1}, 'TIER_LUXURY': {'MEM-32GB-256GB-NVME': 1}}[t])
    p_old = .3 if old else .05
    b['Part_DisplayPanel'] = _pick(rng, {'TIER_ECONOMY': {'DSP-7INCH-DIGITAL': 1},
                                         'TIER_STANDARD': {'DSP-10INCH-CONNECTED': 1 - p_old, 'DSP-8INCH-LEGACY': p_old},
                                         'TIER_PREMIUM': {'DSP-DUAL-10INCH-CURVED': 1 - p_old, 'DSP-DUAL-10INCH-FLAT': p_old},
                                         'TIER_LUXURY': {'DSP-DUAL-12INCH-HUD': 1}}[t])
    amp = {'TIER_ECONOMY': 'AMP-STD-4CH-100W', 'TIER_STANDARD': 'AMP-MID-6CH-250W', 'TIER_PREMIUM': 'AMP-HIGH-8CH-400W',
           'TIER_LUXURY': 'AMP-LUX-12CH-800W'}[t]
    b['Part_AudioAmplifier'] = amp + ('-B' if rng.random() < .12 else '')  # supplier alternate
    if ad == 'ADAS_L2':
        b['Part_ADAS_Computer'] = 'ECU-ADAS-L2-DUAL'
        b['Part_SensorSuite'] = 'SENS-TOP-2RAD-360CAM-12US' if lux else 'SENS-ADV-1RAD-360CAM-8US'
        b['Part_CameraArray'] = _pick(rng, {'CAM-ADV-ADAS-STEREO': .7, 'CAM-QUAD-360-HDR': .3} if lux else {'CAM-QUAD-360-HDR': 1})
    elif ad == 'ADAS_L1':
        b['Part_ADAS_Computer'], b['Part_SensorSuite'], b['Part_CameraArray'] = 'ECU-ADAS-L1-SINGLE', 'SENS-MID-1RAD-4US', 'CAM-DUAL-1080P'
    else:
        b['Part_ADAS_Computer'], b['Part_SensorSuite'], b['Part_CameraArray'] = 'ECU-ADAS-NONE', 'SENS-BASIC-4US', 'CAM-REAR-720P'
    size, mat = _pick(rng, WHEELS[s]); b['Part_WheelAssembly'] = f'WHL-{size}INCH-{mat}'; b['Part_TyreSet'] = TYRE[size]
    b['Part_SteeringAssembly'] = _pick(rng, {'STR-EPS-COLUMN': .9, 'STR-EPS-RACK': .1} if s in ('A_SEGMENT', 'B_SEGMENT')
                                       else {'STR-EPS-RACK': .95, 'STR-EPS-COLUMN': .05})
    b['Part_SuspensionModule'] = _pick(rng, {'A_SEGMENT': {'SUSP-MACPHERSON-TORSION': 1},
        'B_SEGMENT': {'SUSP-MACPHERSON-TORSION': .5, 'SUSP-MACPHERSON-MULTI-LINK': .5} if pf == 'PERF_HIGH' else {'SUSP-MACPHERSON-TORSION': 1},
        'C_SEGMENT': {'SUSP-MACPHERSON-MULTI-LINK': .8, 'SUSP-MACPHERSON-TORSION': .2},
        'D_SEGMENT': {'SUSP-ADAPTIVE-AIR': .6, 'SUSP-MACPHERSON-MULTI-LINK': .4} if lux
        else {'SUSP-MACPHERSON-MULTI-LINK': .9, 'SUSP-ADAPTIVE-AIR': .1}}[s])
    if ad == 'ADAS_L2': ab = {'AIRBAG-6': 1}
    elif ad == 'ADAS_L1': ab = {'AIRBAG-4': .5, 'AIRBAG-6': .5}
    else: ab = {'A_SEGMENT': {'AIRBAG-2': .8, 'AIRBAG-4': .2}, 'B_SEGMENT': {'AIRBAG-2': .3, 'AIRBAG-4': .7},
                'C_SEGMENT': {'AIRBAG-4': .5, 'AIRBAG-6': .5}, 'D_SEGMENT': {'AIRBAG-6': .8, 'AIRBAG-4': .2}}[s]
    b['Part_AirbagKit'] = _pick(rng, ab)
    b['Part_Headlamp'] = _pick(rng, {'TIER_ECONOMY': {'HL-HALOGEN': 1}, 'TIER_STANDARD': {'HL-LED-PROJ': .7, 'HL-HALOGEN': .3},
                                     'TIER_PREMIUM': {'HL-LED-MATRIX': .3, 'HL-LED-PROJ': .7}, 'TIER_LUXURY': {'HL-LED-MATRIX': .9, 'HL-LED-PROJ': .1}}[t])
    b['Part_HVAC'] = _pick(rng, {'TIER_ECONOMY': {'HVAC-MANUAL': 1}, 'TIER_STANDARD': {'HVAC-AUTO-SINGLE': .8, 'HVAC-MANUAL': .2},
                                 'TIER_PREMIUM': {'HVAC-AUTO-DUAL': 1}, 'TIER_LUXURY': {'HVAC-AUTO-TRI': 1}}[t])
    return b


def generate(n=8000, seed=7, noise=0.015):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        c = sample_config(rng); rows.append({**c, **build_bom(c, rng)})
    df = pd.DataFrame(rows)
    if noise > 0:  # random data-entry / legacy errors, for every column 1.5 %of the cells are replaced by random parts
        vocab = {t: sorted(set(df[t])) for t in TARGETS}
        for t in TARGETS:
            idx = np.where(rng.random(n) < noise)[0]
            df.loc[idx, t] = rng.choice(vocab[t], size=len(idx))
    return df


def oracle_violations(b):
    """Evaluation-only ground-truth cross-slot checks (7 physical/electrical compatibilities)."""
    du = b['Part_DriveUnit']; ev, phev = du.startswith('DU-EV'), du.startswith('DU-PHEV'); v = 0
    v += b['Part_Aftertreatment'] != ats_for(du)
    v += b['Part_TyreSet'] != TYRE.get(int(re.search(r'WHL-(\d+)', b['Part_WheelAssembly']).group(1)))
    bat = b['Part_BatteryPack']
    v += not ((ev and bat.startswith('BAT-EV')) or (phev and bat.startswith('BAT-PHEV')) or (not ev and not phev and bat.startswith('BAT-12V')))
    clg = b['Part_CoolingModule']
    v += not ((ev and clg == ('CLG-BATT-PASSIVE' if kwh(bat) <= 40 else 'CLG-BATT-LIQUID')) or (phev and clg == 'CLG-DUAL-LOOP')
              or (not ev and not phev and clg in ('CLG-RAD-STD', 'CLG-RAD-HD')))
    v += ev != (b['Part_Transmission'] == 'TR-1SPD-EV')
    if b['Part_ADAS_Computer'] == 'ECU-ADAS-L2-DUAL':
        v += 'QUALCOMM' not in b['Part_CockpitSoC']; v += b['Part_AirbagKit'] != 'AIRBAG-6'
    return int(v)


def build_catalog(df):
    rows = []
    extra = {'Part_DriveUnit': ['DU-EV-SINGLE-150KW'], 'Part_BatteryPack': ['BAT-EV-100KWH'], 'Part_WheelAssembly': ['WHL-20INCH-ALLOY']} #extra parts that never appear, to propse parts the model has never seen
    for t in TARGETS:
        for p in sorted(set(df[t]) | set(extra.get(t, []))):
            fam, attr = None, None
            if t == 'Part_DriveUnit': fam = 'EV' if p.startswith('DU-EV') else 'PHEV' if p.startswith('DU-PHEV') else 'ICE'; attr = DU_KW.get(p)
            elif t == 'Part_BatteryPack': fam = 'EV' if 'BAT-EV' in p else 'PHEV' if 'PHEV' in p else 'ICE'; attr = kwh(p)
            elif t == 'Part_WheelAssembly': attr = float(re.search(r'WHL-(\d+)', p).group(1))
            rows.append(dict(Slot=t, Part=p, Family=fam, Attribute=attr))
    return pd.DataFrame(rows)


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    df = generate(n, seed); df.to_csv('indian_vehicle_dataset.csv', index=False)
    build_catalog(df).to_csv('parts_catalog.csv', index=False)
    print(f'{len(df)} rows, {df[[c for c in df if not c.startswith("Part_")]].drop_duplicates().shape[0]} unique configs, '
          f'{len(TARGETS)} slots, {len(build_catalog(df))} catalog parts')
