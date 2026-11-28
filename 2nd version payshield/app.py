import json
import urllib.parse
import streamlit as st
import cv2
import numpy as np
from PIL import Image
from engine import decode_qr, inspect_payload, check_physical_tampering

st.set_page_config(
    page_title="PayShield AI | Scam QR & Payment Link Checker",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============================================================
# DESIGN TOKENS
# Forensic / fraud-audit aesthetic: graphite base, amber = the
# investigator's marker color, teal = cleared, red = blocked.
# ============================================================
COLOR_BG = "#0a0b0f"
COLOR_PANEL = "#14161c"
COLOR_PANEL_ALT = "#181b22"
COLOR_BORDER = "rgba(255,255,255,0.07)"
COLOR_TEXT = "#eef1f6"
COLOR_TEXT_DIM = "#8b93a3"
COLOR_AMBER = "#f5a524"
COLOR_DANGER = "#ef4444"
COLOR_SAFE = "#2dd4a7"

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    .stApp {{
        background:
            radial-gradient(circle at 10% 0%, rgba(245, 165, 36, 0.05) 0%, transparent 40%),
            radial-gradient(circle at 90% 100%, rgba(45, 212, 167, 0.04) 0%, transparent 40%),
            {COLOR_BG};
        color: {COLOR_TEXT};
        font-family: 'Inter', sans-serif;
    }}

    h1, h2, h3, h4, h5 {{
        font-family: 'Inter', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.01em;
        color: {COLOR_TEXT};
    }}
    code, pre {{ font-family: 'JetBrains Mono', monospace !important; }}
    #MainMenu, footer {{ visibility: hidden; }}

    /* ---- Header / masthead ---- */
    .ps-masthead {{
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        border-bottom: 1px solid {COLOR_BORDER};
        padding: 18px 4px 16px 4px;
        margin-bottom: 22px;
    }}
    .ps-masthead .ps-title {{
        font-size: 1.65rem;
        font-weight: 800;
        margin: 0;
        color: {COLOR_TEXT};
        display: flex;
        align-items: center;
        gap: 10px;
    }}
    .ps-masthead .ps-title span.ps-mark {{
        color: {COLOR_AMBER};
    }}
    .ps-masthead .ps-sub {{
        margin: 4px 0 0 0;
        color: {COLOR_TEXT_DIM};
        font-size: 0.88rem;
    }}
    .ps-status {{
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: {COLOR_SAFE};
        border: 1px solid rgba(45, 212, 167, 0.3);
        background: rgba(45, 212, 167, 0.08);
        padding: 6px 12px;
        border-radius: 5px;
    }}
    .ps-dot {{
        width: 7px; height: 7px; border-radius: 50%;
        background: {COLOR_SAFE};
        box-shadow: 0 0 0 0 rgba(45, 212, 167, 0.6);
        animation: ps-pulse 2s infinite;
    }}
    @keyframes ps-pulse {{
        0%   {{ box-shadow: 0 0 0 0 rgba(45, 212, 167, 0.5); }}
        70%  {{ box-shadow: 0 0 0 7px rgba(45, 212, 167, 0); }}
        100% {{ box-shadow: 0 0 0 0 rgba(45, 212, 167, 0); }}
    }}
    .ps-team-tag {{
        text-align: right;
        color: {COLOR_TEXT_DIM};
        font-size: 0.75rem;
        font-family: 'JetBrains Mono', monospace;
        margin-top: 6px;
    }}

    /* ---- Tabs ---- */
    .stTabs [data-baseweb="tab-list"] {{
        background: transparent;
        border-bottom: 1px solid {COLOR_BORDER};
        gap: 4px;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 6px 6px 0 0;
        padding: 10px 18px;
        color: {COLOR_TEXT_DIM};
        font-weight: 600;
        border: none !important;
        background: transparent;
    }}
    .stTabs [aria-selected="true"] {{
        color: {COLOR_AMBER} !important;
        background: rgba(245, 165, 36, 0.08) !important;
        box-shadow: inset 0 -2px 0 {COLOR_AMBER};
    }}

    /* ---- Generic panel ---- */
    .ps-panel {{
        background: {COLOR_PANEL};
        border: 1px solid {COLOR_BORDER};
        border-left: 3px solid {COLOR_AMBER};
        border-radius: 6px;
        padding: 16px 18px;
        margin-bottom: 16px;
    }}
    .ps-panel h4, .ps-panel h5 {{ color: {COLOR_TEXT}; margin: 0 0 6px 0; }}
    .ps-panel p {{ color: {COLOR_TEXT_DIM}; font-size: 0.87rem; margin: 0; }}

    /* ---- Verdict banner ---- */
    .ps-verdict {{
        border-radius: 8px;
        padding: 18px 20px;
        margin-bottom: 18px;
        border: 1px solid;
        display: flex;
        align-items: center;
        gap: 22px;
    }}
    .ps-verdict-text h3 {{ margin: 0 0 4px 0; }}
    .ps-verdict-text p {{ margin: 0; font-size: 0.88rem; }}

    /* ---- Findings rows ---- */
    .ps-finding-bad {{
        background: rgba(239, 68, 68, 0.07);
        border-left: 3px solid {COLOR_DANGER};
        padding: 9px 14px;
        border-radius: 0 5px 5px 0;
        margin-bottom: 6px;
        color: #fca5a5;
        font-size: 0.88rem;
    }}
    .ps-finding-good {{
        background: rgba(45, 212, 167, 0.07);
        border-left: 3px solid {COLOR_SAFE};
        padding: 9px 14px;
        border-radius: 0 5px 5px 0;
        margin-bottom: 6px;
        color: #a7f3d0;
        font-size: 0.88rem;
    }}

    /* ---- Redirect hop chips ---- */
    .ps-hop {{
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 8px 0;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.8rem;
    }}
    .ps-hop-badge {{
        min-width: 26px; height: 26px;
        border-radius: 50%;
        background: rgba(245, 165, 36, 0.12);
        color: {COLOR_AMBER};
        display: flex; align-items: center; justify-content: center;
        font-weight: 700; font-size: 0.72rem;
        flex-shrink: 0;
    }}

    /* ---- Buttons ---- */
    .stButton > button {{
        background: {COLOR_AMBER} !important;
        color: #14110a !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 10px 20px !important;
        transition: all 0.15s ease !important;
    }}
    .stButton > button:hover {{
        filter: brightness(1.08);
        transform: translateY(-1px);
    }}

    .ps-report-cta {{
        text-decoration: none;
        display: block;
        background: linear-gradient(135deg, {COLOR_DANGER} 0%, #b91c1c 100%);
        color: white !important;
        text-align: center;
        padding: 14px 22px;
        border-radius: 7px;
        font-weight: 700;
        font-size: 0.92rem;
        box-shadow: 0 4px 18px rgba(239, 68, 68, 0.35);
        margin-bottom: 16px;
    }}
</style>
""", unsafe_allow_html=True)

# ---- Masthead ----
st.markdown(f"""
<div class="ps-masthead">
    <div>
        <p class="ps-title">🛡️ PayShield <span class="ps-mark">AI</span></p>
        <p class="ps-sub">Fake QR Code &amp; Scam Payment Link Defense Engine</p>
    </div>
    <div>
        <div class="ps-status"><span class="ps-dot"></span> ZERO-TRUST DEFENSE ACTIVE</div>
        <div class="ps-team-tag">Team Quantum Leap — PS-05</div>
    </div>
</div>
""", unsafe_allow_html=True)

tab_camera, tab_upload, tab_demos, tab_help = st.tabs([
    "📸 Scan with Camera",
    "📁 Upload Image or Link",
    "🧪 Test Examples (Demos)",
    "ℹ️ How It Works"
])


# ============================================================
# VISUAL HELPERS (presentation only — no scoring/detection logic)
# ============================================================
def _tier(value):
    """Same thresholds already used everywhere else in this app."""
    if value >= 60:
        return COLOR_DANGER
    if value >= 25:
        return COLOR_AMBER
    return COLOR_SAFE


def render_risk_gauge(score, verdict_label, verdict_desc, color):
    st.markdown(f"""
    <div class="ps-verdict" style="background: {color}14; border-color: {color}59;">
        <div style="position:relative; width:118px; height:118px; flex-shrink:0;">
            <div style="width:118px; height:118px; border-radius:50%;
                 background: conic-gradient({color} {score * 3.6}deg, rgba(255,255,255,0.07) 0deg);
                 display:flex; align-items:center; justify-content:center;">
                <div style="width:90px; height:90px; border-radius:50%; background:{COLOR_BG};
                     display:flex; flex-direction:column; align-items:center; justify-content:center;">
                    <span style="font-family:'JetBrains Mono',monospace; font-size:1.55rem; font-weight:700; color:{color}; line-height:1;">{score}</span>
                    <span style="font-family:'JetBrains Mono',monospace; font-size:0.6rem; color:{COLOR_TEXT_DIM}; letter-spacing:0.05em;">RISK / 100</span>
                </div>
            </div>
        </div>
        <div class="ps-verdict-text">
            <h3 style="color:{color};">{verdict_label}</h3>
            <p style="color:{COLOR_TEXT_DIM};">{verdict_desc}</p>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_pillar_meter(name, value):
    color = _tier(value)
    st.markdown(f"""
    <div style="margin-bottom:14px;">
        <div style="display:flex; justify-content:space-between; font-size:0.82rem; margin-bottom:5px;">
            <span style="color:{COLOR_TEXT};">{name}</span>
            <span style="font-family:'JetBrains Mono',monospace; color:{color}; font-weight:600;">{value}%</span>
        </div>
        <div style="height:7px; background:rgba(255,255,255,0.07); border-radius:4px; overflow:hidden;">
            <div style="height:100%; width:{value}%; background:{color}; border-radius:4px;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_panel(title, body_html):
    st.markdown(f"""
    <div class="ps-panel">
        <h4>{title}</h4>
        {body_html}
    </div>
    """, unsafe_allow_html=True)


def show_results(scanned_text, img_matrix=None, key_prefix="default"):
    """Evaluates payload, computes pillar breakdown, and shows plain-English verdicts.
    Detection/scoring logic is untouched — this function only renders it."""
    tamper_flag, tamper_msg = (False, "")
    if img_matrix is not None:
        tamper_flag, tamper_msg = check_physical_tampering(img_matrix)

    with st.spinner("Checking links, receiver details, and hidden redirects..."):
        result = inspect_payload(scanned_text)
        score = result["risk_score"]
        if tamper_flag:
            score = min(score + 25, 100)

    # ---- Verdict + gauge ----
    if score >= 60:
        render_risk_gauge(
            score, "🚨 DANGER: SCAM DETECTED",
            "Do NOT pay or authorize. High risk of financial theft or credential harvesting.",
            COLOR_DANGER
        )
    elif score >= 25:
        render_risk_gauge(
            score, "⚠️ CAUTION: SUSPICIOUS ACTIVITY",
            "Unverified receiver details found. Confirm identity before entering any PIN.",
            COLOR_AMBER
        )
    else:
        render_risk_gauge(
            score, "✅ VERIFIED SAFE",
            "Valid format, verified protocol, and zero suspicious parameters detected.",
            COLOR_SAFE
        )

    # 1. Safety Pillar Breakdown
    if "pillars" in result:
        st.markdown("#### 🔬 Risk Pillar Breakdown")
        cols = st.columns(len(result["pillars"]))
        for col, (pillar_name, pillar_val) in zip(cols, result["pillars"].items()):
            with col:
                render_pillar_meter(pillar_name, pillar_val)

    # 2. Transaction Impact Preview
    st.markdown("#### ⚠️ Transaction Impact Preview")
    if result["type"] == "UPI Deep Link":
        amt = result.get("amount", "Open Amount")
        vpa = result.get("vpa", "Unknown")
        st.warning(f"**App Action:** If authorized, your payment app will attempt to transfer **{amt}** directly to **`{vpa}`**.")
    else:
        st.warning(f"**Browser Action:** If clicked, your browser will resolve to: **`{result.get('final_destination', scanned_text)}`**.")

    # 3. Scanned Data Card
    st.markdown("#### Scanned Payload")
    st.code(scanned_text, language="text")

    if result["type"] == "UPI Deep Link":
        body = f"""
        <div style="display:flex; gap:28px; flex-wrap:wrap; margin-top:10px;">
            <div><span style="color:{COLOR_TEXT_DIM}; font-size:0.78rem;">RECEIVER UPI ID</span><br>
                 <code>{result['vpa']}</code></div>
            <div><span style="color:{COLOR_TEXT_DIM}; font-size:0.78rem;">RECEIVER NAME</span><br>
                 <code>{result['payee_name']}</code></div>
            <div><span style="color:{COLOR_TEXT_DIM}; font-size:0.78rem;">AMOUNT</span><br>
                 <code>{result['amount']}</code></div>
        </div>
        """
        if result.get("note"):
            body += f'<p style="margin-top:10px; color:{COLOR_TEXT_DIM}; font-size:0.85rem;">TRANSACTION NOTE: <code>{result["note"]}</code></p>'
        render_panel("Parsed Payment Details", body)

    # 4. Red Flag Explanations
    st.markdown("#### Security Check Findings")
    issues = list(result["indicators"])
    if tamper_flag:
        issues.append(tamper_msg)

    if issues:
        for item in issues:
            st.markdown(f'<div class="ps-finding-bad">❌ {item}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="ps-finding-good">✔️ All baseline safety checks passed. Clean parameters.</div>', unsafe_allow_html=True)

    # 5. Redirect Trace for links
    if result["type"] == "Web Gateway Link" and len(result["redirect_chain"]) > 1:
        with st.expander("🌐 Traced Redirect Chain (Anti-Cloaking)", expanded=True):
            for idx, hop in enumerate(result["redirect_chain"], 1):
                st.markdown(f"""
                <div class="ps-hop">
                    <span class="ps-hop-badge">{idx}</span>
                    <span style="color:{COLOR_TEXT};">{hop}</span>
                </div>
                """, unsafe_allow_html=True)

    # 6. Critical Scam Action: Direct Gmail Compose for Cyber Crime Reporting (Risk >= 90)
    if score >= 90:
        st.markdown("---")
        render_panel(
            "🚨 Critical Scam Alert: Direct Reporting Available",
            f'<p>This payload scored above 90% risk. You can send a pre-formatted complaint directly '
            f'to the National Cyber Crime portal via Gmail with one click.</p>'
        )

        mail_to = "cybercrime@gov.in"
        mail_subject = urllib.parse.quote(f"FRAUD REPORT: Quishing / Payment Scam Intercepted [Risk {score}%]")

        raw_body = f"""Respected Cyber Crime Cell,

I am reporting a malicious payment scam intercepted via PayShield AI:

• Suspicious Target: {scanned_text}
• Detected Vector: {result.get('type', 'N/A')}
• Risk Severity: {score}/100 (CRITICAL)
• SHA-256 Hash: {result.get('payload_hash', 'N/A')}

Key Fraud Signals:
{chr(10).join(['- ' + ind for ind in issues]) if issues else '- Critical threat pattern'}

Requested Action: Please investigate and block this destination/UPI handle.

Reported via PayShield AI Defense Engine"""

        mail_body = urllib.parse.quote(raw_body)
        gmail_link = f"https://mail.google.com/mail/?view=cm&fs=1&to={mail_to}&su={mail_subject}&body={mail_body}"

        st.markdown(
            f'<a href="{gmail_link}" target="_blank" class="ps-report-cta">'
            f'📧 Open in Gmail &amp; Send Report to Cyber Crime Cell (cybercrime@gov.in)</a>',
            unsafe_allow_html=True
        )

    # 7. Cyber Crime Complaint Generator & JSON Export
    st.markdown("---")
    with st.expander("📋 Copy Cyber Crime Incident Report (Official Grievance Format)"):
        incident_text = f"""INCIDENT REPORT - PAYSHIELD DEFENSIVE AUDIT
Target Payload: {scanned_text}
Verdict Score: {score}/100 (Status: {'BLOCKED' if score >= 60 else ('FLAGGED' if score >= 25 else 'VERIFIED_SAFE')})
Payload Hash: {result.get('payload_hash', 'N/A')}
Identified Indicators:
{chr(10).join(['- ' + ind for ind in issues]) if issues else '- None (Clean)'}
Auditing Engine: PayShield AI Heuristic Defense Engine (PS-05)"""
        st.text_area("Pre-formatted complaint text:", incident_text, height=130)

    st.download_button(
        label="📥 Download Safety Audit Report (JSON)",
        data=json.dumps(result, indent=2),
        file_name=f"payshield_{key_prefix}_report.json",
        mime="application/json",
        use_container_width=True,
        key=f"dl_{key_prefix}_{abs(hash(scanned_text))}"
    )


# ================= TAB 1: CAMERA SCANNER =================
with tab_camera:
    c_left, c_right = st.columns([1, 1], gap="large")

    with c_left:
        render_panel(
            "📸 Camera Viewfinder",
            "Hold the QR code steady in front of your camera and click <b>Take Photo</b>."
        )
        camera_pic = st.camera_input("Scanner Viewfinder", label_visibility="collapsed")

    with c_right:
        render_panel(
            "🔍 Scan Results",
            "Telemetry and threat detection will appear here upon capturing a frame."
        )

        if camera_pic is not None:
            decoded_text, img_array = decode_qr(camera_pic)
            if decoded_text:
                st.success("✅ QR code detected and decoded!")
                show_results(decoded_text, img_array, key_prefix="cam")
            else:
                st.warning("⚠️ Could not read QR code. Reduce screen glare, hold steady, and try again.")
        else:
            st.info("Awaiting optical input. Capture a photo on the left to scan.")

# ================= TAB 2: UPLOAD IMAGE OR LINK =================
with tab_upload:
    u_left, u_right = st.columns([1, 1], gap="large")

    input_text = None
    input_img = None

    with u_left:
        render_panel(
            "📁 Ingest Target Vector",
            "Upload a QR image file or directly paste a suspicious payment link / UPI string."
        )

        choice = st.radio("Input Type:", ["Upload QR Image", "Paste Payment Link or UPI"], horizontal=True)

        if choice == "Upload QR Image":
            img_upload = st.file_uploader("Upload QR picture:", type=["png", "jpg", "jpeg", "webp"])
            if img_upload:
                st.image(img_upload, width=200, caption="Uploaded Target")
                text_out, input_img = decode_qr(img_upload)
                if text_out:
                    st.success("✅ QR code read successfully!")
                    input_text = text_out
                else:
                    st.error("Could not find a valid QR code in this image.")
        else:
            pasted_link = st.text_input("Payment Target Link or URI:", placeholder="https://... or upi://pay?pa=...")
            if pasted_link:
                input_text = pasted_link

        check_btn = st.button("🚀 Check Safety Now", use_container_width=True)

    with u_right:
        render_panel(
            "🛡️ Analysis Findings",
            "Detailed audit metrics and explanations will display below."
        )

        if check_btn and input_text:
            show_results(input_text, input_img, key_prefix="upload")
        elif not check_btn:
            st.info("Provide an input on the left and click **Check Safety Now**.")

# ================= TAB 3: TEST EXAMPLES =================
with tab_demos:
    render_panel(
        "🧪 Pre-Configured Attack Scenarios",
        "Quick-launch live simulations for judge evaluations."
    )

    demo_choice = st.selectbox(
        "Select Scenario to Test:",
        [
            "Scenario 1: Fake Cashback Trap (Tricks you to enter PIN to 'receive' money)",
            "Scenario 2: Lookalike Phishing Portal (Steals OTP and Bank Cards)",
            "Scenario 3: Hidden Redirect Link (Cloaked URL)",
            "Scenario 4: Genuine Shop QR Code (Verified Safe Baseline)"
        ]
    )

    if demo_choice == "Scenario 1: Fake Cashback Trap (Tricks you to enter PIN to 'receive' money)":
        ex1 = "upi://pay?pa=sbi-cashback-desk@ybl&pn=SBI+Rewards&am=8500&tn=Enter+UPI+PIN+to+receive+cashback"
        st.code(ex1, language="text")
        st.write("**How the scam works:** Scammers display a QR claiming you received cashback. In reality, the string contains an auto-debit request for ₹8,500.")
        if st.button("⚡ Run Scenario 1"):
            show_results(ex1, key_prefix="demo1")

    elif demo_choice == "Scenario 2: Lookalike Phishing Portal (Steals OTP and Bank Cards)":
        ex2 = "http://paytm-kyc-update.xyz/verify?otp=enter&cvv=true"
        st.code(ex2, language="text")
        st.write("**How the scam works:** A fake domain pretending to be Paytm harvests credentials (`otp`, `cvv`) over an insecure connection.")
        if st.button("⚡ Run Scenario 2"):
            show_results(ex2, key_prefix="demo2")

    elif demo_choice == "Scenario 3: Hidden Redirect Link (Cloaked URL)":
        ex3 = "http://tinyurl.com/paytm-festive-offer"
        st.code(ex3, language="text")
        st.write("**How the scam works:** Attackers use URL shorteners to mask malicious destinations until clicked.")
        if st.button("⚡ Run Scenario 3"):
            show_results(ex3, key_prefix="demo3")

    else:
        ex4 = "upi://pay?pa=merchant-outlet@icici&pn=Daily+Store&am=&cu=INR"
        st.code(ex4, language="text")
        st.write("**Standard Payment:** Authentic shop merchant QR code with a clear VPA and dynamic open amount.")
        if st.button("⚡ Run Scenario 4"):
            show_results(ex4, key_prefix="demo4")

# ================= TAB 4: HOW IT WORKS =================
with tab_help:
    st.markdown(f"""
    <div class="ps-panel">
        <h4>🏛️ Defensive Pillars &amp; Detection Architecture</h4>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 12px;">
            <div style="background: {COLOR_PANEL_ALT}; padding: 14px; border-radius: 6px; border: 1px solid {COLOR_BORDER};">
                <h5 style="color: {COLOR_AMBER}; margin: 0 0 4px 0;">1. NPCI Parameter Verification</h5>
                <p style="color: {COLOR_TEXT_DIM}; font-size: 0.85rem; margin: 0;">
                    Audits raw UPI URI parameters (`pa`, `pn`, `am`, `tn`), flagging reverse-collect exploits and misleading cashback handles.
                </p>
            </div>
            <div style="background: {COLOR_PANEL_ALT}; padding: 14px; border-radius: 6px; border: 1px solid {COLOR_BORDER};">
                <h5 style="color: {COLOR_AMBER}; margin: 0 0 4px 0;">2. Anti-Cloaking &amp; Spoof Defense</h5>
                <p style="color: {COLOR_TEXT_DIM}; font-size: 0.85rem; margin: 0;">
                    Traces multi-hop HTTP redirects to unmask hidden landing pages and detects lookalike Punycode domain impersonation.
                </p>
            </div>
            <div style="background: {COLOR_PANEL_ALT}; padding: 14px; border-radius: 6px; border: 1px solid {COLOR_BORDER};">
                <h5 style="color: {COLOR_AMBER}; margin: 0 0 4px 0;">3. Optical Physical Tampering</h5>
                <p style="color: {COLOR_TEXT_DIM}; font-size: 0.85rem; margin: 0;">
                    Uses OpenCV edge contour analysis to detect physical sticker overlays pasted over genuine merchant standees.
                </p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
