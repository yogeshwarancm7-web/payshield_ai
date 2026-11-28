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

# Clean, Modern Cybersecurity Dark Theme
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

    .stApp {
        background: radial-gradient(circle at 15% 20%, rgba(14, 165, 233, 0.08) 0%, transparent 45%),
                    radial-gradient(circle at 85% 80%, rgba(99, 102, 241, 0.08) 0%, transparent 45%),
                    #0b0f19;
        color: #f1f5f9;
        font-family: 'Inter', sans-serif;
    }

    h1, h2, h3, h4, h5 {
        font-family: 'Inter', sans-serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.01em;
    }
    code, pre {
        font-family: 'JetBrains Mono', monospace !important;
    }

    .top-banner {
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.95) 0%, rgba(30, 41, 59, 0.7) 100%);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 14px;
        padding: 22px 26px;
        margin-bottom: 22px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
    }

    .badge-online {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.15);
        border: 1px solid rgba(16, 185, 129, 0.4);
        color: #34d399;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
    }

    .stTabs [data-baseweb="tab-list"] {
        background: rgba(15, 23, 42, 0.8);
        padding: 6px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 10px 18px;
        color: #94a3b8;
        font-weight: 600;
        border: none !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%) !important;
        color: #ffffff !important;
    }

    .info-card {
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 16px;
    }

    .stButton > button {
        background: linear-gradient(135deg, #0ea5e9 0%, #2563eb 100%) !important;
        color: #ffffff !important;
        font-weight: 600 !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 10px 20px !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 16px rgba(14, 165, 233, 0.4) !important;
    }
</style>
""", unsafe_allow_html=True)

# Top Bar
st.markdown("""
<div class="top-banner">
    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: gap: 10px;">
        <div>
            <h1 style="margin: 0; font-size: 1.9rem; color: #f8fafc;">🛡️ PayShield <span style="color: #38bdf8;">AI</span></h1>
            <p style="margin: 4px 0 0 0; color: #94a3b8; font-size: 0.92rem;">
                Fake QR Code & Scam Payment Link Defense Engine
            </p>
        </div>
        <div>
            <span class="badge-online">● ZERO-TRUST DEFENSE ACTIVE</span>
            <div style="color: #64748b; font-size: 0.8rem; margin-top: 5px; text-align: right;">
                Team Quantum Leap | PS-05
            </div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

tab_camera, tab_upload, tab_demos, tab_help = st.tabs([
    "📸 Scan with Camera", 
    "📁 Upload Image or Link", 
    "🧪 Test Examples (Demos)", 
    "ℹ️ How It Works"
])

def show_results(scanned_text, img_matrix=None, key_prefix="default"):
    """Evaluates payload, computes pillar breakdown, and shows plain-English verdicts."""
    tamper_flag, tamper_msg = (False, "")
    if img_matrix is not None:
        tamper_flag, tamper_msg = check_physical_tampering(img_matrix)

    with st.spinner("Checking links, receiver details, and hidden redirects..."):
        result = inspect_payload(scanned_text)
        score = result["risk_score"]
        if tamper_flag:
            score = min(score + 25, 100)

    # Risk Classification Visualizer
    if score >= 60:
        st.markdown(f"""
        <div style="background: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 10px; padding: 16px; margin-bottom: 16px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h3 style="color: #f87171; margin: 0;">🚨 DANGER: SCAM DETECTED</h3>
                <span style="font-family: 'JetBrains Mono'; font-size: 1.4rem; font-weight: 700; color: #ef4444;">Score: {score}/100</span>
            </div>
            <p style="margin: 6px 0 0 0; color: #fca5a5; font-size: 0.92rem;">
                <b>Warning:</b> Do NOT pay or authorize. High risk of financial theft or credential harvesting.
            </p>
        </div>
        """, unsafe_allow_html=True)
    elif score >= 25:
        st.markdown(f"""
        <div style="background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.35); border-radius: 10px; padding: 16px; margin-bottom: 16px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h3 style="color: #fbbf24; margin: 0;">⚠️ CAUTION: SUSPICIOUS ACTIVITY</h3>
                <span style="font-family: 'JetBrains Mono'; font-size: 1.4rem; font-weight: 700; color: #f59e0b;">Score: {score}/100</span>
            </div>
            <p style="margin: 6px 0 0 0; color: #fde68a; font-size: 0.92rem;">
                <b>Verify Payee:</b> Unverified receiver details found. Confirm identity before entering any PIN.
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="background: rgba(16, 185, 129, 0.12); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 10px; padding: 16px; margin-bottom: 16px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h3 style="color: #34d399; margin: 0;">✅ VERIFIED SAFE</h3>
                <span style="font-family: 'JetBrains Mono'; font-size: 1.4rem; font-weight: 700; color: #10b981;">Score: {score}/100</span>
            </div>
            <p style="margin: 6px 0 0 0; color: #a7f3d0; font-size: 0.92rem;">
                <b>All Clear:</b> Valid format, verified protocol, and zero suspicious parameters detected.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.progress(score / 100)

    # 1. Safety Pillar Breakdown
    if "pillars" in result:
        st.markdown("#### 🔬 Risk Pillar Breakdown")
        cols = st.columns(len(result["pillars"]))
        for col, (pillar_name, pillar_val) in zip(cols, result["pillars"].items()):
            badge = "🟢" if pillar_val < 30 else ("🟡" if pillar_val < 60 else "🔴")
            with col:
                st.metric(label=f"{badge} {pillar_name}", value=f"{pillar_val}% Risk")
                st.progress(pillar_val / 100)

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
        st.markdown("""
        <div class="info-card">
            <h5 style="margin: 0 0 10px 0; color: #38bdf8;">Parsed Payment Details</h5>
        """, unsafe_allow_html=True)
        u1, u2, u3 = st.columns(3)
        u1.write(f"**Receiver UPI ID:** `{result['vpa']}`")
        u2.write(f"**Receiver Name:** `{result['payee_name']}`")
        u3.write(f"**Amount:** `{result['amount']}`")
        if result.get("note"):
            st.write(f"**Transaction Note:** `{result['note']}`")
        st.markdown("</div>", unsafe_allow_html=True)

    # 4. Red Flag Explanations
    st.markdown("#### Security Check Findings")
    issues = list(result["indicators"])
    if tamper_flag:
        issues.append(tamper_msg)

    if issues:
        for item in issues:
            st.markdown(f"""
            <div style="background: rgba(239, 68, 68, 0.08); border-left: 3px solid #ef4444; padding: 10px 14px; border-radius: 0 6px 6px 0; margin-bottom: 6px;">
                <span style="color: #f87171;">❌ {item}</span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="background: rgba(16, 185, 129, 0.08); border-left: 3px solid #10b981; padding: 10px 14px; border-radius: 0 6px 6px 0; margin-bottom: 6px;">
            <span style="color: #34d399;">✔️ All baseline safety checks passed. Clean parameters.</span>
        </div>
        """, unsafe_allow_html=True)

    # 5. Redirect Trace for links
    if result["type"] == "Web Gateway Link" and len(result["redirect_chain"]) > 1:
        with st.expander("🌐 Traced Redirect Chain (Anti-Cloaking)", expanded=True):
            for idx, hop in enumerate(result["redirect_chain"], 1):
                st.write(f"**Step {idx}:** `{hop}`")

    # 6. Critical Scam Action: Direct Gmail Compose for Cyber Crime Reporting (Risk >= 90)
    if score >= 90:
        st.markdown("---")
        st.markdown("""
        <div style="background: rgba(239, 68, 68, 0.15); border: 2px solid #ef4444; border-radius: 12px; padding: 16px; margin-bottom: 16px;">
            <h4 style="color: #f87171; margin: 0 0 6px 0;">🚨 Critical Scam Alert: Direct Reporting Available</h4>
            <p style="color: #fca5a5; font-size: 0.9rem; margin: 0 0 12px 0;">
                This payload scored above 90% risk. You can send a pre-formatted complaint directly to the National Cyber Crime portal via Gmail with one click.
            </p>
        </div>
        """, unsafe_allow_html=True)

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
            f"""
            <a href="{gmail_link}" target="_blank" style="text-decoration: none;">
                <div style="background: linear-gradient(135deg, #ef4444 0%, #b91c1c 100%); color: white; text-align: center; padding: 14px 22px; border-radius: 8px; font-weight: 700; font-size: 0.95rem; box-shadow: 0 4px 15px rgba(239, 68, 68, 0.4); margin-bottom: 16px;">
                    📧 Open in Gmail & Send Report to Cyber Crime Cell (cybercrime@gov.in)
                </div>
            </a>
            """,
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
        st.markdown("""
        <div class="info-card">
            <h4 style="margin: 0 0 6px 0; color: #f8fafc;">📸 Camera Viewfinder</h4>
            <p style="margin: 0; color: #94a3b8; font-size: 0.88rem;">
                Hold the QR code steady in front of your camera and click <b>Take Photo</b>.
            </p>
        </div>
        """, unsafe_allow_html=True)

        camera_pic = st.camera_input("Scanner Viewfinder", label_visibility="collapsed")

    with c_right:
        st.markdown("""
        <div class="info-card">
            <h4 style="margin: 0 0 6px 0; color: #f8fafc;">🔍 Scan Results</h4>
            <p style="margin: 0; color: #94a3b8; font-size: 0.88rem;">
                Telemetry and threat detection will appear here upon capturing a frame.
            </p>
        </div>
        """, unsafe_allow_html=True)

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
        st.markdown("""
        <div class="info-card">
            <h4 style="margin: 0 0 6px 0; color: #f8fafc;">📁 Ingest Target Vector</h4>
            <p style="margin: 0 0 12px 0; color: #94a3b8; font-size: 0.88rem;">
                Upload a QR image file or directly paste a suspicious payment link / UPI string.
            </p>
        </div>
        """, unsafe_allow_html=True)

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
        st.markdown("""
        <div class="info-card">
            <h4 style="margin: 0 0 6px 0; color: #f8fafc;">🛡️ Analysis Findings</h4>
            <p style="margin: 0; color: #94a3b8; font-size: 0.88rem;">
                Detailed audit metrics and explanations will display below.
            </p>
        </div>
        """, unsafe_allow_html=True)

        if check_btn and input_text:
            show_results(input_text, input_img, key_prefix="upload")
        elif not check_btn:
            st.info("Provide an input on the left and click **Check Safety Now**.")

# ================= TAB 3: TEST EXAMPLES =================
with tab_demos:
    st.markdown("""
    <div class="info-card">
        <h4 style="margin: 0 0 6px 0; color: #f8fafc;">🧪 Pre-Configured Attack Scenarios</h4>
        <p style="margin: 0; color: #94a3b8; font-size: 0.88rem;">
            Quick-launch live simulations for judge evaluations.
        </p>
    </div>
    """, unsafe_allow_html=True)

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
    st.markdown("""
    <div class="info-card">
        <h4 style="margin: 0 0 12px 0; color: #f8fafc;">🏛️ Defensive Pillars & Detection Architecture</h4>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px;">
            <div style="background: rgba(30, 41, 59, 0.4); padding: 14px; border-radius: 8px; border: 1px solid rgba(255, 255, 255, 0.05);">
                <h5 style="color: #38bdf8; margin: 0 0 4px 0;">1. NPCI Parameter Verification</h5>
                <p style="color: #94a3b8; font-size: 0.85rem; margin: 0;">
                    Audits raw UPI URI parameters (`pa`, `pn`, `am`, `tn`), flagging reverse-collect exploits and misleading cashback handles.
                </p>
            </div>
            <div style="background: rgba(30, 41, 59, 0.4); padding: 14px; border-radius: 8px; border: 1px solid rgba(255, 255, 255, 0.05);">
                <h5 style="color: #38bdf8; margin: 0 0 4px 0;">2. Anti-Cloaking & Spoof Defense</h5>
                <p style="color: #94a3b8; font-size: 0.85rem; margin: 0;">
                    Traces multi-hop HTTP redirects to unmask hidden landing pages and detects lookalike Punycode domain impersonation.
                </p>
            </div>
            <div style="background: rgba(30, 41, 59, 0.4); padding: 14px; border-radius: 8px; border: 1px solid rgba(255, 255, 255, 0.05);">
                <h5 style="color: #38bdf8; margin: 0 0 4px 0;">3. Optical Physical Tampering</h5>
                <p style="color: #94a3b8; font-size: 0.85rem; margin: 0;">
                    Uses OpenCV edge contour analysis to detect physical sticker overlays pasted over genuine merchant standees.
                </p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)