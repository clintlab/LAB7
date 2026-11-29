# -*- coding: utf-8 -*-
import sys
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st

# ==========================================
# 1. PAGE CONFIGURATION & SCADA DARK THEME
# ==========================================
st.set_page_config(
    page_title="SLD ENGINE | Instrument Transformers (CT & PT)",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .stApp {
        background-color: #0b1d28;
        color: #e0f2fe;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    }
    .scada-header {
        background: linear-gradient(90deg, #0f2a3a 0%, #163a50 100%);
        padding: 12px 25px;
        border-radius: 6px;
        border-bottom: 2px solid #00d2ff;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
    }
    .scada-title {
        color: #ffffff;
        font-size: 22px;
        font-weight: 700;
        letter-spacing: 1px;
    }
    .scada-badge {
        background-color: #122b3d;
        border: 1px solid #00d2ff;
        color: #00d2ff;
        padding: 4px 12px;
        border-radius: 4px;
        font-weight: 600;
        font-size: 13px;
        margin-left: 6px;
    }
    .scada-card {
        background-color: #122b3d;
        border: 1px solid #1f4860;
        border-radius: 8px;
        padding: 18px;
        margin-bottom: 15px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    }
    .scada-card-header {
        color: #00d2ff;
        font-size: 15px;
        font-weight: 700;
        border-bottom: 1px solid #1f4860;
        padding-bottom: 8px;
        margin-bottom: 12px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .telemetry-box {
        background-color: #091722;
        border: 1px solid #00d2ff;
        border-radius: 4px;
        padding: 10px;
        text-align: center;
        margin-bottom: 8px;
    }
    .telemetry-label {
        color: #94a3b8;
        font-size: 11px;
        text-transform: uppercase;
    }
    .telemetry-value {
        color: #38bdf8;
        font-size: 20px;
        font-weight: 700;
        font-family: 'Courier New', Courier, monospace;
    }
    .alarm-dot {
        height: 11px;
        width: 11px;
        border-radius: 50%;
        display: inline-block;
        margin-right: 8px;
    }
    .dot-green { background-color: #22c55e; box-shadow: 0 0 8px #22c55e; }
    .dot-red { background-color: #ef4444; box-shadow: 0 0 8px #ef4444; }
    .dot-yellow { background-color: #eab308; box-shadow: 0 0 8px #eab308; }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. CORE INSTRUMENT TRANSFORMER FUNCTIONS
# ==========================================

def ct_secondary_current(I_primary, ct_ratio):
    """
    Procedure 1: Computes ideal CT secondary current.
    ct_ratio: e.g., 400 / 5 = 80
    """
    return I_primary / ct_ratio


def pt_secondary_voltage(V_primary, pt_ratio):
    """
    Procedure 1: Computes ideal PT secondary voltage.
    pt_ratio: e.g., 7200 / 120 = 60
    """
    return V_primary / pt_ratio


def burden_check(rated_burden_VA, actual_burden_VA):
    """
    Procedure 2: Checks if connected burden is within rated VA.
    Returns (ok: bool, loading_percentage: float).
    """
    ok = actual_burden_VA <= rated_burden_VA
    pct = (actual_burden_VA / rated_burden_VA) * 100.0 if rated_burden_VA > 0 else np.inf
    return ok, pct


def compute_ct_rcf(I_sec_ideal, I_sec_rated, burden_pct, base_exciting_pct=0.35):
    """
    Objective 2: Computes Ratio Correction Factor (RCF = True Ratio / Marked Ratio)
    and % Ratio Error based on magnetizing exciting current growth with burden.
    """
    if I_sec_ideal <= 0:
        return 1.000, 0.00
    # Exciting current fraction scales nonlinearly when burden exceeds 100% rated VA
    overload_factor = (burden_pct / 100.0) ** 1.35
    exciting_loss_frac = (base_exciting_pct / 100.0) * overload_factor
    I_sec_actual = I_sec_ideal * (1.0 - exciting_loss_frac)
    rcf = I_sec_ideal / I_sec_actual
    ratio_error_pct = ((I_sec_actual - I_sec_ideal) / I_sec_ideal) * 100.0
    return rcf, ratio_error_pct


# ==========================================
# 3. SIDEBAR CONTROLS (CT, PT & BURDEN INPUTS)
# ==========================================

st.sidebar.header("🎛️ CT & PT Ratio Settings")
Ip_rated = st.sidebar.number_input("CT Rated Primary Current (A)", min_value=50, max_value=5000, value=400, step=50)
Is_rated = st.sidebar.selectbox("CT Rated Secondary Current (A)", [5, 1], index=0)
ct_ratio = Ip_rated / Is_rated

Vp_rated = st.sidebar.number_input("PT Rated Primary Voltage (V)", min_value=480, max_value=69000, value=7200, step=200)
Vs_rated = st.sidebar.selectbox("PT Rated Secondary Voltage (V)", [120, 110], index=0)
pt_ratio = Vp_rated / Vs_rated

st.sidebar.markdown("---")
st.sidebar.header("⚡ Operating & Fault Conditions")
I_primary_op = st.sidebar.slider("Operating Primary Current Ip (A)", min_value=0, max_value=int(Ip_rated * 2.5), value=400, step=25)
V_primary_op = st.sidebar.slider("Operating Primary Voltage Vp (V)", min_value=int(Vp_rated * 0.8), max_value=int(Vp_rated * 1.2), value=7200, step=100)

st.sidebar.markdown("---")
st.sidebar.header("🔌 Burden & Open-Circuit Hazard")
rated_burden_VA = st.sidebar.number_input("CT Rated Burden (VA)", min_value=2.5, max_value=100.0, value=15.0, step=2.5)
Z_burden_ohm = st.sidebar.slider("CT Connected Burden Z_burden (Ω)", min_value=0.05, max_value=2.00, value=0.50, step=0.05)
pt_rated_VA = st.sidebar.number_input("PT Rated Burden (VA)", min_value=10.0, max_value=200.0, value=50.0, step=10.0)
pt_actual_VA = st.sidebar.slider("PT Connected Burden (VA)", min_value=5.0, max_value=100.0, value=15.0, step=5.0)
Z_open_ohm = st.sidebar.number_input("Assumed Open-CT Impedance (Ω)", min_value=1000, max_value=20000, value=5000, step=500)

# ==========================================
# 4. CORE CALCULATIONS (PROCEDURES 1 - 4)
# ==========================================

Is_op = ct_secondary_current(I_primary_op, ct_ratio)
Vs_op = pt_secondary_voltage(V_primary_op, pt_ratio)

# Burden evaluated at rated secondary current (standard rating check) & operating current
actual_burden_rated_VA = (Is_rated ** 2) * Z_burden_ohm
actual_burden_op_VA = (Is_op ** 2) * Z_burden_ohm
ct_burden_ok, ct_burden_pct = burden_check(rated_burden_VA, actual_burden_rated_VA)
pt_burden_ok, pt_burden_pct = burden_check(pt_rated_VA, pt_actual_VA)

# Objective 2: Ratio Correction Factor (RCF)
rcf_op, ratio_err_op = compute_ct_rcf(Is_op, Is_rated, ct_burden_pct)

# Procedure 4: Open-CT Secondary Hazard at Rated Secondary Current (and Operating Current)
V_open_rated = Is_rated * Z_open_ohm
V_open_op = Is_op * Z_open_ohm

# ==========================================
# 5. TOP SCADA HEADER BAR
# ==========================================

st.markdown(f"""
<div class="scada-header">
    <div class="scada-title">⚡ SLD ENGINE | Instrument Transformers (CT & PT) Simulation</div>
    <div>
        <span class="scada-badge">IEC 61869</span>
        <span class="scada-badge">CT: {Ip_rated}:{Is_rated} A ({ct_ratio:.0f}:1)</span>
        <span class="scada-badge">PT: {Vp_rated}:{Vs_rated} V ({pt_ratio:.0f}:1)</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# 6. TOP 4 TELEMETRY DISPLAY BOXES
# ==========================================

t1, t2, t3, t4 = st.columns(4)

with t1:
    is_color = "#f97316" if Is_op > Is_rated else "#22c55e"
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">CT Secondary Current (Ip = {I_primary_op} A)</div>
        <div class="telemetry-value" style="color: {is_color};">{Is_op:.2f} A</div>
    </div>
    """, unsafe_allow_html=True)

with t2:
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">PT Secondary Voltage (Vp = {V_primary_op} V)</div>
        <div class="telemetry-value" style="color: #00d2ff;">{Vs_op:.2f} V</div>
    </div>
    """, unsafe_allow_html=True)

with t3:
    b_color = "#22c55e" if ct_burden_ok else "#ef4444"
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">CT Rated Burden / RCF</div>
        <div class="telemetry-value" style="color: {b_color};">{ct_burden_pct:.1f}% / {rcf_op:.4f}</div>
    </div>
    """, unsafe_allow_html=True)

with t4:
    st.markdown(f"""
    <div class="telemetry-box">
        <div class="telemetry-label">Open-CT Hazard (At Rated {Is_rated}A)</div>
        <div class="telemetry-value" style="color: #ef4444;">{V_open_rated:,.0f} V</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ==========================================
# 7. MAIN DASHBOARD GRID
# ==========================================

main_left, main_right = st.columns([1.35, 1])

with main_left:
    # Dual SCADA Plot: CT Secondary Response & Open-Circuit Hazard Curve
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">📈 CT Linearity, Burden Loading & Open-Secondary Hazard Curve</div>', unsafe_allow_html=True)

    Ip_range = np.linspace(0, max(Ip_rated * 2.2, I_primary_op * 1.1), 200)
    Is_range = [ct_secondary_current(ip, ct_ratio) for ip in Ip_range]
    Vopen_range_kV = [(ct_secondary_current(ip, ct_ratio) * Z_open_ohm) / 1000.0 for ip in Ip_range]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.2))
    fig.patch.set_facecolor('#122b3d')

    # Subplot 1: CT Secondary Current vs Primary Current
    ax1.set_facecolor('#091722')
    ax1.plot(Ip_range, Is_range, color="#00d2ff", linewidth=2.5, label=f"CT Ratio ({Ip_rated}:{Is_rated})")
    ax1.axhline(y=Is_rated, color="#eab308", linestyle="--", linewidth=1.2, label=f"Rated Is ({Is_rated} A)")
    ax1.scatter([I_primary_op], [Is_op], color="#22c55e", zorder=5, s=70, label=f"Op Point ({Is_op:.2f} A)")
    ax1.set_title("CT Secondary Current Response", color="#e0f2fe", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Primary Current Ip (A)", color="#e0f2fe", fontsize=9)
    ax1.set_ylabel("Secondary Current Is (A)", color="#e0f2fe", fontsize=9)
    ax1.tick_params(colors="#94a3b8", labelsize=8)
    ax1.grid(True, linestyle=":", color="#1f4860", alpha=0.8)
    ax1.legend(facecolor="#122b3d", edgecolor="#00d2ff", labelcolor="#e0f2fe", fontsize=7.5)

    # Subplot 2: Open-Secondary Voltage Hazard vs Primary Current
    ax2.set_facecolor('#091722')
    ax2.plot(Ip_range, Vopen_range_kV, color="#ef4444", linewidth=2.5, label=f"Z_open = {Z_open_ohm} Ω")
    ax2.scatter([Ip_rated], [V_open_rated / 1000.0], color="#eab308", zorder=5, s=70, label=f"Rated Hazard ({V_open_rated/1000:.1f} kV)")
    ax2.set_title("Open-CT Secondary Voltage Hazard", color="#e0f2fe", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Primary Current Ip (A)", color="#e0f2fe", fontsize=9)
    ax2.set_ylabel("Open Terminal Voltage (kV)", color="#e0f2fe", fontsize=9)
    ax2.tick_params(colors="#94a3b8", labelsize=8)
    ax2.grid(True, linestyle=":", color="#1f4860", alpha=0.8)
    ax2.legend(facecolor="#122b3d", edgecolor="#ef4444", labelcolor="#e0f2fe", fontsize=7.5)

    plt.tight_layout()
    st.pyplot(fig)
    st.markdown('</div>', unsafe_allow_html=True)

    # Expected Results Tables (CT & PT across Normal and Fault Values)
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">📊 Expected Results: CT & PT Normal vs. Fault Readings</div>', unsafe_allow_html=True)

    col_tab1, col_tab2 = st.columns(2)

    with col_tab1:
        st.markdown("**Current Transformer (CT) Table**")
        ct_scenarios = [100, 250, 400, 800]
        if I_primary_op not in ct_scenarios:
            ct_scenarios.append(I_primary_op)
            ct_scenarios.sort()

        ct_rows = []
        for ip in ct_scenarios:
            is_val = ct_secondary_current(ip, ct_ratio)
            va_val = (is_val ** 2) * Z_burden_ohm
            rcf_val, _ = compute_ct_rcf(is_val, Is_rated, ct_burden_pct)
            cond = "Fault / Overcurrent" if ip > Ip_rated else ("Rated Full Load" if ip == Ip_rated else "Normal Load")
            ct_rows.append({
                "Condition": cond,
                "Ip (A)": f"{ip} A",
                "Is (A)": f"{is_val:.2f} A",
                "Burden (VA)": f"{va_val:.2f} VA",
                "RCF": f"{rcf_val:.4f}"
            })
        st.table(ct_rows)

    with col_tab2:
        st.markdown("**Potential Transformer (PT) Table**")
        pt_scenarios = [6800, 7200, 7600]
        if V_primary_op not in pt_scenarios:
            pt_scenarios.append(V_primary_op)
            pt_scenarios.sort()

        pt_rows = []
        for vp in pt_scenarios:
            vs_val = pt_secondary_voltage(vp, pt_ratio)
            dev_pct = ((vp - Vp_rated) / Vp_rated) * 100.0
            cond = "Undervoltage" if vp < Vp_rated else ("Overvoltage" if vp > Vp_rated else "Nominal")
            pt_rows.append({
                "Condition": cond,
                "Vp (V)": f"{vp:,} V",
                "Vs (V)": f"{vs_val:.2f} V",
                "Deviation": f"{dev_pct:+.1f}%"
            })
        st.table(pt_rows)

    st.markdown('</div>', unsafe_allow_html=True)

with main_right:
    # Safety & Burden Interlock Monitor
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">🚨 Burden & Safety Interlock Status</div>', unsafe_allow_html=True)

    fault_active = I_primary_op > Ip_rated

    st.markdown(f'<div><span class="alarm-dot {"dot-green" if ct_burden_ok else "dot-red"}"></span><strong>CT Rated Burden Check ({actual_burden_rated_VA:.2f} / {rated_burden_VA:.1f} VA):</strong> {"🟢 OK (" + f"{ct_burden_pct:.1f}%)" if ct_burden_ok else "🔴 OVERLOADED (" + f"{ct_burden_pct:.1f}%)"}</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="margin-top: 8px;"><span class="alarm-dot {"dot-green" if pt_burden_ok else "dot-red"}"></span><strong>PT Burden Check ({pt_actual_VA:.1f} / {pt_rated_VA:.1f} VA):</strong> {"🟢 OK (" + f"{pt_burden_pct:.1f}%)" if pt_burden_ok else "🔴 OVERLOADED (" + f"{pt_burden_pct:.1f}%)"}</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="margin-top: 8px;"><span class="alarm-dot {"dot-yellow" if fault_active else "dot-green"}"></span><strong>Primary Feeder Current Status:</strong> {"🟡 OVERCURRENT / FAULT (" + f"{I_primary_op} A)" if fault_active else "🟢 NORMAL LOAD (" + f"{I_primary_op} A)"}</div>', unsafe_allow_html=True)
    st.markdown(f'<div style="margin-top: 8px;"><span class="alarm-dot dot-red"></span><strong>Open-CT Secondary Interlock:</strong> ⚠️ MUST REMAIN SHORTED (Open V = <strong>{V_open_rated:,.0f} V</strong>)</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Guide Questions & Community Impact Card
    st.markdown('<div class="scada-card">', unsafe_allow_html=True)
    st.markdown('<div class="scada-card-header">📝 Lab Report & Guide Questions (Q6 – Q8)</div>', unsafe_allow_html=True)

    st.markdown(f"""
    **6. Why CT Must Be Shorted vs. PT Never Shorted:**
    * **CT (Never Open):** Primary current is dictated by the load, not the CT. Opening the secondary removes the opposing secondary MMF, forcing all primary ampere-turns to magnetize the core into deep saturation. This induces lethal peak voltages (**~{V_open_rated:,.0f} V** estimated at {Is_rated} A / {Z_open_ohm} Ω) and severe core overheating.
    * **PT (Never Shorted):** A PT acts like a conventional parallel voltage transformer connected across a stiff bus. Shorting its secondary draws massive short-circuit current limited only by its low leakage impedance, destroying the windings and blowing primary fuses.

    **7. Burden Overload & Consumer Billing Fairness:**
    * Exceeding the rated burden (**{rated_burden_VA:.1f} VA**) increases secondary terminal voltage ($V_s = I_s Z_b$), requiring higher core flux and exciting current ($I_e$). This reduces actual secondary current ($RCF = {rcf_op:.4f}$, error $= {ratio_err_op:+.2f}\\%$), causing revenue meters to under-register energy or fail IEC 61869 accuracy limits, distorting billing fairness and utility loss accounting.

    **8. Safety Monitoring & Equitable Energy Access:**
    * CTs and PTs step down hazardous kV/kA feeder levels to safe **120 V / 5 A** signals for substation relays and meters. During typhoons or grid disturbances, they enable rapid fault isolation for disaster response while ensuring accurate, transparent feeder monitoring across underserved barangays.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 8. LAUNCHER FIX
# ==========================================
if __name__ == "__main__":
    from streamlit.web import cli as stcli
    if not st.runtime.exists():
        sys.argv = ["streamlit", "run", __file__]
        sys.exit(stcli.main())