import pandas as pd
import numpy as np
import hashlib
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
import joblib

# =====================================================================
# DECODER: PARSE 26-CHARACTER BUILD CODE (BOM PAPER 6 STANDARD)
# =====================================================================
def decode_build_code(build_code):
    """
    Decodes a 26-character build code back into structured feature attributes.
    Layout: IN(2) + Segment(1) + Body(3) + Powertrain(3) + Perf(3) + ADAS(2) + Tier(3) + Region(3) + Hash(6) = 26 chars
    """
    if len(build_code) != 26:
        raise ValueError(f"Build code must be exactly 26 characters. Got length {len(build_code)}")

    segment_code = build_code[2:3]
    body_code = build_code[3:6]
    pwr_code = build_code[6:9]
    perf_code = build_code[9:12]
    adas_code = build_code[12:14]
    tech_code = build_code[14:17]
    reg_code = build_code[17:20]

    segment_map = {'A': 'A_SEGMENT', 'B': 'B_SEGMENT', 'C': 'C_SEGMENT', 'D': 'D_SEGMENT'}
    body_map = {'HAT': 'HATCHBACK', 'CSU': 'COMPACT_SUV', 'MSU': 'MID_SUV', 'LSU': 'LARGE_SUV', 'SED': 'SEDAN', 'MPV': 'MPV'}
    pwr_map = {'ICE': 'ICE', 'PHE': 'PHEV', 'EVS': 'EV_SINGLE', 'EVD': 'EV_DUAL'}
    perf_map = {'ECO': 'PERF_ECONOMY', 'STD': 'PERF_STANDARD', 'HGH': 'PERF_HIGH', 'ULT': 'PERF_ULTRA'}
    adas_map = {'L0': 'ADAS_L0', 'L1': 'ADAS_L1', 'L2': 'ADAS_L2'}
    tech_map = {'ECO': 'TIER_ECONOMY', 'STD': 'TIER_STANDARD', 'PRM': 'TIER_PREMIUM', 'LUX': 'TIER_LUXURY'}
    reg_map = {'MET': 'IN_METRO', 'REG': 'IN_REGIONAL', 'HWY': 'IN_HIGHWAY_TERRAIN'}

    return {
        'Vehicle_Segment': segment_map[segment_code],
        'Body_Type': body_map[body_code],
        'Powertrain_Architecture': pwr_map[pwr_code],
        'Performance_Class': perf_map[perf_code],
        'ADAS_Level': adas_map[adas_code],
        'Tech_Tier': tech_map[tech_code],
        'Market_Region': reg_map[reg_code]
    }


