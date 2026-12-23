/* RatanSec Academy — Shared Admissions, Fee Calculator & Verification Engine
 * 100% client-side (zero hardcoded secrets or server database).
 * Configure optional webhook URL below if you connect Formspree / Web3Forms / Google Sheets.
 */
(function (root) {
  "use strict";

  var CONFIG = {
    academyName: "RatanSec Ethical Hacking Academy",
    founder: "Ratan Kumar Patel (CEH v12 · ECC92840)",
    whatsapp: "918700914564",
    email: "patelratan460@gmail.com",
    upiId: "9650053559@ybl",
    upiName: "Ratan Patel",
    // Optional: paste your own free Formspree / Web3Forms / Google Apps Script endpoint URL here
    webhookUrl: "",
  };

  var PROGRAMS = [
    {
      id: "diploma",
      code: "RS-DIP 100",
      name: "Diploma in Ethical Hacking & Security Foundations",
      fee: 2999,
      regFee: 499,
      duration: "6 Months Track (4-Week Intensive)",
      labs: "Security Lab v2.0 APK · Ratan OS Live GUI · 6 Browser Labs",
    },
    {
      id: "degree",
      code: "RS-DEG 200",
      name: "Applied Cybersecurity & VAPT (Degree-Track)",
      fee: 7999,
      regFee: 999,
      duration: "12 Months Comprehensive Track",
      labs: "Super Agent v2.4 (139 tools) · Ratan OS v1.4.1 · vmctl v2.3.0",
    },
    {
      id: "master",
      code: "RS-MS 600",
      name: "Master’s-Level AI Security & LLM Red Teaming (36 Credits)",
      fee: 9999,
      regFee: 999,
      duration: "6–9 Months Specialist Track",
      labs: "Operation Vajra v2.8 (48 tools) · RATAN CLI v2.5 · Agent Starter v2.3",
    },
    {
      id: "research",
      code: "RS-RES 700/800",
      name: "Adversary Emulation & CTI Research Fellowship",
      fee: 14999,
      regFee: 1499,
      duration: "12-Month 4-Phase Research Cohort",
      labs: "Full @Ratan-patel Source Suite · 21 MB All-In-One ISO · 1-on-1 Review",
    },
    {
      id: "corporate",
      code: "RS-CORP",
      name: "Corporate / University Custom Bootcamp",
      fee: 75000,
      regFee: 0,
      duration: "Custom Schedule (Fixed Scope)",
      labs: "Dedicated Cohort Range + Executive Assessment & Completion Records",
    },
  ];

  function getProgram(id) {
    return PROGRAMS.find(function (p) { return p.id === id; }) || PROGRAMS[0];
  }

  function computeFeeBreakdown(programId, planType, coupon) {
    var p = getProgram(programId);
    var base = p.fee;
    var code = String(coupon || "").trim().toUpperCase();
    var discountPct = 0;
    var couponNote = "";
    if (code === "EARLY10") {
      discountPct = 10;
      couponNote = "EARLY10 preview (-10%, subject to admin approval)";
    } else if (code === "STUDENT15") {
      discountPct = 15;
      couponNote = "STUDENT15 merit review (-15%, valid student ID required)";
    } else if (code) {
      couponNote = "Code '" + code + "' noted for manual review";
    }
    var discount = Math.round(base * discountPct / 100);
    var netTotal = Math.max(0, base - discount);
    var dueNow = netTotal;
    var balanceLater = 0;
    var planLabel = "Full Tuition (100% — Priority Seat)";

    if (planType === "installment") {
      dueNow = Math.ceil(netTotal * 0.5);
      balanceLater = netTotal - dueNow;
      planLabel = "2-Step Installment (50% Seat Lock + 50% Mid-Term)";
    } else if (planType === "seat_review") {
      dueNow = p.regFee;
      balanceLater = Math.max(0, netTotal - dueNow);
      planLabel = "Application & Seat Review Deposit (Balance After Approval)";
    } else if (planType === "scholarship") {
      dueNow = 0;
      balanceLater = netTotal;
      planLabel = "Apply First / Merit Scholarship Review (₹0 Due Today)";
    }

    return {
      program: p,
      base: base,
      discount: discount,
      discountPct: discountPct,
      couponNote: couponNote,
      netTotal: netTotal,
      dueNow: dueNow,
      balanceLater: balanceLater,
      planLabel: planLabel,
    };
  }

  // Deterministic lightweight non-crypto checksum (works sync everywhere, incl. file://)
  function fnv1aHex(str) {
    var h1 = 0x811c9dc5;
    var h2 = 0x01000193;
    var s = String(str || "");
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      h1 ^= c;
      h1 = Math.imul(h1, 0x01000193) >>> 0;
      h2 ^= (c + i * 17);
      h2 = Math.imul(h2, 0x85ebca6b) >>> 0;
    }
    return ("00000000" + h1.toString(16)).slice(-8) + ("00000000" + h2.toString(16)).slice(-8);
  }

  function b64uEncode(str) {
    if (typeof Buffer !== "undefined") {
      return Buffer.from(str, "utf8").toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    }
    var bytes = new TextEncoder().encode(str);
    var bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function b64uDecode(b64u) {
    var s = String(b64u || "").replace(/-/g, "+").replace(/_/g, "/");
    s += "===".slice((s.length + 3) % 4);
    if (typeof Buffer !== "undefined") {
      return Buffer.from(s, "base64").toString("utf8");
    }
    var bin = atob(s);
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new TextDecoder().decode(bytes);
  }

  function generateAppId(name, email, programId) {
    var seed = [name, email, programId, Date.now(), Math.random().toString(36).slice(2, 7)].join("|");
    var hex = fnv1aHex(seed).toUpperCase().slice(0, 6);
    return "RSA-2027-" + hex;
  }

  function sha256HexAsync(str) {
    var s = String(str || "");
    if (typeof crypto !== "undefined" && crypto.subtle && typeof TextEncoder !== "undefined") {
      return crypto.subtle.digest("SHA-256", new TextEncoder().encode(s)).then(function (buf) {
        return Array.from(new Uint8Array(buf)).map(function (b) { return ("00" + b.toString(16)).slice(-2); }).join("");
      });
    }
    return Promise.resolve(fnv1aHex(s) + fnv1aHex(s + ":2"));
  }

  function buildApprovalCode(record) {
    var payload = JSON.stringify({
      appId: record.appId,
      name: record.name,
      programCode: record.programCode,
      programName: record.programName,
      decision: record.decision,
      feeStatus: record.feeStatus,
      amountPaid: Number(record.amountPaid || 0),
      batchDate: record.batchDate || "TBA",
      issuedAt: record.issuedAt || new Date().toISOString().slice(0, 10),
    });
    var enc = b64uEncode(payload);
    var chk = fnv1aHex(enc + "|RSA-APPROVAL-V1").slice(0, 10).toUpperCase();
    return "RSA1." + enc + "." + chk;
  }

  function parseApprovalCode(token) {
    var parts = String(token || "").trim().split(".");
    if (parts.length !== 3 || parts[0] !== "RSA1") {
      return { valid: false, error: "Invalid code format. Expected RSA1.<payload>.<checksum>" };
    }
    var expected = fnv1aHex(parts[1] + "|RSA-APPROVAL-V1").slice(0, 10).toUpperCase();
    if (parts[2].toUpperCase() !== expected) {
      return { valid: false, error: "Checksum mismatch — code appears altered or incomplete." };
    }
    try {
      var data = JSON.parse(b64uDecode(parts[1]));
      return { valid: true, data: data };
    } catch (e) {
      return { valid: false, error: "Could not decode payload: " + e.message };
    }
  }

  function buildUpiLink(amount, note) {
    var amt = Math.max(0, Math.round(Number(amount || 0)));
    var tn = String(note || "RatanSec Academy Tuition").slice(0, 60);
    return "upi://pay?pa=" + encodeURIComponent(CONFIG.upiId) +
      "&pn=" + encodeURIComponent(CONFIG.upiName) +
      (amt > 0 ? "&am=" + amt : "") +
      "&cu=INR&tn=" + encodeURIComponent(tn);
  }

  function buildDossierText(app) {
    var lines = [
      "=== RATANSEC ACADEMY APPLICATION ===",
      "Application ID: " + app.appId,
      "Submitted: " + app.submittedAt,
      "Status: SUBMITTED (Pending Admin Review & Fee Approval)",
      "",
      "Applicant: " + app.name,
      "Email: " + app.email,
      "Phone/WhatsApp: " + app.phone,
      "Country / Timezone: " + app.country + " (" + app.timezone + ")",
      "Background: " + app.background,
      "Prior Skills: " + (app.skills || "Beginner / Not specified"),
      "Language: " + app.language,
      "Batch Preference: " + app.batchPref,
      "Learning Goal: " + app.goal,
      "",
      "Program: " + app.programCode + " — " + app.programName,
      "Payment Plan: " + app.fee.planLabel,
      "Base Fee: INR " + app.fee.base,
      "Discount: INR " + app.fee.discount + (app.fee.couponNote ? " (" + app.fee.couponNote + ")" : ""),
      "Net Total: INR " + app.fee.netTotal,
      "Due Now: INR " + app.fee.dueNow + " | Balance Later: INR " + app.fee.balanceLater,
      "UTR / Payment Ref: " + (app.utr || "Not paid yet (Requesting review)"),
      "Ethics & Non-Degree Consent: ACCEPTED",
      "Integrity SHA-256: " + (app.digest || "pending").slice(0, 24) + "...",
      "JSON Payload below (paste into admissions-desk.html):",
      JSON.stringify({
        appId: app.appId, name: app.name, email: app.email, phone: app.phone,
        country: app.country, timezone: app.timezone, background: app.background,
        language: app.language, batchPref: app.batchPref, programId: app.programId,
        programCode: app.programCode, programName: app.programName,
        planType: app.planType, netTotal: app.fee.netTotal, dueNow: app.fee.dueNow,
        utr: app.utr || "", submittedAt: app.submittedAt,
      }),
    ];
    return lines.join("\n");
  }

  var api = {
    CONFIG: CONFIG,
    PROGRAMS: PROGRAMS,
    getProgram: getProgram,
    computeFeeBreakdown: computeFeeBreakdown,
    generateAppId: generateAppId,
    sha256HexAsync: sha256HexAsync,
    buildApprovalCode: buildApprovalCode,
    parseApprovalCode: parseApprovalCode,
    buildUpiLink: buildUpiLink,
    buildDossierText: buildDossierText,
    fnv1aHex: fnv1aHex,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root) root.RatanAdmissions = api;
})(typeof window !== "undefined" ? window : globalThis);
