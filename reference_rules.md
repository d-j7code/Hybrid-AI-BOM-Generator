# Base Component Rules

## 1. Vehicle Configuration

### Segment distribution
| Segment | Probability |
|---|---:|
| A_SEGMENT | 20% |
| B_SEGMENT | 35% |
| C_SEGMENT | 30% |
| D_SEGMENT | 15% |

### Allowed configuration by segment

| Segment | Body type | Powertrain | Performance | ADAS candidates | Tech tier |
|---|---|---|---|---|---|
| A_SEGMENT | HATCHBACK, COMPACT_SUV | ICE, EV_SINGLE | PERF_ECONOMY | ADAS_L0, ADAS_L1 | TIER_ECONOMY, TIER_STANDARD |
| B_SEGMENT | HATCHBACK, COMPACT_SUV, SEDAN | ICE, PHEV, EV_SINGLE | PERF_ECONOMY, PERF_STANDARD, PERF_HIGH | ADAS_L0, ADAS_L1, ADAS_L2 | TIER_ECONOMY, TIER_STANDARD, TIER_PREMIUM |
| C_SEGMENT | MID_SUV, SEDAN, MPV | ICE, PHEV, EV_SINGLE, EV_DUAL | PERF_STANDARD, PERF_HIGH | ADAS_L0, ADAS_L1, ADAS_L2 | TIER_STANDARD, TIER_PREMIUM, TIER_LUXURY |
| D_SEGMENT | LARGE_SUV, SEDAN, MPV | ICE, PHEV, EV_SINGLE, EV_DUAL | PERF_STANDARD, PERF_HIGH, PERF_ULTRA | ADAS_L0, ADAS_L1, ADAS_L2 | TIER_STANDARD, TIER_PREMIUM, TIER_LUXURY |

