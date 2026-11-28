// PayShield AI — Detection Engine (JS port of engine.py)
//
// This mirrors analyze_upi() / analyze_url() / inspect_payload() from the
// Python engine exactly: same indicators, same score weights, same 0-100
// scale. Two things could not be ported 1:1 into a browser and are called
// out honestly rather than faked:
//
//   1. Multi-hop redirect tracing (trace_redirect_hops in Python) needs a
//      server to follow HTTP redirects across arbitrary domains. Browsers
//      block reading the final URL of a cross-origin redirect for security
//      (CORS), so this file reports only the single URL it was given. If
//      you deploy the optional serverless function in /functions, wire its
//      response in here to restore full hop tracing.
//   2. Physical sticker-overlay tampering detection (OpenCV contour
//      analysis in Python) is not included in this MVP — it would need
//      OpenCV.js, which is a large dependency. Flagged as a known gap.

function checkHomoglyphs(domain) {
  if (domain.startsWith("xn--")) {
    return [true, `Punycode homoglyph detected ('${domain}'): Mimics authentic domains via Unicode encoding`];
  }
  if (/[^\x00-\x7F]/.test(domain)) {
    return [true, `Non-ASCII characters detected in domain '${domain}' (Visual Spoofing Vector)`];
  }
  return [false, ""];
}

function sha256Hex(str) {
  // Uses the browser's native SubtleCrypto — same algorithm as Python's hashlib.sha256.
  const enc = new TextEncoder().encode(str);
  return crypto.subtle.digest("SHA-256", enc).then((buf) =>
    Array.from(new Uint8Array(buf)).map((b) => b.toString(16).padStart(2, "0")).join("")
  );
}

async function analyzeUpi(payload) {
  const indicators = [];
  let riskScore = 0;
  let vpaRisk = 0;
  let protocolRisk = 0;
  let financialRisk = 0;

  const queryStr = payload.includes("?") ? payload.split("?")[1] : "";
  const params = new URLSearchParams(queryStr);

  const vpa = params.get("pa") || "";
  const payeeName = params.get("pn") || "";
  const amount = params.get("am") || "";
  const note = params.get("tn") || "";

  if (!vpa) {
    indicators.push("Missing recipient UPI handle ('pa' parameter).");
    vpaRisk += 70;
    riskScore += 40;
  } else {
    const deceptiveWords = ["refund", "cashback", "lottery", "support", "helpdesk", "reward", "prize", "bonus", "kyc"];
    if (deceptiveWords.some((w) => vpa.toLowerCase().includes(w))) {
      indicators.push(`Deceptive keyword in recipient UPI address: '${vpa}'`);
      vpaRisk += 80;
      riskScore += 45;
    }
  }

  if (!payeeName) {
    indicators.push("Receiver name is hidden (Missing 'pn' parameter).");
    protocolRisk += 50;
    riskScore += 25;
  }

  const scamTerms = ["receive", "claim", "enter pin", "cashback credit", "won prize", "refund pending"];
  if (scamTerms.some((t) => note.toLowerCase().includes(t))) {
    indicators.push(`Reverse-charge scam phrase in note ('${note}'). Asks for PIN to receive funds.`);
    protocolRisk += 90;
    riskScore += 50;
  }

  if (amount) {
    const val = parseFloat(amount);
    if (!isNaN(val)) {
      if (val >= 5000) {
        indicators.push(`High pre-filled auto-debit request: ₹${val.toLocaleString("en-IN", { minimumFractionDigits: 2 })}`);
        financialRisk += Math.min(Math.floor(val / 100), 90);
        riskScore += 20;
      }
    } else {
      financialRisk += 40;
      riskScore += 15;
    }
  }

  const payloadHash = await sha256Hex(payload);

  return {
    type: "UPI Deep Link",
    payload,
    payload_hash: payloadHash,
    vpa: vpa || "Not specified",
    payee_name: payeeName || "Unknown",
    amount: amount ? `₹${amount}` : "User Defined / Open",
    note: note || "None",
    risk_score: Math.min(riskScore, 100),
    pillars: {
      "Identity / VPA Trust": Math.min(vpaRisk, 100),
      "Protocol Integrity": Math.min(protocolRisk, 100),
      "Financial Risk": Math.min(financialRisk, 100),
    },
    indicators,
  };
}

async function analyzeUrl(url) {
  const indicators = [];
  let riskScore = 0;
  let domainRisk = 0;
  let transportRisk = 0;
  const cloakingRisk = 0; // hop-tracing unavailable client-side, see file header

  const redirects = [url]; // best-effort: no cross-origin hop tracing in-browser
  const finalDest = redirects[redirects.length - 1];

  let domain = "";
  try {
    const target = finalDest.startsWith("http") ? finalDest : `https://${finalDest}`;
    domain = new URL(target).hostname.toLowerCase();
  } catch {
    domain = finalDest.toLowerCase();
  }

  const [isHomo, homoMsg] = checkHomoglyphs(domain);
  if (isHomo) {
    indicators.push(homoMsg);
    domainRisk += 90;
    riskScore += 50;
  }

  const badTlds = [".xyz", ".top", ".tk", ".ml", ".ga", ".cf", ".gq", ".icu", ".club", ".ru", ".rest", ".click"];
  if (badTlds.some((tld) => domain.endsWith(tld))) {
    indicators.push(`Suspicious high-risk domain extension: '${domain}'`);
    domainRisk += 60;
    riskScore += 30;
  }

  const brands = ["phonepe", "paytm", "gpay", "sbi", "hdfc", "icici", "axis", "razorpay", "paypal"];
  for (const b of brands) {
    if (domain.includes(b) && !(domain.endsWith(`${b}.com`) || domain.endsWith(`${b}.in`))) {
      indicators.push(`Lookalike spoofing authentic brand '${b}': '${domain}'`);
      domainRisk += 85;
      riskScore += 45;
    }
  }

  const sensitive = ["otp", "pin", "cvv", "kyc", "verify", "password", "bank-login"];
  const found = sensitive.filter((k) => finalDest.toLowerCase().includes(k));
  if (found.length) {
    indicators.push(`Contains credential request fields: ${found.join(", ")}`);
    domainRisk += 70;
    riskScore += 35;
  }

  if (!finalDest.startsWith("https://")) {
    indicators.push("Unencrypted connection (HTTP without SSL/TLS).");
    transportRisk += 80;
    riskScore += 20;
  }

  const payloadHash = await sha256Hex(url);

  return {
    type: "Web Gateway Link",
    payload: url,
    payload_hash: payloadHash,
    final_destination: finalDest,
    redirect_chain: redirects,
    risk_score: Math.min(riskScore, 100),
    pillars: {
      "Domain Trust": Math.min(domainRisk, 100),
      "Transport Security": Math.min(transportRisk, 100),
      "Cloaking / Evasion": Math.min(cloakingRisk, 100),
    },
    indicators,
  };
}

async function inspectPayload(inputString) {
  const cleaned = inputString.trim();
  if (cleaned.startsWith("upi://")) {
    return analyzeUpi(cleaned);
  }
  return analyzeUrl(cleaned);
}