# =====================================================================
# STAGE 1: RULE EXTRACTION & MODEL TRAINING ENGINE
# =====================================================================
class NeuroSymbolicBOMEngine:
    def __init__(self, dataset_path='indian_vehicle_dataset.csv'):
        self.dataset_path = dataset_path
        self.feature_cols = [
            'Vehicle_Segment', 'Body_Type', 'Powertrain_Architecture',
            'Performance_Class', 'ADAS_Level', 'Tech_Tier', 'Market_Region'
        ]
        self.target_cols = [
            'Part_DriveUnit', 'Part_Transmission', 'Part_BatteryPack',
            'Part_CockpitSoC', 'Part_MemoryStorage', 'Part_ADAS_Computer',
            'Part_SensorSuite', 'Part_CameraArray', 'Part_DisplayPanel',
            'Part_AudioAmplifier', 'Part_WheelAssembly', 'Part_SteeringAssembly',
            'Part_SuspensionModule'
        ]
        self.model_pipeline = None

    def train_extraction_model(self):
        """Loads historical BOM data and extracts multi-target decision model."""
        print("--> [Stage 1] Extracting configuration patterns from historical BOMs...")
        df = pd.read_csv(self.dataset_path)
        X = df[self.feature_cols]
        y = df[self.target_cols]

        preprocessor = ColumnTransformer(
            transformers=[('cat', OneHotEncoder(handle_unknown='ignore'), self.feature_cols)]
        )

        self.model_pipeline = Pipeline(steps=[
            ('preprocessor', preprocessor),
            ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
        ])

        self.model_pipeline.fit(X, y)
        print(f"    Successfully trained extraction engine on {len(df)} historical vehicle BOMs.")

    # =====================================================================
    # STAGE 2: VARIANT / SPECIAL EDITION eBOM GENERATOR
    # =====================================================================
    def generate_ebom(self, input_specs):
        """
        Predicts Level 2 physical parts from structured specs or Build Code.
        Accepts dictionary or 26-char string.
        """
        if isinstance(input_specs, str):
            specs_dict = decode_build_code(input_specs)
        else:
            specs_dict = input_specs

        input_df = pd.DataFrame([specs_dict])
        raw_predictions = self.model_pipeline.predict(input_df)[0]

        # Map predictions to key-value eBOM dictionary
        ebom = {col: pred for col, pred in zip(self.target_cols, raw_predictions)}
        
        # Append Level 1 Static Systematic Components
        ebom['SYS_Wiper_Motor'] = 'SYS-IN-WIPER-01'
        ebom['SYS_Brake_Booster'] = 'SYS-IN-BRAKE-ABS'
        ebom['SYS_12V_Socket'] = 'SYS-IN-12V-PLUG'

        return ebom, specs_dict

    # =====================================================================
    # STAGE 3: SYMBOLIC CONSTRAINT GUARDRAIL & AUTO-REPAIR ENGINE
    # =====================================================================
    def validate_and_repair_ebom(self, ebom, specs_dict):
        """
        Evaluates physical/commercial Boolean predicates (BOM Paper 4 logic)
        and auto-repairs any rule violations or incomplete slots.
        """
        repaired_ebom = ebom.copy()
        repair_logs = []

        # PREDICATE 1: ADAS Level 2 Hardware Dependencies
        if specs_dict.get('ADAS_Level') == 'ADAS_L2':
            if repaired_ebom['Part_ADAS_Computer'] != 'ECU-ADAS-L2-DUAL':
                repair_logs.append(f"Fixed ADAS Computer: '{repaired_ebom['Part_ADAS_Computer']}' -> 'ECU-ADAS-L2-DUAL' (L2 Mandate)")
                repaired_ebom['Part_ADAS_Computer'] = 'ECU-ADAS-L2-DUAL'
            
            if repaired_ebom['Part_CockpitSoC'] not in ['SOC-QUALCOMM-SA8155P', 'SOC-QUALCOMM-SA8295P']:
                repair_logs.append(f"Upgraded SoC: '{repaired_ebom['Part_CockpitSoC']}' -> 'SOC-QUALCOMM-SA8155P' (L2 Processing Power Requirement)")
                repaired_ebom['Part_CockpitSoC'] = 'SOC-QUALCOMM-SA8155P'

        # PREDICATE 2: Dual EV Powertrain Alignment
        if specs_dict.get('Powertrain_Architecture') == 'EV_DUAL':
            if repaired_ebom['Part_DriveUnit'] != 'DU-EV-DUAL-200KW':
                repair_logs.append(f"Fixed Drive Unit: '{repaired_ebom['Part_DriveUnit']}' -> 'DU-EV-DUAL-200KW'")
                repaired_ebom['Part_DriveUnit'] = 'DU-EV-DUAL-200KW'
            
            if repaired_ebom['Part_BatteryPack'] != 'BAT-EV-72KWH':
                repair_logs.append(f"Fixed Battery Pack: '{repaired_ebom['Part_BatteryPack']}' -> 'BAT-EV-72KWH'")
                repaired_ebom['Part_BatteryPack'] = 'BAT-EV-72KWH'
            
            if repaired_ebom['Part_Transmission'] != 'TR-1SPD-EV':
                repair_logs.append(f"Fixed Transmission: '{repaired_ebom['Part_Transmission']}' -> 'TR-1SPD-EV'")
                repaired_ebom['Part_Transmission'] = 'TR-1SPD-EV'

        # PREDICATE 3: Luxury Tech Tier Hardware Package
        if specs_dict.get('Tech_Tier') == 'TIER_LUXURY':
            if repaired_ebom['Part_DisplayPanel'] != 'DSP-DUAL-12INCH-HUD':
                repair_logs.append(f"Upgraded Display: '{repaired_ebom['Part_DisplayPanel']}' -> 'DSP-DUAL-12INCH-HUD'")
                repaired_ebom['Part_DisplayPanel'] = 'DSP-DUAL-12INCH-HUD'
            
            if repaired_ebom['Part_AudioAmplifier'] != 'AMP-LUX-12CH-800W':
                repair_logs.append(f"Upgraded Audio: '{repaired_ebom['Part_AudioAmplifier']}' -> 'AMP-LUX-12CH-800W'")
                repaired_ebom['Part_AudioAmplifier'] = 'AMP-LUX-12CH-800W'

        # PREDICATE 4: D-Segment Heavy Duty Offroad Chassis Rule
        if specs_dict.get('Vehicle_Segment') == 'D_SEGMENT' and specs_dict.get('Market_Region') == 'IN_HIGHWAY_TERRAIN' and specs_dict.get('Body_Type') == 'LARGE_SUV':
            if repaired_ebom['Part_SuspensionModule'] not in ['SUSP-HEAVY-DUTY-4X4', 'SUSP-ADAPTIVE-AIR']:
                repair_logs.append(f"Upgraded Suspension: '{repaired_ebom['Part_SuspensionModule']}' -> 'SUSP-HEAVY-DUTY-4X4'")
                repaired_ebom['Part_SuspensionModule'] = 'SUSP-HEAVY-DUTY-4X4'

        status = 'Repaired 🛠️' if len(repair_logs) > 0 else 'Valid ✅'
        return repaired_ebom, status, repair_logs


