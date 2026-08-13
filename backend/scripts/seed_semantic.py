"""Seed the company semantic layer (PostgreSQL) with the Electric Arc Furnace.

Data transcribed from the plant's EAF reference (tags, alarms, energy/production/
electrode/process/utility/quality/cost parameters + KPIs). Idempotent — safe to
re-run. Run from the backend/ directory:

    ./venv/bin/python scripts/seed_semantic.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core import postgres, semantic  # noqa: E402

MACHINE = "EAF"


def A(name, unit="", formula="", description=""):
    return {"name": name, "unit": unit, "formula": formula, "description": description}


def T(name, address, data_type, description="", unit="", raw_address="", default="", kind=""):
    return {"name": name, "address": address, "data_type": data_type,
            "description": description, "unit": unit, "raw_address": raw_address,
            "default": default, "kind": kind}


def AL(number, description, bit_address, severity, trigger=""):
    return {"number": number, "description": description,
            "bit_address": bit_address, "severity": severity, "trigger": trigger}


def D(name, formula, inputs, unit="", output="", description=""):
    """A derived attribute: a field COMPUTED from PLC tags via a formula."""
    return {"name": name, "unit": unit, "formula": formula, "inputs": inputs,
            "output": output, "derived": True, "description": description}


# --- STEP 7 program structure -------------------------------------------------
PROGRAM_BLOCKS = [
    {"block": "OB1", "purpose": "main cyclic program"},
    {"block": "OB35", "purpose": "100 ms cyclic interrupt — electrode regulation / PID"},
    {"block": "OB82", "purpose": "diagnostic interrupt — module fault"},
    {"block": "OB85", "purpose": "program execution error"},
    {"block": "OB86", "purpose": "rack / station failure"},
    {"block": "OB87", "purpose": "communication fault"},
    {"block": "OB100", "purpose": "cold restart / initialization"},
    {"block": "OB121", "purpose": "programming error"},
    {"block": "OB122", "purpose": "I/O access error"},
]
DATA_BLOCKS = [
    {"block": "DB1", "purpose": "scaled analog process values (Real)"},
    {"block": "DB2", "purpose": "alarm bits & buffer (ALARM_S)"},
    {"block": "DB3", "purpose": "setpoints & thresholds"},
    {"block": "DB10", "purpose": "heat record — per-heat energy / production log"},
]

# --- Real Siemens S7-300 PLC tags ---------------------------------------------
# Convention: digital I/O on %I0.x / %Q0.x (Bool, byte.bit); status marker %M;
# analog channels read at peripheral words %IW256+ (raw), scaled to engineering-
# unit Reals in DB1 (%DB1.DBDx, 4 bytes; Int/Word = 2 bytes); operator setpoints /
# thresholds in DB3. Mirrors standard STEP 7 EAF projects.
TAGS = [
    # Digital inputs — operator commands & field switches (%I0.x, Bool)
    T("Furnace_Start", "%I0.0", "Bool", "Furnace start command (operator)"),
    T("Furnace_Stop", "%I0.1", "Bool", "Furnace stop command (operator)"),
    T("Cooling_Water_Flow", "%I0.2", "Bool", "Cooling water flow switch OK"),
    T("Roof_Open", "%I0.3", "Bool", "Furnace roof open limit switch"),
    T("Roof_Closed", "%I0.4", "Bool", "Furnace roof closed limit switch"),
    T("Power_On", "%I0.5", "Bool", "Main power ON feedback"),
    T("Breaker_Closed", "%I0.6", "Bool", "HV breaker closed (aux contact)"),
    T("Emergency_Stop", "%I0.7", "Bool", "E-stop input (NC)"),
    # Digital outputs — electrode regulation valves (%Q0.x, Bool)
    T("Electrode_Up", "%Q0.0", "Bool", "Raise electrode (regulation valve)"),
    T("Electrode_Down", "%Q0.1", "Bool", "Lower electrode (regulation valve)"),
    # Internal status marker
    T("EAF_Run", "%M10.0", "Bool", "Furnace running status"),
    # Analog sensors — raw peripheral word scaled to Real in DB1
    T("Electrode_Current", "%DB1.DBD0", "Real", "Arc current (scaled)", "kA", "%IW256", kind="sensor"),
    T("Arc_Voltage", "%DB1.DBD4", "Real", "Arc voltage (scaled)", "V", "%IW258", kind="sensor"),
    T("Transformer_Tap", "%DB1.DBW8", "Int", "Transformer tap position", "", "%IW260", kind="sensor"),
    T("Hydraulic_Pressure", "%DB1.DBD10", "Real", "Hydraulic system pressure", "bar", "%IW262", kind="sensor"),
    T("Bucket_Position", "%DB1.DBD14", "Real", "Scrap bucket position", "", "%IW264", kind="sensor"),
    T("Oxygen_Flow", "%DB1.DBD18", "Real", "Oxygen flow", "Nm³/h", "%IW266", kind="sensor"),
    T("Carbon_Injection", "%DB1.DBD22", "Real", "Carbon injection rate", "kg/min", "%QW256", kind="sensor"),
    T("Furnace_Temperature", "%DB1.DBD26", "Real", "Bath temperature (scaled)", "°C", "%IW268", kind="sensor"),
    T("Transformer_Temp", "%DB1.DBD30", "Real", "Transformer winding temperature", "°C", "%IW270", kind="sensor"),
    T("Oxygen_Pressure", "%DB1.DBD34", "Real", "Oxygen supply pressure", "bar", "%IW272", kind="sensor"),
    T("Furnace_Tilt_Angle", "%DB1.DBD38", "Real", "Furnace tilt angle", "deg", "%IW274", kind="sensor"),
    T("Power_Factor", "%DB1.DBD42", "Real", "Power factor (cos phi)", "", "%IW276", kind="sensor"),
    # Operator setpoints / alarm thresholds (DB3, Real) — defaults, editable on the HMI
    T("Transformer_Temp_SP", "%DB3.DBD0", "Real", "Transformer overtemp trip setpoint", "°C", default="120", kind="setpoint"),
    T("Arc_Current_Max_SP", "%DB3.DBD4", "Real", "Arc current high-limit setpoint", "kA", default="65", kind="setpoint"),
    T("Arc_Voltage_Max_SP", "%DB3.DBD8", "Real", "Arc voltage high-limit setpoint", "V", default="800", kind="setpoint"),
    T("Hydraulic_Pressure_Min_SP", "%DB3.DBD12", "Real", "Hydraulic low-pressure setpoint", "bar", default="140", kind="setpoint"),
    T("Oxygen_Pressure_Min_SP", "%DB3.DBD16", "Real", "Oxygen low-pressure setpoint", "bar", default="6", kind="setpoint"),
    T("Furnace_Tilt_Max_SP", "%DB3.DBD20", "Real", "Furnace tilt limit setpoint", "deg", default="15", kind="setpoint"),
    T("Bath_Temp_Target_SP", "%DB3.DBD24", "Real", "Tap temperature target", "°C", default="1620", kind="setpoint"),
]

# --- Alarms with bit address, severity and trigger condition ------------------
ALARMS = [
    AL("A001", "Emergency Stop Activated", "%DB2.DBX0.0", "Critical", "Emergency_Stop = TRUE"),
    AL("A002", "Hydraulic Pressure Low", "%DB2.DBX0.1", "Major", "Hydraulic_Pressure < Hydraulic_Pressure_Min_SP"),
    AL("A003", "Cooling Water Flow Low", "%DB2.DBX0.2", "Critical", "Cooling_Water_Flow = FALSE"),
    AL("A004", "Electrode Regulation Fault", "%DB2.DBX0.3", "Major", "electrode regulation loop error"),
    AL("A005", "Electrode Broken", "%DB2.DBX0.4", "Major", "electrode continuity lost"),
    AL("A006", "Electrode Slip Fault", "%DB2.DBX0.5", "Warning", "electrode slip detected"),
    AL("A007", "Furnace Roof Not Closed", "%DB2.DBX0.6", "Warning", "Roof_Closed = FALSE at power-on"),
    AL("A008", "Transformer Overtemperature", "%DB2.DBX0.7", "Critical", "Transformer_Temp > Transformer_Temp_SP"),
    AL("A009", "Main Breaker Trip", "%DB2.DBX1.0", "Critical", "Breaker_Closed = FALSE while EAF_Run"),
    AL("A010", "Arc Current High", "%DB2.DBX1.1", "Major", "Electrode_Current > Arc_Current_Max_SP"),
    AL("A011", "Arc Voltage High", "%DB2.DBX1.2", "Major", "Arc_Voltage > Arc_Voltage_Max_SP"),
    AL("A012", "Oxygen Pressure Low", "%DB2.DBX1.3", "Warning", "Oxygen_Pressure < Oxygen_Pressure_Min_SP"),
    AL("A013", "Carbon Injection Fault", "%DB2.DBX1.4", "Warning", "carbon injection feedback fault"),
    AL("A014", "PLC Communication Failure", "%DB2.DBX1.5", "Critical", "OB86 / OB87 comms fault"),
    AL("A015", "Profibus Communication Fault", "%DB2.DBX1.6", "Critical", "Profibus DP station fault (OB86)"),
    AL("A016", "Analog Input Failure", "%DB2.DBX1.7", "Major", "OB82 diagnostic on AI module"),
    AL("A017", "Analog Output Failure", "%DB2.DBX2.0", "Major", "OB82 diagnostic on AO module"),
    AL("A018", "Furnace Tilt Limit Reached", "%DB2.DBX2.1", "Warning", "Furnace_Tilt_Angle > Furnace_Tilt_Max_SP"),
    AL("A019", "Cooling Pump Failure", "%DB2.DBX2.2", "Major", "cooling pump run feedback lost"),
    AL("A020", "VFD Fault", "%DB2.DBX2.3", "Major", "drive VFD fault word set"),
]

PARAMETERS = [
    # Derived fields — attributes COMBINED FROM TAGS via a formula (the core idea:
    # values not measured directly, computed from live PLC tags).
    ("Derived Fields", "derived",
     "Fields computed from live PLC tags via formulas (not measured directly).", [
         D("Active Power", "sqrt(3) * Arc_Voltage * Electrode_Current * Power_Factor / 1000",
           ["Arc_Voltage", "Electrode_Current", "Power_Factor"], unit="MW", output="%DB1.DBD46",
           description="Real (active) electrical power drawn by the arc"),
         D("Electrode Resistance", "Arc_Voltage / Electrode_Current",
           ["Arc_Voltage", "Electrode_Current"], unit="mOhm", output="%DB1.DBD50",
           description="Arc/electrode resistance = V / I"),
     ], []),
    ("Heat Identification", "identification",
     "Identifies each heat so energy and cost can be tracked per Heat ID.", [
         A("Heat ID", description="Unique heat number"),
         A("Furnace ID", description="Furnace or unit number"),
         A("Batch ID", description="Production batch"),
         A("Grade", description="Steel grade"),
         A("Scrap Mix", description="Scrap recipe"),
         A("Operator", description="Shift operator"),
         A("Shift", description="A/B/C or Day/Night"),
         A("Start Time", description="Heat start timestamp"),
         A("End Time", description="Heat end timestamp"),
         A("Tap Time", description="Tapping timestamp"),
         A("Duration", "min", description="Total heat time"),
     ], []),
    ("Energy", "electrical energy",
     "Electrical energy consumption tracked per heat.", [
         A("Energy Start Meter", "kWh"), A("Energy End Meter", "kWh"),
         A("Net Energy Used", "kWh", "Energy End Meter - Energy Start Meter"),
         A("Active Energy", "kWh"), A("Reactive Energy", "kVArh"),
         A("Apparent Energy", "kVAh"), A("Average Power", "MW"),
         A("Maximum Power", "MW"), A("Power-On Time", "min"),
         A("Power-Off Time", "min"), A("Arc-On Time", "min"), A("Idle Time", "min"),
         A("Transformer Tap Changes", "count"), A("Electrode Regulation Time", "min"),
     ],
     [{"name": "Specific Energy Consumption (SEC)", "unit": "kWh/t",
       "formula": "Total kWh / Liquid Steel Tonnes",
       "typical": "UHP EAF 280-360 kWh/t; conventional 350-500 kWh/t"}]),
    ("Production", "production",
     "Charge materials and steel output per heat.", [
         A("Scrap Weight", "t"), A("DRI Weight", "t"), A("Pig Iron Weight", "t"),
         A("Hot Metal Weight", "t"), A("Lime", "kg"), A("Dolomite", "kg"),
         A("Carbon Addition", "kg"), A("Alloy Additions", "kg"),
         A("Oxygen Consumption", "Nm³"), A("Natural Gas", "Nm³"),
         A("Burner Fuel", "Nm³"), A("Final Steel Weight", "t"),
         A("Yield", "%", "Steel Produced / Charge Weight"),
     ], []),
    ("Electrode Consumption", "consumables",
     "Graphite electrode usage and events per heat.", [
         A("Electrode Start Length", "mm"), A("Electrode End Length", "mm"),
         A("Electrode Consumption", "kg"), A("Electrode Breakages", "count"),
         A("Electrode Slip Events", "count"),
     ], []),
    ("Process Parameters", "process",
     "Electrical and timing process values during the heat.", [
         A("Average Arc Current", "kA"), A("Average Arc Voltage", "V"),
         A("Power Factor", "%"), A("Secondary Voltage", "V"),
         A("Transformer Tap", "number"), A("Electrode Position", "mm"),
         A("Furnace Roof Open Time", "min"), A("Furnace Tilt Time", "min"),
         A("Melt Down Time", "min"), A("Refining Time", "min"),
     ], []),
    ("Utilities", "utilities",
     "Cooling water, air and hydraulic utilities.", [
         A("Cooling Water Consumption", "m³"), A("Cooling Water Temperature In", "°C"),
         A("Cooling Water Temperature Out", "°C"), A("Compressed Air", "Nm³"),
         A("Hydraulic Oil Temperature", "°C"), A("Hydraulic Pressure", "bar"),
     ], []),
    ("Quality", "quality",
     "Tap chemistry and grade results.", [
         A("Tap Temperature", "°C"), A("Carbon %", "%"), A("Oxygen ppm", "ppm"),
         A("Final Chemistry", description="Various"), A("Steel Grade", description="Text"),
     ], []),
    ("Alarm & Downtime", "reliability",
     "Alarm counts, trips and downtime per heat.", [
         A("Alarm Count", "count", description="Total alarms during heat"),
         A("Major Alarm Count", "count", description="Critical alarms"),
         A("Electrode Trips", "count"), A("Transformer Trips", "count"),
         A("Water Flow Trips", "count"), A("Breaker Trips", "count"),
         A("PLC Faults", "count"), A("Communication Faults", "count"),
         A("Downtime Reason", description="Text"), A("Delay Time", "min"),
     ], []),
    ("Cost", "cost",
     "Per-heat cost breakdown.", [
         A("Electricity Cost", formula="kWh × Energy Rate"),
         A("Oxygen Cost", formula="Nm³ × Rate"),
         A("Electrode Cost", formula="kg × Rate"),
         A("Alloy Cost", formula="kg × Rate"),
         A("Total Heat Cost", formula="Sum of all costs"),
         A("Cost per Ton", formula="Total Cost / Steel Tonnes"),
     ], []),
    ("KPIs", "kpi",
     "Recommended energy / efficiency KPIs.", [
         A("kWh per Ton", "kWh/t", "Total kWh / Steel Tonnes"),
         A("kWh per Minute", "kWh/min", "Total kWh / Heat Duration"),
         A("MW Average", "MW", "kWh / Power-On Hours"),
         A("Arc Efficiency", "%", "Arc-On Time / Heat Time"),
         A("Electrode kg/Ton", "kg/t", "Electrode Consumption / Steel Tonnes"),
         A("Oxygen Nm³/Ton", "Nm³/t", "Oxygen / Steel Tonnes"),
         A("Yield %", "%", "Steel Produced / Charge Weight"),
         A("Cost per Ton", "cost/t", "Total Cost / Steel Tonnes"),
     ], []),
]


def main() -> None:
    if not postgres.available():
        print("ERROR: PostgreSQL is not reachable. Start it and create the database, e.g.:")
        print("  brew services start postgresql@17     # macOS")
        print("  createdb factory_semantic")
        print(f"  (connection string: {__import__('app.config', fromlist=['settings']).settings.postgres_uri})")
        sys.exit(1)

    semantic.ensure_indexes()
    semantic.upsert_machine(
        MACHINE, "Electric Arc Furnace",
        plc={"vendor": "Siemens", "family": "SIMATIC S7-300", "cpu": "CPU 317-2 DP"},
        aliases=["eaf", "electric arc furnace", "arc furnace", "furnace"],
        description="Scrap-melting electric arc furnace with electrode regulation, "
                    "transformer, hydraulics and water cooling.",
        program_blocks=PROGRAM_BLOCKS,
        data_blocks=DATA_BLOCKS,
    )
    n_tags = semantic.upsert_tags(MACHINE, TAGS)
    n_alarms = semantic.upsert_alarms(MACHINE, ALARMS)
    for name, category, desc, attrs, kpis in PARAMETERS:
        semantic.upsert_parameter(MACHINE, name, attrs, category=category,
                                  description=desc, kpis=kpis)

    print(f"Seeded machine {MACHINE}: {n_tags} tags, {n_alarms} alarms, "
          f"{len(PARAMETERS)} parameter tables.")
    print("stats:", semantic.stats())


if __name__ == "__main__":
    main()