### Configuration selection
- Body type, performance class and tech tier are selected uniformly from the segment's allowed values.
- Powertrain weights: ICE 60%, PHEV 8%, EV_SINGLE 22%, EV_DUAL 10% (renormalized over the segment's allowed values).
- Market region: IN_METRO 50%, IN_REGIONAL 30%, IN_HIGHWAY_TERRAIN 20%.
- Model year: 2021 10%, 2022 15%, 2023 20%, 2024 30%, 2025 25%.
- TIER_ECONOMY allows only ADAS_L0.
- TIER_STANDARD excludes ADAS_L2.
- TIER_PREMIUM and TIER_LUXURY allow all ADAS levels available to the segment.
- ADAS is selected uniformly from the remaining allowed values.

## 2. Component Rules

### Part_DriveUnit

**ICE — selected by segment and performance**

| Segment | Performance | Drive unit options (weight) |
|---|---|---|
| A_SEGMENT | PERF_ECONOMY | DU-ICE-1.0L-NA (90%), DU-ICE-1.2L-NA (10%) |
| B_SEGMENT | PERF_ECONOMY | DU-ICE-1.2L-NA (85%), DU-ICE-1.0L-NA (15%) |
| B_SEGMENT | PERF_STANDARD | DU-ICE-1.2L-NA (40%), DU-ICE-1.2L-TURBO (60%) |
| B_SEGMENT | PERF_HIGH | DU-ICE-1.2L-TURBO (50%), DU-ICE-1.5L-TURBO (50%) |
| C_SEGMENT | PERF_STANDARD | DU-ICE-1.5L-TURBO (65%), DU-ICE-1.5L-DIESEL (35%) |
| C_SEGMENT | PERF_HIGH | DU-ICE-1.5L-TURBO (50%), DU-ICE-2.0L-DIESEL (30%), DU-ICE-2.0L-TURBO (20%) |
| D_SEGMENT | PERF_STANDARD | DU-ICE-2.0L-DIESEL (70%), DU-ICE-2.0L-TURBO (30%) |
| D_SEGMENT | PERF_HIGH | DU-ICE-2.0L-DIESEL (55%), DU-ICE-2.0L-TURBO (45%) |
| D_SEGMENT | PERF_ULTRA | DU-ICE-2.0L-DIESEL (30%), DU-ICE-2.0L-TURBO (70%) |

- In IN_HIGHWAY_TERRAIN, multiply diesel option weights by 1.6 before normalization.
- PHEV: DU-PHEV-1.5L-ATK.
- EV_DUAL: DU-EV-DUAL-200KW.
- EV_SINGLE in A_SEGMENT or B_SEGMENT: DU-EV-SINGLE-70KW (90%), DU-EV-SINGLE-110KW (10%).
- EV_SINGLE in C_SEGMENT or D_SEGMENT: DU-EV-SINGLE-110KW (85%), DU-EV-SINGLE-70KW (15%).

### Part_Transmission

| Condition | Options (weight) |
|---|---|
| ICE, A_SEGMENT | TR-5MT (60%), TR-AMT (40%) |
| ICE, B_SEGMENT + PERF_ECONOMY | TR-5MT (35%), TR-AMT (35%), TR-CVT (30%) |
| ICE, B_SEGMENT + PERF_STANDARD/PERF_HIGH | TR-6MT (20%), TR-6AT (35%), TR-7DCT (30%), TR-CVT (15%) |
| ICE, C_SEGMENT | TR-6AT (45%), TR-7DCT (35%), TR-6MT (20%) |
| ICE, D_SEGMENT | TR-8AT (70%), TR-7DCT (30%) |
| PHEV | TR-7DCT (85%), TR-6AT (15%) |
| EV | TR-1SPD-EV |

### Part_BatteryPack

| Condition | Options (weight) |
|---|---|
| ICE + TIER_PREMIUM/TIER_LUXURY | BAT-12V-LEAD (40%), BAT-12V-AGM (60%) |
| ICE + TIER_ECONOMY/TIER_STANDARD | BAT-12V-LEAD (85%), BAT-12V-AGM (15%) |
| PHEV | BAT-PHEV-15KWH (80%), BAT-PHEV-18KWH (20%) |
| EV + A_SEGMENT | BAT-EV-24KWH (70%), BAT-EV-40KWH (30%) |
| EV + B_SEGMENT | BAT-EV-40KWH (70%), BAT-EV-55KWH (30%) |
| EV + C_SEGMENT | BAT-EV-55KWH (65%), BAT-EV-40KWH (10%), BAT-EV-72KWH (25%) |
| EV + D_SEGMENT | BAT-EV-72KWH (90%), BAT-EV-55KWH (10%) |
| EV_DUAL (overrides segment rule) | BAT-EV-72KWH (70%), BAT-EV-90KWH (30%) |

### Part_CockpitSoC

| Tech tier | Part (weight) |
|---|---|
| TIER_ECONOMY | SOC-BASIC-MCU (100%) |
| TIER_STANDARD | SOC-MID-TI (85%), SOC-MID-NXP (15%) |
| TIER_PREMIUM | SOC-QUALCOMM-SA8155P (80%), SOC-QUALCOMM-SA8295P (20%) |
| TIER_LUXURY | SOC-QUALCOMM-SA8295P (100%) |

### Part_MemoryStorage

| Tech tier | Part (weight) |
|---|---|
| TIER_ECONOMY | MEM-4GB-32GB-eMMC (100%) |
| TIER_STANDARD | MEM-8GB-64GB-eMMC (85%), MEM-4GB-32GB-eMMC (15%) |
| TIER_PREMIUM | MEM-16GB-128GB-UFS (100%) |
| TIER_LUXURY | MEM-32GB-256GB-NVME (100%) |

### Part_ADAS_Computer

| ADAS level | Part |
|---|---|
| ADAS_L0 | ECU-ADAS-NONE |
| ADAS_L1 | ECU-ADAS-L1-SINGLE |
| ADAS_L2 | ECU-ADAS-L2-DUAL |

### Part_SensorSuite

| Condition | Part |
|---|---|
| ADAS_L0 | SENS-BASIC-4US |
| ADAS_L1 | SENS-MID-1RAD-4US |
| ADAS_L2 + TIER_LUXURY | SENS-TOP-2RAD-360CAM-12US |
| ADAS_L2 + other tiers | SENS-ADV-1RAD-360CAM-8US |

### Part_CameraArray

| Condition | Part (weight) |
|---|---|
| ADAS_L0 | CAM-REAR-720P (100%) |
| ADAS_L1 | CAM-DUAL-1080P (100%) |
| ADAS_L2 + TIER_LUXURY | CAM-ADV-ADAS-STEREO (70%), CAM-QUAD-360-HDR (30%) |
| ADAS_L2 + other tiers | CAM-QUAD-360-HDR (100%) |

### Part_DisplayPanel

`old_model = Model_Year <= 2022`

| Tech tier | Model year | Part (weight) |
|---|---|---|
| TIER_ECONOMY | Any | DSP-7INCH-DIGITAL (100%) |
| TIER_STANDARD | 2021–2022 | DSP-10INCH-CONNECTED (70%), DSP-8INCH-LEGACY (30%) |
| TIER_STANDARD | 2023–2025 | DSP-10INCH-CONNECTED (95%), DSP-8INCH-LEGACY (5%) |
| TIER_PREMIUM | 2021–2022 | DSP-DUAL-10INCH-CURVED (70%), DSP-DUAL-10INCH-FLAT (30%) |
| TIER_PREMIUM | 2023–2025 | DSP-DUAL-10INCH-CURVED (95%), DSP-DUAL-10INCH-FLAT (5%) |
| TIER_LUXURY | Any | DSP-DUAL-12INCH-HUD (100%) |

### Part_AudioAmplifier

| Tech tier | Base part |
|---|---|
| TIER_ECONOMY | AMP-STD-4CH-100W |
| TIER_STANDARD | AMP-MID-6CH-250W |
| TIER_PREMIUM | AMP-HIGH-8CH-400W |
| TIER_LUXURY | AMP-LUX-12CH-800W |

- Append `-B` with 12% probability; otherwise use the base part.

### Part_WheelAssembly

| Segment | Part (weight) |
|---|---|
| A_SEGMENT | WHL-14INCH-STEEL (80%), WHL-14INCH-ALLOY (20%) |
| B_SEGMENT | WHL-15INCH-ALLOY (50%), WHL-15INCH-STEEL (20%), WHL-16INCH-ALLOY (30%) |
| C_SEGMENT | WHL-16INCH-ALLOY (25%), WHL-17INCH-ALLOY (60%), WHL-18INCH-ALLOY (15%) |
| D_SEGMENT | WHL-17INCH-ALLOY (15%), WHL-18INCH-ALLOY (55%), WHL-19INCH-ALLOY (30%) |

### Part_TyreSet

| Wheel diameter | Tyre part |
|---:|---|
| 14 inch | TYR-155-80R14 |
| 15 inch | TYR-185-65R15 |
| 16 inch | TYR-205-55R16 |
| 17 inch | TYR-215-60R17 |
| 18 inch | TYR-235-55R18 |
| 19 inch | TYR-255-50R19 |
| 20 inch | TYR-255-45R20 |

- Tyre part must match the diameter in Part_WheelAssembly.

### Part_SteeringAssembly

| Segment | Part (weight) |
|---|---|
| A_SEGMENT or B_SEGMENT | STR-EPS-COLUMN (90%), STR-EPS-RACK (10%) |
| C_SEGMENT or D_SEGMENT | STR-EPS-RACK (95%), STR-EPS-COLUMN (5%) |

### Part_SuspensionModule

| Condition | Part (weight) |
|---|---|
| A_SEGMENT | SUSP-MACPHERSON-TORSION (100%) |
| B_SEGMENT + PERF_HIGH | SUSP-MACPHERSON-TORSION (50%), SUSP-MACPHERSON-MULTI-LINK (50%) |
| B_SEGMENT + other performance | SUSP-MACPHERSON-TORSION (100%) |
| C_SEGMENT | SUSP-MACPHERSON-MULTI-LINK (80%), SUSP-MACPHERSON-TORSION (20%) |
| D_SEGMENT + TIER_LUXURY | SUSP-ADAPTIVE-AIR (60%), SUSP-MACPHERSON-MULTI-LINK (40%) |
| D_SEGMENT + other tiers | SUSP-MACPHERSON-MULTI-LINK (90%), SUSP-ADAPTIVE-AIR (10%) |

### Part_Aftertreatment

| Drive unit | Part |
|---|---|
| Starts with `DU-EV` | ATS-NONE |
| Contains `DIESEL` | ATS-DOC-DPF-SCR |
| DU-ICE-1.0L-NA or DU-ICE-1.2L-NA | ATS-TWC |
| Other non-EV, non-diesel drive units | ATS-TWC-GPF |

### Part_CoolingModule

| Condition | Part (weight / rule) |
|---|---|
| ICE + IN_HIGHWAY_TERRAIN | CLG-RAD-HD (70%), CLG-RAD-STD (30%) |
| ICE + IN_METRO/IN_REGIONAL | CLG-RAD-STD (90%), CLG-RAD-HD (10%) |
| PHEV | CLG-DUAL-LOOP |
| EV + battery <= 40 kWh | CLG-BATT-PASSIVE |
| EV + battery > 40 kWh | CLG-BATT-LIQUID |

### Part_AirbagKit

| Condition | Part (weight) |
|---|---|
| ADAS_L2 | AIRBAG-6 (100%) |
| ADAS_L1 | AIRBAG-4 (50%), AIRBAG-6 (50%) |
| ADAS_L0 + A_SEGMENT | AIRBAG-2 (80%), AIRBAG-4 (20%) |
| ADAS_L0 + B_SEGMENT | AIRBAG-2 (30%), AIRBAG-4 (70%) |
| ADAS_L0 + C_SEGMENT | AIRBAG-4 (50%), AIRBAG-6 (50%) |
| ADAS_L0 + D_SEGMENT | AIRBAG-6 (80%), AIRBAG-4 (20%) |

### Part_Headlamp

| Tech tier | Part (weight) |
|---|---|
| TIER_ECONOMY | HL-HALOGEN (100%) |
| TIER_STANDARD | HL-LED-PROJ (70%), HL-HALOGEN (30%) |
| TIER_PREMIUM | HL-LED-MATRIX (30%), HL-LED-PROJ (70%) |
| TIER_LUXURY | HL-LED-MATRIX (90%), HL-LED-PROJ (10%) |

### Part_HVAC

| Tech tier | Part (weight) |
|---|---|
| TIER_ECONOMY | HVAC-MANUAL (100%) |
| TIER_STANDARD | HVAC-AUTO-SINGLE (80%), HVAC-MANUAL (20%) |
| TIER_PREMIUM | HVAC-AUTO-DUAL (100%) |
| TIER_LUXURY | HVAC-AUTO-TRI (100%) |

## 3. Cross-Component Compatibility Rules

These are the seven checks in `oracle_violations()`.

1. **Drive unit → aftertreatment:** `Part_Aftertreatment` must equal the value returned by the drive-unit mapping above.
2. **Wheel → tyre:** `Part_TyreSet` must match the wheel diameter in `Part_WheelAssembly`.
3. **Drive unit → battery family:**
   - EV drive unit → battery starts with `BAT-EV`.
   - PHEV drive unit → battery starts with `BAT-PHEV`.
   - Other drive unit → battery starts with `BAT-12V`.
4. **Powertrain/battery → cooling:**
   - EV → passive cooling at 40 kWh or below; liquid cooling above 40 kWh.
   - PHEV → `CLG-DUAL-LOOP`.
   - ICE → `CLG-RAD-STD` or `CLG-RAD-HD`.
5. **Drive unit → transmission:**
   - EV drive unit requires `TR-1SPD-EV`.
   - Non-EV drive unit must not use `TR-1SPD-EV`.
6. **ADAS L2 → Cockpit SoC:** `ECU-ADAS-L2-DUAL` requires a Cockpit SoC containing `QUALCOMM`.
7. **ADAS L2 → airbags:** `ECU-ADAS-L2-DUAL` requires `AIRBAG-6`.

## 4. Catalog-Only Parts

These parts are added to `parts_catalog.csv` but are not selected by the normal BOM generation rules:

- `Part_DriveUnit`: `DU-EV-SINGLE-150KW`
- `Part_BatteryPack`: `BAT-EV-100KWH`
- `Part_WheelAssembly`: `WHL-20INCH-ALLOY`

## 5. Dataset Noise

- Default row count: 8,000.
- Default seed: 7.
- Noise rate: 1.5% per target component cell.
- Each `Part_*` cell has a 1.5% chance of being replaced with a random value from that component column's generated vocabulary.
- Configuration columns are not modified by the noise step.
- Noise is applied after BOM generation and can create rule violations.

## 6. Notes

- The ADAS L2 → Qualcomm SoC condition is checked by `oracle_violations()` but is not enforced in `build_bom()`. A standard-tier configuration can select ADAS_L2 and a non-Qualcomm SoC.
- The ADAS L2 → AIRBAG-6 condition is also checked by the oracle; the BOM builder already assigns AIRBAG-6 for ADAS_L2.
- `oracle_violations()` checks seven cross-slot conditions only. It does not validate every segment/tier/performance selection rule listed above.
- Probability weights describe the generator's sampling behavior; they are not hard constraints.
- `DU_KW` values are catalog attributes and do not affect component selection.
- The 20-inch tyre mapping exists, but 20-inch wheels are not normally generated; the 20-inch wheel is catalog-only.
- `Body_Type` does not directly affect BOM component selection.
- `Market_Region` affects ICE drive-unit weighting and ICE cooling selection.
- `Model_Year` affects only the display-panel selection.
- PHEV maps to `ATS-TWC-GPF` through the aftertreatment function.