# =====================================================================
# DEMONSTRATION SUITE & EXPERIMENTATION
# =====================================================================
def run_demo():
    print("=" * 80)
    print("  AI-DRIVEN NEURO-SYMBOLIC VEHICLE eBOM GENERATOR & REPAIR SYSTEM")
    print("=" * 80)

    # Initialize and train
    engine = NeuroSymbolicBOMEngine()
    engine.train_extraction_model()

    # -----------------------------------------------------------------
    # DEMO 1: Standard New Variant Generation from 26-Char Build Code
    # -----------------------------------------------------------------
    sample_code = "INCMSUPHESTDL2LUXMET6749FA"
    print(f"\n[Demo 1] Generating eBOM for New Variant with Build Code: '{sample_code}'")
    raw_ebom, decoded_specs = engine.generate_ebom(sample_code)
    validated_ebom, status, repairs = engine.validate_and_repair_ebom(raw_ebom, decoded_specs)

    print(f"Status: {status}")
    print("Decoded Feature Specs:", decoded_specs)
    print("\nGenerated Level 2 Physical eBOM:")
    for k, v in validated_ebom.items():
        print(f" - {k:22}: {v}")

    # -----------------------------------------------------------------
    # DEMO 2: Special Edition Creation ("Night Edition" Package Override)
    # -----------------------------------------------------------------
    print("\n" + "-" * 80)
    print("[Demo 2] Special Edition Construction: 'Base Compact SUV + Night Edition Package'")
    
    # Base specification for a standard compact SUV
    base_spec = {
        'Vehicle_Segment': 'B_SEGMENT',
        'Body_Type': 'COMPACT_SUV',
        'Powertrain_Architecture': 'ICE',
        'Performance_Class': 'PERF_STANDARD',
        'ADAS_Level': 'ADAS_L1',
        'Tech_Tier': 'TIER_STANDARD',
        'Market_Region': 'IN_REGIONAL'
    }

    # Apply "Special Edition Delta Specs" (Upgrade to Premium Tier & ADAS L2)
    special_edition_spec = base_spec.copy()
    special_edition_spec['Tech_Tier'] = 'TIER_PREMIUM'
    special_edition_spec['ADAS_Level'] = 'ADAS_L2'

    print("Special Edition Delta Upgrades: ADAS_L1 -> ADAS_L2, TIER_STANDARD -> TIER_PREMIUM")
    raw_se_ebom, _ = engine.generate_ebom(special_edition_spec)
    final_se_ebom, se_status, se_repairs = engine.validate_and_repair_ebom(raw_se_ebom, special_edition_spec)

    print(f"Validation Status: {se_status}")
    if se_repairs:
        print("Auto-Repair Guardrail Logs:")
        for log in se_repairs:
            print(f"  * {log}")

    print("\nFinal Special Edition eBOM:")
    for k in ['Part_CockpitSoC', 'Part_MemoryStorage', 'Part_ADAS_Computer', 'Part_DisplayPanel', 'Part_AudioAmplifier']:
        print(f" - {k:22}: {final_se_ebom[k]}")

    # -----------------------------------------------------------------
    # DEMO 3: Noise & Corruption Resilience Test (Synthetic Noise Experiment)
    # -----------------------------------------------------------------
    print("\n" + "-" * 80)
    print("[Demo 3] Noise & Repair Resilience Experiment")
    print("Simulating 20% random component noise/corruption on 1,000 draft BOMs...")

    df_test = pd.read_csv('indian_vehicle_dataset.csv').sample(1000, random_state=42)
    
    total_parts = 0
    raw_correct = 0
    repaired_correct = 0

    for _, row in df_test.iterrows():
        spec = {col: row[col] for col in engine.feature_cols}
        true_bom = {col: row[col] for col in engine.target_cols}

        # Predict raw eBOM from spec
        raw_ebom, _ = engine.generate_ebom(spec)

        # Inject artificial noise into raw eBOM (20% corrupted slots)
        corrupted_ebom = raw_ebom.copy()
        for col in engine.target_cols:
            if np.random.rand() < 0.20:
                corrupted_ebom[col] = 'INVALID-PART-NOISE'

        # Evaluate raw corrupted accuracy
        for col in engine.target_cols:
            if corrupted_ebom[col] == true_bom[col]:
                raw_correct += 1

        # Pass through Symbolic Repair Guardrail
        repaired_ebom, _, _ = engine.validate_and_repair_ebom(corrupted_ebom, spec)
        
        for col in engine.target_cols:
            if repaired_ebom[col] == true_bom[col]:
                repaired_correct += 1
            total_parts += 1

    print(f" * Raw Noisy ML Accuracy      : {(raw_correct / total_parts) * 100:.2f}%")
    print(f" * Neuro-Symbolic Repaired Acc: {(repaired_correct / total_parts) * 100:.2f}%")
    print("=" * 80)


if __name__ == '__main__':
    run_demo()
