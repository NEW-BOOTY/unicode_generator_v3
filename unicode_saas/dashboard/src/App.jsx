/*
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.
 */

import { useState, useEffect, useCallback, useRef } from "react";

// ── Palette & design tokens ────────────────────────────────────────────────
const CSS = `
  @import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Syne:wght@700;800&display=swap');

  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg:        #080b0f;
    --surface:   #0e1318;
    --border:    #1c2530;
    --border-hi: #2e3f52;
    --accent:    #00e5ff;
    --accent2:   #ff3c6e;
    --accent3:   #a259ff;
    --text:      #c8d8e8;
    --text-dim:  #5a7080;
    --mono:      'Space Mono', monospace;
    --display:   'Syne', sans-serif;
    --radius:    4px;
    --glow:      0 0 18px rgba(0,229,255,0.18);
    --glow2:     0 0 18px rgba(255,60,110,0.18);
  }

  html, body, #root { height: 100%; background: var(--bg); color: var(--text); font-family: var(--mono); font-size: 14px; }

  /* scrollbar */
  ::-webkit-scrollbar { width: 6px; } ::-webkit-scrollbar-track { background: var(--bg); }
  ::-webkit-scrollbar-thumb { background: var(--border-hi); border-radius: 3px; }

  .shell {
    display: grid;
    grid-template-columns: 220px 1fr;
    grid-template-rows: 56px 1fr;
    height: 100vh;
    overflow: hidden;
  }

  /* ── topbar ── */
  .topbar {
    grid-column: 1 / -1;
    display: flex; align-items: center; gap: 16px;
    padding: 0 24px;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
    z-index: 10;
  }
  .topbar-logo { font-family: var(--display); font-size: 18px; font-weight: 800; letter-spacing: -0.5px; color: #fff; }
  .topbar-logo span { color: var(--accent); }
  .topbar-spacer { flex: 1; }
  .status-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 8px var(--accent); animation: pulse 2s infinite; }
  @keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: 0.4; } }
  .topbar-user { font-size: 12px; color: var(--text-dim); }
  .topbar-logout {
    padding: 4px 12px; border: 1px solid var(--border-hi); border-radius: var(--radius);
    background: transparent; color: var(--text-dim); font-family: var(--mono); font-size: 12px;
    cursor: pointer; transition: all 0.15s;
  }
  .topbar-logout:hover { border-color: var(--accent2); color: var(--accent2); }

  /* ── sidebar ── */
  .sidebar {
    border-right: 1px solid var(--border);
    background: var(--surface);
    padding: 20px 0;
    display: flex; flex-direction: column; gap: 4px;
    overflow-y: auto;
  }
  .nav-section { font-size: 10px; color: var(--text-dim); padding: 12px 20px 4px; letter-spacing: 1.5px; text-transform: uppercase; }
  .nav-item {
    display: flex; align-items: center; gap: 10px;
    padding: 9px 20px; cursor: pointer;
    font-size: 13px; color: var(--text-dim);
    border-left: 2px solid transparent;
    transition: all 0.15s;
  }
  .nav-item:hover { color: var(--text); background: rgba(255,255,255,0.03); }
  .nav-item.active { color: var(--accent); border-left-color: var(--accent); background: rgba(0,229,255,0.05); }
  .nav-icon { font-size: 15px; width: 18px; text-align: center; }

  /* ── main content ── */
  .main { overflow-y: auto; padding: 28px 32px; display: flex; flex-direction: column; gap: 24px; }

  /* ── cards ── */
  .card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 24px;
  }
  .card-title { font-family: var(--display); font-size: 16px; font-weight: 700; color: #fff; margin-bottom: 18px; }
  .card-row { display: flex; gap: 16px; flex-wrap: wrap; }

  /* ── form controls ── */
  label { font-size: 11px; color: var(--text-dim); letter-spacing: 0.8px; text-transform: uppercase; display: block; margin-bottom: 6px; }
  input, select, textarea {
    width: 100%; padding: 9px 12px;
    background: var(--bg); border: 1px solid var(--border);
    border-radius: var(--radius); color: var(--text);
    font-family: var(--mono); font-size: 13px;
    outline: none; transition: border-color 0.15s;
  }
  input:focus, select:focus, textarea:focus { border-color: var(--accent); }
  select option { background: var(--bg); }
  .field { display: flex; flex-direction: column; min-width: 140px; flex: 1; }

  /* ── buttons ── */
  .btn {
    padding: 10px 22px; border-radius: var(--radius); border: none;
    font-family: var(--mono); font-size: 13px; font-weight: 700;
    cursor: pointer; transition: all 0.15s; white-space: nowrap;
  }
  .btn-primary {
    background: var(--accent); color: #000;
    box-shadow: var(--glow);
  }
  .btn-primary:hover { filter: brightness(1.15); box-shadow: 0 0 28px rgba(0,229,255,0.35); }
  .btn-primary:disabled { opacity: 0.45; cursor: not-allowed; filter: none; box-shadow: none; }
  .btn-danger { background: transparent; color: var(--accent2); border: 1px solid var(--accent2); }
  .btn-danger:hover { background: rgba(255,60,110,0.1); }
  .btn-ghost { background: transparent; color: var(--text-dim); border: 1px solid var(--border); }
  .btn-ghost:hover { border-color: var(--border-hi); color: var(--text); }

  /* ── output display ── */
  .output-box {
    background: var(--bg); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 16px;
    font-family: var(--mono); font-size: 15px;
    min-height: 80px; word-break: break-all;
    line-height: 2.2; color: var(--accent);
  }
  .output-item { border-bottom: 1px solid var(--border); padding: 6px 0; animation: fadeIn 0.3s ease; }
  .output-item:last-child { border-bottom: none; }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }

  /* ── stat chips ── */
  .stats-row { display: flex; gap: 12px; flex-wrap: wrap; }
  .stat-chip {
    background: var(--bg); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 12px 18px;
    flex: 1; min-width: 120px;
  }
  .stat-val { font-family: var(--display); font-size: 26px; font-weight: 800; color: var(--accent); }
  .stat-label { font-size: 11px; color: var(--text-dim); text-transform: uppercase; letter-spacing: 0.8px; margin-top: 2px; }

  /* ── table ── */
  .tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
  .tbl th { text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--border); color: var(--text-dim); font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; font-weight: 400; }
  .tbl td { padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: middle; }
  .tbl tr:last-child td { border-bottom: none; }
  .tbl tr:hover td { background: rgba(255,255,255,0.02); }

  /* ── badges ── */
  .badge { display: inline-block; padding: 2px 8px; border-radius: 2px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; }
  .badge-green { background: rgba(0,229,255,0.12); color: var(--accent); }
  .badge-red   { background: rgba(255,60,110,0.12); color: var(--accent2); }
  .badge-purple{ background: rgba(162,89,255,0.12); color: var(--accent3); }
  .badge-grey  { background: rgba(90,112,128,0.2);  color: var(--text-dim); }

  /* ── alert ── */
  .alert { padding: 10px 14px; border-radius: var(--radius); font-size: 13px; margin-top: 12px; }
  .alert-error { background: rgba(255,60,110,0.1); border: 1px solid rgba(255,60,110,0.3); color: var(--accent2); }
  .alert-success { background: rgba(0,229,255,0.08); border: 1px solid rgba(0,229,255,0.25); color: var(--accent); }

  /* ── auth screen ── */
  .auth-screen {
    height: 100vh; display: flex; align-items: center; justify-content: center;
    background: var(--bg);
  }
  .auth-box {
    width: 380px; background: var(--surface); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 40px 36px;
  }
  .auth-logo { font-family: var(--display); font-size: 22px; font-weight: 800; color: #fff; margin-bottom: 6px; }
  .auth-logo span { color: var(--accent); }
  .auth-sub { font-size: 12px; color: var(--text-dim); margin-bottom: 28px; }
  .auth-tabs { display: flex; gap: 0; margin-bottom: 24px; border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; }
  .auth-tab { flex: 1; padding: 9px; text-align: center; cursor: pointer; font-size: 13px; color: var(--text-dim); background: var(--bg); transition: all 0.15s; }
  .auth-tab.active { background: var(--accent); color: #000; font-weight: 700; }

  /* ── copy button ── */
  .copy-btn { background: none; border: none; color: var(--text-dim); cursor: pointer; font-size: 13px; padding: 2px 6px; transition: color 0.15s; }
  .copy-btn:hover { color: var(--accent); }

  /* ── spinner ── */
  .spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid rgba(0,229,255,0.3); border-top-color: var(--accent); border-radius: 50%; animation: spin 0.7s linear infinite; vertical-align: middle; margin-right: 8px; }
  @keyframes spin { to { transform: rotate(360deg); } }

  /* ── risk colors ── */
  .risk-NONE     { color: var(--text-dim); }
  .risk-LOW      { color: #4caf50; }
  .risk-MEDIUM   { color: #ffb300; }
  .risk-HIGH     { color: #ff7043; }
  .risk-CRITICAL { color: var(--accent2); }

  /* ── mobile ── */
  @media (max-width: 700px) {
    .shell { grid-template-columns: 1fr; grid-template-rows: 56px auto 1fr; }
    .sidebar { grid-row: 2; flex-direction: row; overflow-x: auto; padding: 0 8px; border-right: none; border-bottom: 1px solid var(--border); }
    .nav-section { display: none; }
    .nav-item { padding: 12px 14px; border-left: none; border-bottom: 2px solid transparent; }
    .nav-item.active { border-left: none; border-bottom-color: var(--accent); }
    .main { padding: 16px; }
  }
`;

