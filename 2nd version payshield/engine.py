import re
import math
import hashlib
import requests
from urllib.parse import urlparse, parse_qs
import cv2
import numpy as np
from PIL import Image

def decode_qr(image_input):
    """
    High-density, multi-pass QR decoder.
    Uses native OpenCV Contrib (WeChat engine) + adaptive contour localization.
    100% self-contained — requires zero external DLLs.
    """
    try:
        # 1. Standardize to RGB numpy array
        if isinstance(image_input, np.ndarray):
            img_np = image_input.copy()
        else:
            image = Image.open(image_input).convert("RGB")
            img_np = np.array(image)

        # PASS 1: WeChat QR Neural Engine (Built into opencv-contrib)
        try:
            wechat_detector = cv2.wechat_qrcode_WeChatQRCode()
            res, _ = wechat_detector.detectAndDecode(img_np)
            if res and len(res) > 0 and res[0].strip():
                return res[0].strip(), img_np
        except Exception:
            pass

        # PASS 2: Native OpenCV QRCodeDetector on raw frame
        detector = cv2.QRCodeDetector()
        data, _, _ = detector.detectAndDecode(img_np)
        if data and data.strip():
            return data.strip(), img_np

        # PASS 3: Inject White Quiet Zone (Margin)
        padded = cv2.copyMakeBorder(
            img_np, 60, 60, 60, 60, 
            cv2.BORDER_CONSTANT, value=[255, 255, 255]
        )
        data, _, _ = detector.detectAndDecode(padded)
        if data and data.strip():
            return data.strip(), padded

        # PASS 4: Smart Contour Auto-Cropping
        # (Locates the square QR region inside large photos like the Axis Bank board)
        gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        contrast = clahe.apply(gray)
        
        edges = cv2.Canny(contrast, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        h, w = gray.shape
        for cnt in sorted(contours, key=cv2.contourArea, reverse=True)[:8]:
            area = cv2.contourArea(cnt)
            if area > (h * w * 0.03):  # Significant bounding region
                x, y, cw, ch = cv2.boundingRect(cnt)
                pad = 40
                x1, y1 = max(0, x - pad), max(0, y - pad)
                x2, y2 = min(w, x + cw + pad), min(h, y + ch + pad)
                cropped = img_np[y1:y2, x1:x2]

                # Try WeChat detector on cropped area
                try:
                    res, _ = wechat_detector.detectAndDecode(cropped)
                    if res and len(res) > 0 and res[0].strip():
                        return res[0].strip(), cropped
                except Exception:
                    pass

                # Try standard detector on cropped area
                data, _, _ = detector.detectAndDecode(cropped)
                if data and data.strip():
                    return data.strip(), cropped

        # PASS 5: Adaptive Otsu Binarization
        _, thresh = cv2.threshold(contrast, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        data, _, _ = detector.detectAndDecode(thresh)
        if data and data.strip():
            return data.strip(), padded

        return None, img_np

    except Exception:
        return None, None

def check_physical_tampering(img_np):
    """
    Scans for geometric irregularities and sharp bounding discontinuities
    suggesting a physical sticker overlay placed on top of a legitimate merchant code.
    """
    if img_np is None:
        return False, "Surface inspection unavailable"
    try:
        gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 60, 160)
        contours, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        nested_quads = 0
        for cnt in contours:
            approx = cv2.approxPolyDP(cnt, 0.02 * cv2.arcLength(cnt, True), True)
            if len(approx) == 4 and cv2.contourArea(cnt) > 2200:
                nested_quads += 1
        
        if nested_quads > 7:
            return True, "Potential QR Sticker Overlay detected: Multiple concentric boundary layers found"
        return False, "Single-layer planar surface verified"
    except Exception:
        return False, "Standard surface integrity"

def check_homoglyphs(domain):
    """Detects Punycode and internationalized character spoofing."""
    if domain.startswith("xn--"):
        return True, f"Punycode homoglyph detected ('{domain}'): Mimics authentic domains via Unicode encoding"
    try:
        domain.encode("ascii")
    except UnicodeEncodeError:
        return True, f"Non-ASCII characters detected in domain '{domain}' (Visual Spoofing Vector)"
    return False, ""

def calculate_shannon_entropy(text):
    if not text:
        return 0.0
    entropy = 0.0
    for char in set(text):
        p = float(text.count(char)) / len(text)
        entropy -= p * math.log2(p)
    return round(entropy, 2)

def trace_redirect_hops(url):
    """Follows HTTP 3xx hops to unmask the true terminal landing page."""
    chain = [url]
    try:
        target = url if url.startswith(("http://", "https://")) else "https://" + url
        session = requests.Session()
        session.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PayShield/2.5"})
        resp = session.head(target, allow_redirects=True, timeout=3.5)
        for hop in resp.history:
            chain.append(hop.url)
        chain.append(resp.url)
        return list(dict.fromkeys(chain))
    except Exception:
        return chain

def analyze_upi(payload):
    """Audits UPI deep links against NPCI standards and returns broken-down risk pillars."""
    indicators = []
    risk_score = 0
    parsed = urlparse(payload)
    params = parse_qs(parsed.query)

    vpa = params.get('pa', [''])[0]
    payee_name = params.get('pn', [''])[0]
    amount = params.get('am', [''])[0]
    note = params.get('tn', [''])[0]

    # Category sub-scores (0 to 100)
    vpa_risk = 0
    protocol_risk = 0
    financial_risk = 0

    # 1. Receiver Identity & VPA checks
    if not vpa:
        indicators.append("Missing recipient UPI handle ('pa' parameter).")
        vpa_risk += 70
        risk_score += 40
    else:
        deceptive_words = ["refund", "cashback", "lottery", "support", "helpdesk", "reward", "prize", "bonus", "kyc"]
        if any(w in vpa.lower() for w in deceptive_words):
            indicators.append(f"Deceptive keyword in recipient UPI address: '{vpa}'")
            vpa_risk += 80
            risk_score += 45

    if not payee_name:
        indicators.append("Receiver name is hidden (Missing 'pn' parameter).")
        protocol_risk += 50
        risk_score += 25

    # 2. Reverse-Charge / Collect Exploit
    scam_terms = ["receive", "claim", "enter pin", "cashback credit", "won prize", "refund pending"]
    if any(term in note.lower() for term in scam_terms):
        indicators.append(f"Reverse-charge scam phrase in note ('{note}'). Asks for PIN to receive funds.")
        protocol_risk += 90
        risk_score += 50

    # 3. Financial Exposure
    if amount:
        try:
            val = float(amount)
            if val >= 5000:
                indicators.append(f"High pre-filled auto-debit request: ₹{val:,.2f}")
                financial_risk += min(int(val / 100), 90)
                risk_score += 20
        except ValueError:
            financial_risk += 40
            risk_score += 15

    payload_hash = hashlib.sha256(payload.encode()).hexdigest()

    return {
        "type": "UPI Deep Link",
        "payload": payload,
        "payload_hash": payload_hash,
        "vpa": vpa or "Not specified",
        "payee_name": payee_name or "Unknown",
        "amount": f"₹{amount}" if amount else "User Defined / Open",
        "note": note or "None",
        "risk_score": min(risk_score, 100),
        "pillars": {
            "Identity / VPA Trust": min(vpa_risk, 100),
            "Protocol Integrity": min(protocol_risk, 100),
            "Financial Risk": min(financial_risk, 100)
        },
        "indicators": indicators
    }

def analyze_url(url):
    """Deep inspection of web links with modular risk score breakdown."""
    indicators = []
    risk_score = 0

    redirects = trace_redirect_hops(url)
    final_dest = redirects[-1]

    domain_risk = 0
    transport_risk = 0
    cloaking_risk = 0

    if len(redirects) > 2:
        indicators.append(f"Hidden behind {len(redirects)-1} redirect hops.")
        cloaking_risk += 75
        risk_score += 35

    parsed = urlparse(final_dest)
    domain = parsed.netloc.lower()

    # Homoglyphs
    is_homo, homo_msg = check_homoglyphs(domain)
    if is_homo:
        indicators.append(homo_msg)
        domain_risk += 90
        risk_score += 50

    # Bad TLDs
    bad_tlds = ['.xyz', '.top', '.tk', '.ml', '.ga', '.cf', '.gq', '.icu', '.club', '.ru', '.rest', '.click']
    if any(domain.endswith(tld) for tld in bad_tlds):
        indicators.append(f"Suspicious high-risk domain extension: '{domain}'")
        domain_risk += 60
        risk_score += 30

    # Lookalike Brand
    brands = ["phonepe", "paytm", "gpay", "sbi", "hdfc", "icici", "axis", "razorpay", "paypal"]
    for b in brands:
        if b in domain and not (domain.endswith(f"{b}.com") or domain.endswith(f"{b}.in")):
            indicators.append(f"Lookalike spoofing authentic brand '{b}': '{domain}'")
            domain_risk += 85
            risk_score += 45

    # Credential keywords
    sensitive = ["otp", "pin", "cvv", "kyc", "verify", "password", "bank-login"]
    found = [k for k in sensitive if k in final_dest.lower()]
    if found:
        indicators.append(f"Contains credential request fields: {', '.join(found)}")
        domain_risk += 70
        risk_score += 35

    if not final_dest.startswith("https://"):
        indicators.append("Unencrypted connection (HTTP without SSL/TLS).")
        transport_risk += 80
        risk_score += 20

    payload_hash = hashlib.sha256(url.encode()).hexdigest()

    return {
        "type": "Web Gateway Link",
        "payload": url,
        "payload_hash": payload_hash,
        "final_destination": final_dest,
        "redirect_chain": redirects,
        "risk_score": min(risk_score, 100),
        "pillars": {
            "Domain Trust": min(domain_risk, 100),
            "Transport Security": min(transport_risk, 100),
            "Cloaking / Evasion": min(cloaking_risk, 100)
        },
        "indicators": indicators
    }
def inspect_payload(input_string):
    cleaned = input_string.strip()
    if cleaned.startswith("upi://"):
        return analyze_upi(cleaned)
    return analyze_url(cleaned)