// ── API helpers ────────────────────────────────────────────────────────────
const BASE = "/api";  // proxied through gateway

function authHeaders(token) {
  return token ? { "Authorization": `Bearer ${token}`, "Content-Type": "application/json" }
               : { "Content-Type": "application/json" };
}

async function apiFetch(path, opts = {}, token = null) {
  const res = await fetch(BASE + path, {
    ...opts,
    headers: { ...authHeaders(token), ...(opts.headers || {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

// ── Copy helper ────────────────────────────────────────────────────────────
function useCopy() {
  const [copied, setCopied] = useState(false);
  const copy = useCallback((text) => {
    navigator.clipboard.writeText(text).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    });
  }, []);
  return { copy, copied };
}

// ══════════════════════════════════════════════════════════════════════════
// Auth Screen
// ══════════════════════════════════════════════════════════════════════════
function AuthScreen({ onAuth }) {
  const [tab,  setTab]  = useState("login");
  const [email, setEmail] = useState("");
  const [pass,  setPass]  = useState("");
  const [err,   setErr]   = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setErr(""); setLoading(true);
    try {
      const endpoint = tab === "login" ? "/auth/login" : "/auth/register";
      const data = await apiFetch(endpoint, {
        method: "POST",
        body: JSON.stringify({ email, password: pass }),
      });
      if (tab === "login") {
        onAuth({ token: data.access_token, email, role: data.role });
      } else {
        setTab("login");
        setErr("");
      }
    } catch (e) {
      setErr(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-screen">
      <div className="auth-box">
        <div className="auth-logo">UNICODE<span>.</span>SAAS</div>
        <div className="auth-sub">Distortion Engine — Secure Access</div>
        <div className="auth-tabs">
          <div className={`auth-tab${tab === "login" ? " active" : ""}`} onClick={() => setTab("login")}>LOGIN</div>
          <div className={`auth-tab${tab === "register" ? " active" : ""}`} onClick={() => setTab("register")}>REGISTER</div>
        </div>
        <form onSubmit={submit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="field">
            <label>Email</label>
            <input type="email" value={email} onChange={e => setEmail(e.target.value)} required placeholder="you@example.com" />
          </div>
          <div className="field">
            <label>Password {tab === "register" && <span style={{ color: "var(--text-dim)" }}>(min 10 chars)</span>}</label>
            <input type="password" value={pass} onChange={e => setPass(e.target.value)} required minLength={tab === "register" ? 10 : 1} />
          </div>
          {err && <div className="alert alert-error">{err}</div>}
          <button className="btn btn-primary" type="submit" disabled={loading} style={{ marginTop: 4 }}>
            {loading && <span className="spinner" />}
            {tab === "login" ? "SIGN IN" : "CREATE ACCOUNT"}
          </button>
        </form>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════
// Generate Panel
// ══════════════════════════════════════════════════════════════════════════
function GeneratePanel({ token, onStat }) {
  const [profile, setProfile] = useState("balanced");
  const [length,  setLength]  = useState(5);
  const [count,   setCount]   = useState(3);
  const [seed,    setSeed]    = useState("");
  const [outputs, setOutputs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [err,     setErr]     = useState("");
  const { copy, copied } = useCopy();

  async function generate() {
    setErr(""); setLoading(true);
    try {
      const data = await apiFetch("/generate", {
        method: "POST",
        body: JSON.stringify({ profile, length: +length, count: +count, seed: seed ? +seed : null }),
      }, token);
      setOutputs(data.outputs || []);
      onStat("generated", data.outputs?.length || 0);
    } catch (e) { setErr(e.message); }
    finally { setLoading(false); }
  }

  return (
    <div className="card">
      <div className="card-title">⚡ Generate</div>
      <div className="card-row" style={{ marginBottom: 16 }}>
        <div className="field">
          <label>Profile</label>
          <select value={profile} onChange={e => setProfile(e.target.value)}>
            {["safe","balanced","aggressive","chaotic"].map(p =>
              <option key={p} value={p}>{p.toUpperCase()}</option>
            )}
          </select>
        </div>
        <div className="field" style={{ maxWidth: 100 }}>
          <label>Length</label>
          <input type="number" min={1} max={200} value={length} onChange={e => setLength(e.target.value)} />
        </div>
        <div className="field" style={{ maxWidth: 100 }}>
          <label>Count</label>
          <input type="number" min={1} max={100} value={count} onChange={e => setCount(e.target.value)} />
        </div>
        <div className="field" style={{ maxWidth: 120 }}>
          <label>Seed (optional)</label>
          <input type="number" value={seed} onChange={e => setSeed(e.target.value)} placeholder="random" />
        </div>
      </div>
      <button className="btn btn-primary" onClick={generate} disabled={loading}>
        {loading && <span className="spinner" />}GENERATE
      </button>
      {err && <div className="alert alert-error">{err}</div>}
      {outputs.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <label style={{ margin: 0 }}>Output — {outputs.length} string{outputs.length > 1 ? "s" : ""}</label>
            <button className="copy-btn" onClick={() => copy(outputs.join("\n"))}>
              {copied ? "✓ copied" : "⧉ copy all"}
            </button>
          </div>
          <div className="output-box">
            {outputs.map((o, i) => (
              <div className="output-item" key={i}>
                <span style={{ color: "var(--text-dim)", fontSize: 11, marginRight: 10 }}>{String(i+1).padStart(2,"0")}</span>
                {o}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════
// Analyze Panel
// ══════════════════════════════════════════════════════════════════════════
function AnalyzePanel({ token }) {
  const [text,   setText]   = useState("");
  const [report, setReport] = useState(null);
  const [loading,setLoading]= useState(false);
  const [err,    setErr]    = useState("");

  async function analyze() {
    if (!text.trim()) return;
    setErr(""); setLoading(true); setReport(null);
    try {
      const data = await apiFetch("/analyze", { method: "POST", body: JSON.stringify({ text }) }, token);
      setReport(data);
    } catch (e) { setErr(e.message); }
    finally { setLoading(false); }
  }

  const riskClass = report ? `risk-${report.risk_level}` : "";

  return (
    <div className="card">
      <div className="card-title">🔍 Attack Surface Analyzer</div>
      <div className="field" style={{ marginBottom: 14 }}>
        <label>Text to analyze</label>
        <textarea rows={3} value={text} onChange={e => setText(e.target.value)} placeholder="Paste any string here…" style={{ resize: "vertical" }} />
      </div>
      <button className="btn btn-primary" onClick={analyze} disabled={loading || !text.trim()}>
        {loading && <span className="spinner" />}ANALYZE
      </button>
      {err && <div className="alert alert-error">{err}</div>}
      {report && (
        <div style={{ marginTop: 18 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14 }}>
            <span style={{ fontSize: 28, fontFamily: "var(--display)", fontWeight: 800 }} className={riskClass}>
              {report.risk_score}
            </span>
            <span className={`badge badge-${report.risk_level === "NONE" ? "grey" : report.risk_level === "LOW" ? "green" : report.risk_level === "CRITICAL" ? "red" : "purple"}`}>
              {report.risk_level}
            </span>
          </div>
          <table className="tbl">
            <tbody>
              {[
                ["Length",          report.length],
                ["Graphemes",       report.grapheme_count],
                ["Bidi overrides",  report.bidi_overrides?.length || 0],
                ["Zero-width chars",report.zero_width_chars?.length || 0],
                ["Homoglyph suspects", report.homoglyph_suspects?.length || 0],
                ["Max mark stack",  report.max_stack_depth],
                ["Mixed scripts",   report.mixed_scripts?.join(", ") || "—"],
                ["Normalisation diff", report.normalization_diff ? "YES" : "no"],
              ].map(([k, v]) => (
                <tr key={k}><td style={{ color: "var(--text-dim)", width: "50%" }}>{k}</td><td>{v}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════
// API Keys Panel
// ══════════════════════════════════════════════════════════════════════════
function KeysPanel({ token }) {
  const [keys,    setKeys]    = useState([]);
  const [label,   setLabel]   = useState("");
  const [newKey,  setNewKey]  = useState("");
  const [loading, setLoading] = useState(false);
  const [err,     setErr]     = useState("");
  const { copy, copied } = useCopy();

  const load = useCallback(async () => {
    try { setKeys(await apiFetch("/keys", {}, token)); }
    catch (e) { setErr(e.message); }
  }, [token]);

  useEffect(() => { load(); }, [load]);

  async function create() {
    setErr(""); setLoading(true); setNewKey("");
    try {
      const data = await apiFetch("/keys", { method: "POST", body: JSON.stringify({ label }) }, token);
      setNewKey(data.api_key);
      setLabel("");
      load();
    } catch (e) { setErr(e.message); }
    finally { setLoading(false); }
  }

  async function revoke(id) {
    try {
      await apiFetch(`/keys/${id}`, { method: "DELETE" }, token);
      load();
    } catch (e) { setErr(e.message); }
  }

  return (
    <div className="card">
      <div className="card-title">🔑 API Keys</div>
      <div style={{ display: "flex", gap: 12, marginBottom: 16, flexWrap: "wrap" }}>
        <div className="field">
          <label>Label (optional)</label>
          <input value={label} onChange={e => setLabel(e.target.value)} placeholder="e.g. production" />
        </div>
        <div style={{ display: "flex", alignItems: "flex-end" }}>
          <button className="btn btn-primary" onClick={create} disabled={loading}>
            {loading && <span className="spinner" />}ISSUE KEY
          </button>
        </div>
      </div>
      {newKey && (
        <div className="alert alert-success" style={{ marginBottom: 14 }}>
          <strong>New key (copy now — not shown again):</strong>
          <div style={{ marginTop: 8, wordBreak: "break-all", fontFamily: "var(--mono)", fontSize: 12 }}>
            {newKey}
            <button className="copy-btn" onClick={() => copy(newKey)} style={{ marginLeft: 8 }}>
              {copied ? "✓" : "⧉"}
            </button>
          </div>
        </div>
      )}
      {err && <div className="alert alert-error">{err}</div>}
      {keys.length > 0 && (
        <table className="tbl">
          <thead>
            <tr><th>Label</th><th>Usage</th><th>Status</th><th>Created</th><th></th></tr>
          </thead>
          <tbody>
            {keys.map(k => (
              <tr key={k.id}>
                <td>{k.label || <span style={{ color: "var(--text-dim)" }}>—</span>}</td>
                <td>{k.usage}</td>
                <td><span className={`badge badge-${k.active ? "green" : "grey"}`}>{k.active ? "ACTIVE" : "REVOKED"}</span></td>
                <td style={{ color: "var(--text-dim)", fontSize: 12 }}>{new Date(k.created_at).toLocaleDateString()}</td>
                <td>
                  {k.active && (
                    <button className="btn btn-danger" style={{ padding: "4px 10px", fontSize: 11 }} onClick={() => revoke(k.id)}>
                      REVOKE
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {keys.length === 0 && <div style={{ color: "var(--text-dim)", fontSize: 13 }}>No keys issued yet.</div>}
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════
// Overview / Stats Panel
// ══════════════════════════════════════════════════════════════════════════
function OverviewPanel({ stats }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div className="stats-row">
        <div className="stat-chip">
          <div className="stat-val">{stats.generated}</div>
          <div className="stat-label">Strings Generated</div>
        </div>
        <div className="stat-chip" style={{ "--accent": "var(--accent3)" }}>
          <div className="stat-val" style={{ color: "var(--accent3)" }}>{stats.analyzed}</div>
          <div className="stat-label">Strings Analyzed</div>
        </div>
        <div className="stat-chip" style={{ "--accent": "var(--accent2)" }}>
          <div className="stat-val" style={{ color: "var(--accent2)" }}>{stats.apiCalls}</div>
          <div className="stat-label">Total API Calls</div>
        </div>
      </div>
      <div className="card">
        <div className="card-title">Quick Reference</div>
        <table className="tbl">
          <thead><tr><th>Profile</th><th>Max Marks</th><th>Zero-Width</th><th>Entropy</th></tr></thead>
          <tbody>
            {[
              ["safe",       3,   "no",  "0.20"],
              ["balanced",   10,  "no",  "0.50"],
              ["aggressive", 30,  "yes", "0.80"],
              ["chaotic",    100, "yes", "1.00"],
            ].map(([p, m, z, e]) => (
              <tr key={p}>
                <td><span className="badge badge-grey">{p}</span></td>
                <td>{m}</td>
                <td>{z}</td>
                <td>{e}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ══════════════════════════════════════════════════════════════════════════
// Root App
// ══════════════════════════════════════════════════════════════════════════
export default function App() {
  const [auth,    setAuth]  = useState(() => {
    try { return JSON.parse(sessionStorage.getItem("ude_auth") || "null"); } catch { return null; }
  });
  const [panel,  setPanel]  = useState("overview");
  const [stats,  setStats]  = useState({ generated: 0, analyzed: 0, apiCalls: 0 });

  function handleAuth(data) {
    sessionStorage.setItem("ude_auth", JSON.stringify(data));
    setAuth(data);
  }
  function logout() {
    sessionStorage.removeItem("ude_auth");
    setAuth(null);
  }
  function onStat(type, n = 1) {
    setStats(s => ({ ...s, [type]: (s[type] || 0) + n, apiCalls: s.apiCalls + 1 }));
  }

  const NAV = [
    { id: "overview",  icon: "◈", label: "Overview" },
    { id: "generate",  icon: "⚡", label: "Generate" },
    { id: "analyze",   icon: "🔍", label: "Analyze" },
    { id: "keys",      icon: "🔑", label: "API Keys" },
  ];

  if (!auth) return (
    <>
      <style>{CSS}</style>
      <AuthScreen onAuth={handleAuth} />
    </>
  );

  return (
    <>
      <style>{CSS}</style>
      <div className="shell">
        {/* ── Topbar ── */}
        <div className="topbar">
          <div className="topbar-logo">UNICODE<span>.</span>SAAS</div>
          <div className="topbar-spacer" />
          <div className="status-dot" title="API Online" />
          <div className="topbar-user">{auth.email} · {auth.role}</div>
          <button className="topbar-logout" onClick={logout}>LOGOUT</button>
        </div>

        {/* ── Sidebar ── */}
        <div className="sidebar">
          <div className="nav-section">Navigation</div>
          {NAV.map(n => (
            <div
              key={n.id}
              className={`nav-item${panel === n.id ? " active" : ""}`}
              onClick={() => setPanel(n.id)}
            >
              <span className="nav-icon">{n.icon}</span>
              {n.label}
            </div>
          ))}
        </div>

        {/* ── Main ── */}
        <div className="main">
          {panel === "overview"  && <OverviewPanel stats={stats} />}
          {panel === "generate"  && <GeneratePanel token={auth.token} onStat={onStat} />}
          {panel === "analyze"   && <AnalyzePanel  token={auth.token} />}
          {panel === "keys"      && <KeysPanel     token={auth.token} />}
        </div>
      </div>
    </>
  );
}
