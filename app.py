import os
import sqlite3
import hashlib
import json
import re
import warnings
from io import BytesIO
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
# Set the DB_PATH environment variable (e.g. /data/trustpaisa_crm.db) to keep the
# database on a persistent disk. Defaults to the app folder.
DB_PATH = Path(os.environ.get("DB_PATH") or (APP_DIR / "trustpaisa_crm.db"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

st.set_page_config(
    page_title="TrustPaisa Disposition CRM",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.stApp {
    background:
        radial-gradient(circle at 80% 8%, rgba(99,102,241,.22), transparent 28%),
        radial-gradient(circle at 42% 0%, rgba(34,211,238,.12), transparent 25%),
        radial-gradient(circle at 92% 70%, rgba(168,85,247,.12), transparent 30%),
        linear-gradient(135deg, #020617 0%, #07152e 45%, #030817 100%);
    color: #eef6ff;
}
.stApp:before {
    content: "";
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 0;
    opacity: .35;
    background-image:
        linear-gradient(rgba(56,189,248,.035) 1px, transparent 1px),
        linear-gradient(90deg, rgba(56,189,248,.035) 1px, transparent 1px);
    background-size: 46px 46px;
    mask-image: radial-gradient(circle at 70% 15%, black 0%, transparent 72%);
}
section[data-testid="stSidebar"] {
    background:
        radial-gradient(circle at 20% 10%, rgba(59,130,246,.16), transparent 28%),
        linear-gradient(180deg, #071329 0%, #030916 100%);
    border-right: 1px solid rgba(96,165,250,.18);
}
section[data-testid="stSidebar"] * { color: #e8f2ff; }

.tp-hero {
    position: relative;
    overflow: hidden;
    padding: 28px 32px;
    margin-bottom: 24px;
    border-radius: 24px;
    border: 1px solid rgba(96,165,250,.22);
    background:
        radial-gradient(circle at 82% 15%, rgba(99,102,241,.28), transparent 30%),
        radial-gradient(circle at 48% 0%, rgba(34,211,238,.16), transparent 24%),
        linear-gradient(135deg, rgba(13,34,68,.94), rgba(5,13,31,.94));
    box-shadow: 0 20px 60px rgba(0,0,0,.32), inset 0 1px rgba(255,255,255,.05);
}
.tp-hero h1 { margin:0; font-size:38px; font-weight:800; color:#f8fbff; }
.tp-hero p { margin:8px 0 0; color:#8fb4df; font-size:16px; }

div[data-testid="stMetric"] {
    background: linear-gradient(145deg, rgba(14,35,70,.92), rgba(6,17,37,.92));
    border: 1px solid rgba(96,165,250,.20);
    border-radius: 18px;
    padding: 18px 20px;
    box-shadow: 0 14px 35px rgba(0,0,0,.22);
}
div[data-testid="stMetricLabel"] {
    color:#86a9d1 !important;
    font-weight:700;
    text-transform:uppercase;
    letter-spacing:1px;
    font-size:12px;
}
div[data-testid="stMetricValue"] { color:#f7fbff !important; font-weight:800; }

div[data-testid="stDataFrame"] {
    border:1px solid rgba(96,165,250,.18);
    border-radius:18px;
    overflow:hidden;
    box-shadow:0 18px 50px rgba(0,0,0,.25);
}
.stButton > button {
    border-radius:11px;
    border:1px solid rgba(96,165,250,.28);
    background:linear-gradient(135deg,#172b54,#0b1935);
    color:#f2f8ff;
    font-weight:700;
}
.stButton > button:hover {
    border-color:#38bdf8;
    background:linear-gradient(135deg,#1c3970,#10244a);
    box-shadow:0 0 20px rgba(56,189,248,.13);
}
[data-testid="stFileUploader"] {
    border:1px dashed rgba(56,189,248,.30);
    border-radius:16px;
    background:rgba(7,20,43,.62);
}
[data-baseweb="select"] > div,
[data-testid="stTextInput"] input {
    background:rgba(7,17,36,.86) !important;
    color:#eef6ff !important;
    border-radius:10px !important;
}
[data-testid="stExpander"] {
    border:1px solid rgba(96,165,250,.16);
    border-radius:14px;
    background:rgba(8,19,40,.58);
}
h1,h2,h3 { color:#f7fbff !important; }
.tp-footer {
    text-align:center;
    margin-top:35px;
    padding:18px;
    color:#6f94bf;
    font-size:13px;
    border-top:1px solid rgba(96,165,250,.10);
}
</style>
""", unsafe_allow_html=True)


# ---------------------------
# Theme
# ---------------------------
st.markdown("""
<style>
.stApp {
    background:
      radial-gradient(circle at 10% 0%, rgba(14,165,233,.10), transparent 25%),
      radial-gradient(circle at 90% 5%, rgba(99,102,241,.10), transparent 25%),
      #08111f;
}
.block-container {max-width:1500px;padding:1rem 2rem 3rem;}
section[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#0b1728,#07101d);
    border-right:1px solid rgba(148,163,184,.15);
}
.hero {
    padding:22px 26px;
    border-radius:20px;
    background:linear-gradient(135deg,rgba(15,31,52,.98),rgba(18,34,58,.78));
    border:1px solid rgba(148,163,184,.15);
    box-shadow:0 20px 60px rgba(0,0,0,.22);
    margin-bottom:18px;
}
.hero h1 {margin:0;color:#f8fafc;font-size:31px;font-weight:850;}
.hero p {margin:5px 0 0;color:#94a3b8;}
.live {float:right;color:#6ee7b7;font-weight:800;font-size:12px;}
.kpi {
    padding:17px 18px;border-radius:16px;
    background:linear-gradient(145deg,#101d31,#0d192a);
    border:1px solid rgba(148,163,184,.15);
    min-height:108px;
}
.kpi .label {font-size:11px;color:#94a3b8;text-transform:uppercase;letter-spacing:.7px;font-weight:750;}
.kpi .value {font-size:28px;color:#f8fafc;font-weight:850;margin-top:8px;}
.kpi .small {font-size:11px;color:#64748b;margin-top:3px;}
.panel {
    background:rgba(15,29,48,.72);
    border:1px solid rgba(148,163,184,.13);
    border-radius:17px;padding:18px;margin-top:15px;
}
h2,h3,h4 {color:#f8fafc;}
div[data-testid="stMetric"] {
    background:#101d31!important;
    border:1px solid rgba(148,163,184,.15)!important;
    border-radius:14px!important;
}
div[data-testid="stMetricLabel"] {color:#94a3b8!important;}
div[data-testid="stMetricValue"] {color:#f8fafc!important;font-weight:850!important;}
.stDownloadButton button {
    background:linear-gradient(135deg,#0284c7,#4f46e5);
    color:white;border:0;border-radius:10px;font-weight:800;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
/* ===== TrustPaisa Premium UI Layer ===== */
:root{--tp-blue:#38bdf8;--tp-purple:#8b5cf6;--tp-green:#34d399;--tp-text:#f8fafc;--tp-muted:#8da3bd;}
.block-container{max-width:1580px!important;padding:1.25rem 2rem 4rem!important;}
.tp-module{position:relative;overflow:hidden;margin:4px 0 18px;padding:20px 24px;border:1px solid rgba(96,165,250,.18);border-radius:18px;background:linear-gradient(135deg,rgba(16,35,61,.96),rgba(8,19,35,.96));box-shadow:0 14px 42px rgba(0,0,0,.22),inset 0 1px rgba(255,255,255,.035);}
.tp-module:after{content:"";position:absolute;width:180px;height:180px;right:-70px;top:-90px;border-radius:50%;background:radial-gradient(circle,rgba(56,189,248,.16),transparent 68%);}
.tp-module .icon{font-size:26px;margin-right:10px;vertical-align:middle;}
.tp-module h2{display:inline;margin:0;font-size:28px;font-weight:850;letter-spacing:-.3px;}
.tp-module p{margin:7px 0 0 40px;color:var(--tp-muted);font-size:13px;}
.tp-chip{display:inline-block;margin-top:12px;margin-right:6px;padding:5px 9px;border-radius:999px;background:rgba(56,189,248,.08);border:1px solid rgba(56,189,248,.16);color:#9bdcff;font-size:11px;font-weight:750;}
.tp-section{display:flex;align-items:center;justify-content:space-between;gap:15px;margin:20px 0 10px;padding:0 2px;}
.tp-section-title{font-size:17px;font-weight:800;color:#f8fafc;}
.tp-section-sub{font-size:11px;color:#7188a3;}
.tp-export{margin:12px 0 16px;padding:12px 14px;border-radius:14px;background:linear-gradient(135deg,rgba(14,33,58,.85),rgba(9,20,37,.85));border:1px solid rgba(56,189,248,.14);}
.tp-export-title{font-size:12px;font-weight:800;color:#cfe8ff;margin-bottom:7px;letter-spacing:.2px;}
.stDownloadButton button{min-height:42px!important;border-radius:11px!important;background:linear-gradient(135deg,#0284c7,#4f46e5)!important;border:1px solid rgba(125,211,252,.22)!important;box-shadow:0 8px 24px rgba(2,132,199,.18)!important;font-weight:800!important;}
.stDownloadButton button:hover{transform:translateY(-1px);box-shadow:0 12px 30px rgba(56,189,248,.22)!important;}
div[data-testid="stDataFrame"]{border:1px solid rgba(148,163,184,.14)!important;border-radius:14px!important;overflow:hidden!important;box-shadow:0 12px 35px rgba(0,0,0,.18)!important;}
.kpi{position:relative;overflow:hidden;transition:.18s ease;}
.kpi:hover{transform:translateY(-2px);border-color:rgba(56,189,248,.32);}
.kpi:after{content:"";position:absolute;right:-28px;bottom:-38px;width:95px;height:95px;border-radius:50%;background:radial-gradient(circle,rgba(56,189,248,.11),transparent 70%);}
section[data-testid="stSidebar"] .stRadio label{border-radius:10px;padding:4px 8px;transition:.15s ease;}
section[data-testid="stSidebar"] .stRadio label:hover{background:rgba(56,189,248,.07);}
section[data-testid="stSidebar"] .stButton button{border-radius:10px;}
[data-testid="stForm"]{border:1px solid rgba(148,163,184,.13);border-radius:16px;background:rgba(8,20,36,.45);padding:8px 12px;}
.tp-status{display:inline-flex;align-items:center;gap:6px;padding:5px 9px;border-radius:999px;background:rgba(52,211,153,.08);border:1px solid rgba(52,211,153,.18);color:#8ef0c7;font-size:11px;font-weight:800;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
/* ===== Premium TrustPaisa Login + Global Polish ===== */
.hero{position:relative;max-width:760px;margin:70px auto 22px;padding:34px 38px;border-radius:26px;border:1px solid rgba(125,211,252,.22);background:linear-gradient(145deg,rgba(15,36,67,.97),rgba(5,15,30,.98));box-shadow:0 30px 90px rgba(0,0,0,.42),inset 0 1px rgba(255,255,255,.07);overflow:hidden;text-align:left;}
.hero:before{content:"";position:absolute;inset:-2px;background:radial-gradient(circle at 88% 10%,rgba(56,189,248,.22),transparent 25%),radial-gradient(circle at 12% 95%,rgba(139,92,246,.14),transparent 28%);pointer-events:none;}
.hero>*{position:relative;z-index:1;}
.tp-logo{width:64px;height:64px;border-radius:18px;display:flex;align-items:center;justify-content:center;margin-bottom:18px;background:linear-gradient(145deg,#38bdf8,#4f46e5 58%,#7c3aed);box-shadow:0 14px 35px rgba(59,130,246,.30),inset 0 1px rgba(255,255,255,.35);font-size:25px;font-weight:950;letter-spacing:-1px;color:white;}
.tp-brand-line{display:flex;align-items:center;gap:10px;margin-bottom:8px;color:#8da3bd;font-size:11px;font-weight:850;text-transform:uppercase;letter-spacing:1.6px;}
.tp-brand-dot{width:7px;height:7px;border-radius:50%;background:#34d399;box-shadow:0 0 14px #34d399;}
.hero h1{margin:0!important;font-size:38px!important;line-height:1.12!important;font-weight:900!important;letter-spacing:-1px;color:#f8fafc!important;}
.hero p{margin:10px 0 0!important;color:#91b3d8!important;font-size:15px!important;}
.tp-login-shell{max-width:760px;margin:0 auto 22px;padding:24px 28px 20px;border-radius:22px;border:1px solid rgba(148,163,184,.16);background:linear-gradient(145deg,rgba(7,19,36,.88),rgba(3,10,22,.94));box-shadow:0 22px 70px rgba(0,0,0,.30);}
.tp-login-title{font-size:13px;font-weight:850;color:#dcecff;margin-bottom:15px;letter-spacing:.3px;}
.tp-login-note{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:14px;color:#647b97;font-size:11px;}
.tp-secure{color:#8ef0c7;font-weight:800;}
.tp-security-bar{max-width:760px;margin:0 auto;text-align:center;color:#617895;font-size:11px;}
.tp-footer{border-top:1px solid rgba(148,163,184,.10);margin-top:35px;padding:22px 0;text-align:center;color:#7188a3;font-size:11px;}
div[data-testid="stForm"]:has(input){border-radius:20px!important;border:0!important;background:transparent!important;padding:0!important;box-shadow:none!important;}
div[data-testid="stForm"] input{background:rgba(10,24,44,.92)!important;border:1px solid rgba(96,165,250,.18)!important;border-radius:12px!important;color:#f8fafc!important;min-height:48px!important;}
div[data-testid="stForm"] input:focus{border-color:rgba(56,189,248,.55)!important;box-shadow:0 0 0 3px rgba(56,189,248,.08)!important;}
div[data-testid="stForm"] label{color:#b8cbe2!important;font-weight:750!important;}
div[data-testid="stForm"] button{min-height:48px!important;border-radius:12px!important;background:linear-gradient(135deg,#0284c7,#4f46e5)!important;border:1px solid rgba(125,211,252,.28)!important;color:white!important;font-weight:850!important;box-shadow:0 10px 28px rgba(37,99,235,.22)!important;}
div[data-testid="stForm"] button:hover{transform:translateY(-1px);box-shadow:0 14px 35px rgba(56,189,248,.26)!important;}
</style>
""", unsafe_allow_html=True)


# ---------------------------
# Design v2 : Aurora Glass layer (overrides earlier theme blocks)
# ---------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap');
:root{
  --g1:#38bdf8; --g2:#6366f1; --g3:#a855f7; --g4:#34d399; --warn:#fbbf24; --bad:#fb7185;
  --ink:#f1f7ff; --ink2:#9db4d3; --ink3:#647b97;
  --glass:rgba(13,27,48,.62); --glass2:rgba(9,19,36,.78); --line:rgba(125,170,230,.16);
}
html, body, [class*="css"], .stApp, button, input, textarea, select{font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif!important;}
.stApp{
  background:
    radial-gradient(1200px 600px at 85% -10%, rgba(99,102,241,.26), transparent 60%),
    radial-gradient(900px 500px at 5% 0%, rgba(56,189,248,.16), transparent 55%),
    radial-gradient(800px 600px at 60% 110%, rgba(168,85,247,.14), transparent 60%),
    #050b18 !important;
  background-attachment:fixed!important;
}
.stApp:after{content:"";position:fixed;inset:-20%;pointer-events:none;z-index:0;opacity:.55;
  background:conic-gradient(from 0deg at 70% 20%, transparent 0 55%, rgba(56,189,248,.07) 65%, transparent 75%, rgba(168,85,247,.06) 88%, transparent);
  animation:tpSpin 60s linear infinite;}
@keyframes tpSpin{to{transform:rotate(360deg)}}
@keyframes tpRise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes tpPulse{0%,100%{box-shadow:0 0 0 0 rgba(52,211,153,.5)}50%{box-shadow:0 0 0 6px rgba(52,211,153,0)}}
@keyframes tpShine{to{background-position:200% center}}
header[data-testid="stHeader"]{background:transparent!important;}
.block-container{animation:tpRise .45s ease both;position:relative;z-index:1;}
::-webkit-scrollbar{width:10px;height:10px}
::-webkit-scrollbar-thumb{background:linear-gradient(180deg,#27406b,#1b2d4d);border-radius:10px;border:2px solid #07101f}
::-webkit-scrollbar-track{background:transparent}

/* Sidebar */
section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,rgba(9,19,38,.96),rgba(4,9,20,.98))!important;
  border-right:1px solid var(--line)!important; backdrop-filter:blur(14px);}
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3{
  font-size:13px!important;text-transform:uppercase;letter-spacing:1.4px;color:var(--ink2)!important;font-weight:800!important;margin-top:.4rem;}
section[data-testid="stSidebar"] div[role="radiogroup"]{gap:3px;}
section[data-testid="stSidebar"] div[role="radiogroup"] label{
  border:1px solid transparent;border-radius:12px!important;padding:8px 12px!important;transition:all .18s ease;width:100%;}
section[data-testid="stSidebar"] div[role="radiogroup"] label:hover{background:rgba(56,189,248,.08)!important;border-color:rgba(56,189,248,.2);transform:translateX(2px);}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked){
  background:linear-gradient(135deg,rgba(56,189,248,.20),rgba(99,102,241,.22))!important;
  border-color:rgba(125,211,252,.38);box-shadow:0 6px 22px rgba(56,189,248,.12), inset 0 1px rgba(255,255,255,.06);}
section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p{color:#fff!important;font-weight:800!important;}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:var(--ink3)!important;font-size:11.5px!important;}

/* Hero / module headers */
.hero{background:linear-gradient(135deg,rgba(14,32,62,.92),rgba(7,15,32,.92))!important;border:1px solid var(--line)!important;
  backdrop-filter:blur(16px);box-shadow:0 30px 80px rgba(0,0,0,.45), inset 0 1px rgba(255,255,255,.06)!important;}
.hero h1{background:linear-gradient(90deg,#fff,#a5d8ff 40%,#c4b5fd 70%,#fff);background-size:200% auto;-webkit-background-clip:text;background-clip:text;color:transparent!important;animation:tpShine 8s linear infinite;}
.tp-module{background:linear-gradient(135deg,rgba(15,32,60,.78),rgba(8,17,33,.82))!important;border:1px solid var(--line)!important;
  backdrop-filter:blur(14px);border-radius:20px!important;padding:22px 28px!important;box-shadow:0 18px 50px rgba(0,0,0,.30), inset 0 1px rgba(255,255,255,.05)!important;}
.tp-module:before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:4px;border-radius:0 6px 6px 0;background:linear-gradient(180deg,var(--g1),var(--g2),var(--g3));}
.tp-module h2{background:linear-gradient(90deg,#fff,#b8dcff);-webkit-background-clip:text;background-clip:text;color:transparent!important;letter-spacing:-.5px!important;}
.tp-chip{background:linear-gradient(135deg,rgba(56,189,248,.12),rgba(99,102,241,.12))!important;border:1px solid rgba(125,170,255,.26)!important;letter-spacing:.8px;}
.tp-section{border-bottom:1px solid var(--line);padding-bottom:8px!important;margin-top:26px!important;}
.tp-section-title{font-size:18px!important;letter-spacing:-.2px;}
.tp-section-title:before{content:"";display:inline-block;width:8px;height:8px;margin-right:10px;border-radius:3px;background:linear-gradient(135deg,var(--g1),var(--g3));box-shadow:0 0 12px rgba(99,102,241,.7);}

/* KPI cards */
.kpi{border:1px solid transparent!important;border-radius:18px!important;min-height:118px!important;
  background:linear-gradient(160deg,#0f1f38,#0a1425) padding-box, linear-gradient(135deg,rgba(56,189,248,.55),rgba(99,102,241,.30),rgba(52,211,153,.30)) border-box!important;
  box-shadow:0 16px 40px rgba(0,0,0,.28)!important;animation:tpRise .5s ease both;}
.kpi:hover{transform:translateY(-4px)!important;box-shadow:0 24px 56px rgba(56,189,248,.14)!important;}
.kpi .label{color:var(--ink2)!important;letter-spacing:1.1px!important;}
.kpi .value{font-size:30px!important;background:linear-gradient(90deg,#fff,#b6e3ff);-webkit-background-clip:text;background-clip:text;color:transparent!important;font-variant-numeric:tabular-nums;}
.kpi .small{color:var(--ink3)!important;}
div[data-testid="stMetric"]{border:1px solid transparent!important;border-radius:16px!important;
  background:linear-gradient(160deg,#0f1f38,#0a1425) padding-box, linear-gradient(135deg,rgba(56,189,248,.40),rgba(99,102,241,.22)) border-box!important;
  box-shadow:0 12px 32px rgba(0,0,0,.24)!important;transition:transform .18s ease;}
div[data-testid="stMetric"]:hover{transform:translateY(-3px);}
div[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;}

/* Pipeline strip (4 dumps status) */
.tp-pipe{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:0 0 20px;}
.tp-pipe-item{display:flex;align-items:center;gap:12px;padding:13px 16px;border-radius:16px;background:var(--glass);border:1px solid var(--line);backdrop-filter:blur(10px);transition:all .18s ease;}
.tp-pipe-item:hover{border-color:rgba(56,189,248,.4);transform:translateY(-2px);}
.tp-pipe-ico{width:38px;height:38px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:18px;background:linear-gradient(135deg,rgba(56,189,248,.18),rgba(99,102,241,.20));}
.tp-pipe-name{font-size:10.5px;font-weight:800;letter-spacing:1.2px;text-transform:uppercase;color:var(--ink2);}
.tp-pipe-val{font-size:20px;font-weight:850;color:var(--ink);font-variant-numeric:tabular-nums;line-height:1.15;}
.tp-pipe-dot{margin-left:auto;width:9px;height:9px;border-radius:50%;background:var(--g4);animation:tpPulse 2.2s infinite;}
.tp-pipe-dot.off{background:var(--warn);animation:none;box-shadow:0 0 10px rgba(251,191,36,.6);}

/* Health check badges */
.tp-badge{display:inline-block;padding:3px 10px;border-radius:999px;font-size:11px;font-weight:800;letter-spacing:.4px;}
.tp-badge.ok{background:rgba(52,211,153,.12);color:#6ee7b7;border:1px solid rgba(52,211,153,.3);}
.tp-badge.warn{background:rgba(251,191,36,.12);color:#fcd34d;border:1px solid rgba(251,191,36,.3);}
.tp-badge.bad{background:rgba(251,113,133,.12);color:#fda4af;border:1px solid rgba(251,113,133,.3);}

/* Tables, inputs, buttons, expanders, tabs */
div[data-testid="stDataFrame"]{border-radius:16px!important;border:1px solid var(--line)!important;box-shadow:0 16px 44px rgba(0,0,0,.26)!important;}
.stButton>button, .stDownloadButton>button{border-radius:12px!important;font-weight:800!important;letter-spacing:.2px;transition:all .18s ease!important;}
.stButton>button:hover{transform:translateY(-1px);box-shadow:0 10px 30px rgba(56,189,248,.20)!important;}
.stButton>button:active{transform:scale(.98);}
[data-baseweb="select"]>div, [data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stDateInput"] input{
  border-radius:12px!important;border:1px solid var(--line)!important;background:rgba(7,16,32,.85)!important;}
[data-baseweb="select"]>div:focus-within, [data-testid="stTextInput"] input:focus{border-color:rgba(56,189,248,.6)!important;box-shadow:0 0 0 3px rgba(56,189,248,.10)!important;}
[data-testid="stFileUploader"]{border:1.5px dashed rgba(56,189,248,.32)!important;border-radius:16px!important;background:rgba(7,18,38,.55)!important;transition:all .2s ease;}
[data-testid="stFileUploader"]:hover{border-color:rgba(56,189,248,.7)!important;background:rgba(10,26,52,.7)!important;}
[data-testid="stExpander"]{border:1px solid var(--line)!important;border-radius:16px!important;background:var(--glass)!important;backdrop-filter:blur(8px);}
button[data-baseweb="tab"]{border-radius:12px 12px 0 0!important;font-weight:750!important;color:var(--ink2)!important;}
button[data-baseweb="tab"][aria-selected="true"]{color:#fff!important;background:linear-gradient(180deg,rgba(56,189,248,.14),transparent)!important;}
div[data-baseweb="tab-highlight"]{background:linear-gradient(90deg,var(--g1),var(--g3))!important;height:3px!important;border-radius:3px;}
[data-testid="stAlert"]{border-radius:14px!important;border:1px solid var(--line)!important;backdrop-filter:blur(8px);}
hr{border-color:var(--line)!important;}
.tp-footer{color:var(--ink3)!important;}
@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important;}}
</style>
""", unsafe_allow_html=True)

# ---------------------------
# Database
# ---------------------------
def db():
    return sqlite3.connect(DB_PATH)

def init_db():
    with db() as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
        con.execute("PRAGMA temp_store=MEMORY")
        con.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT UNIQUE,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            team TEXT DEFAULT '',
            process TEXT DEFAULT '',
            active INTEGER DEFAULT 1,
            created_at TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS login_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            login_at TEXT,
            success INTEGER
        )
        """)
        # Backward-compatible migration for older CRM databases.
        # CREATE TABLE IF NOT EXISTS does not update an existing table's columns.
        login_log_columns = {
            row[1] for row in con.execute("PRAGMA table_info(login_log)").fetchall()
        }
        for column_name, column_type in (
            ("username", "TEXT"),
            ("login_at", "TEXT"),
            ("success", "INTEGER DEFAULT 0"),
        ):
            if column_name not in login_log_columns:
                con.execute(
                    f"ALTER TABLE login_log ADD COLUMN {column_name} {column_type}"
                )
        con.execute("""
        CREATE TABLE IF NOT EXISTS import_log(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            imported_at TEXT,
            file_name TEXT,
            rows_imported INTEGER,
            sheet_name TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS crm_cases(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_key TEXT UNIQUE,
            timestamp TEXT,
            email TEXT,
            loan_id TEXT,
            status TEXT,
            status2 TEXT,
            disposition TEXT,
            disposition_group TEXT,
            ptp_date TEXT,
            remark TEXT,
            agent_name TEXT,
            source_sheet TEXT,
            imported_at TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS allocations(
            loan_id TEXT PRIMARY KEY,
            customer_name TEXT,
            user_id TEXT,
            total_debt REAL DEFAULT 0,
            amount_to_pay REAL DEFAULT 0,
            next_payment_amount REAL DEFAULT 0,
            last_payment_amount REAL DEFAULT 0,
            dpd REAL DEFAULT 0,
            last_payment_date TEXT,
            last_contact_date TEXT,
            last_ptp_date TEXT,
            agent_name TEXT,
            email TEXT,
            product_type TEXT,
            allocation_date TEXT,
            source_file TEXT,
            imported_at TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_key TEXT UNIQUE,
            loan_id TEXT,
            customer_name TEXT,
            agent_name TEXT,
            paid_date TEXT,
            paid_amount REAL DEFAULT 0,
            payment_status TEXT,
            transaction_id TEXT,
            period_type TEXT,
            period_label TEXT,
            source_file TEXT,
            imported_at TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS pd_dialer_calls(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            record_key TEXT UNIQUE,
            loan_id TEXT DEFAULT '',
            phone_number TEXT,
            mobile_norm TEXT,
            report_date TEXT,
            call_start_date TEXT,
            agent TEXT,
            agent_full_name TEXT,
            call_type TEXT,
            call_status TEXT,
            disposition_type TEXT,
            disposition TEXT,
            source_file TEXT,
            imported_at TEXT
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS removed_cases(
            loan_id TEXT PRIMARY KEY,
            customer_name TEXT DEFAULT '',
            mobile_phone TEXT DEFAULT '',
            removed_date TEXT DEFAULT '',
            source_file TEXT DEFAULT '',
            payload_json TEXT DEFAULT '{}',
            imported_at TEXT
        )
        """)
        # Safe migration for databases created before mobile-number mapping.
        alloc_cols = {r[1] for r in con.execute("PRAGMA table_info(allocations)").fetchall()}
        if "mobile_phone" not in alloc_cols:
            con.execute("ALTER TABLE allocations ADD COLUMN mobile_phone TEXT DEFAULT ''")

init_db()

# ---------------------------
# Authentication / RBAC
# ---------------------------
ROLES = ["Admin", "Manager", "TL", "QA", "Agent"]

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def get_admin_password():
    """Initial admin password comes from Streamlit secrets or an environment
    variable. It is never stored in the source code."""
    try:
        pw = st.secrets.get("ADMIN_PASSWORD", "")
    except Exception:
        pw = ""
    return pw or os.environ.get("ADMIN_PASSWORD", "")

def seed_admin():
    with db() as con:
        row = con.execute(
            "SELECT id FROM users WHERE username=?", ("admin",)
        ).fetchone()
        if row is None:
            admin_pw = get_admin_password()
            if not admin_pw:
                st.error(
                    "Setup required: no admin account exists yet. Set "
                    "ADMIN_PASSWORD (Render: Environment tab; Streamlit Cloud: "
                    "Secrets), then redeploy or reboot the app."
                )
                st.stop()
            con.execute("""
                INSERT INTO users(
                    employee_id,name,username,password_hash,role,team,process,active,created_at
                ) VALUES(?,?,?,?,?,?,?,?,?)
            """, (
                "ADMIN001", "System Administrator", "admin",
                hash_password(admin_pw), "Admin", "All", "All", 1,
                datetime.now().isoformat(timespec="seconds")
            ))

def authenticate(username, password):
    username = username.strip()
    with db() as con:
        row = con.execute("""
            SELECT id,employee_id,name,username,role,team,process,active
            FROM users
            WHERE username=? AND password_hash=? AND active=1
        """, (username, hash_password(password))).fetchone()

        con.execute(
            "INSERT INTO login_log(username,login_at,success) VALUES(?,?,?)",
            (username, datetime.now().isoformat(timespec="seconds"), int(row is not None))
        )

    if row is None:
        return None

    keys = ["id","employee_id","name","username","role","team","process","active"]
    return dict(zip(keys, row))

def logout():
    st.session_state.pop("authenticated", None)
    st.session_state.pop("user", None)
    st.session_state["crm_data_loaded"] = False
    st.session_state.pop("crm_import_sheet", None)
    st.rerun()

seed_admin()

# ---------------------------
# Login screen
# ---------------------------
if not st.session_state.get("authenticated", False):
    st.markdown("""
    <div class="hero">
      <div class="tp-logo">TP</div>
      <div class="tp-brand-line"><span class="tp-brand-dot"></span> TRUSTPAISA • SECURE COLLECTION OPERATIONS</div>
      <h1>TrustPaisa Disposition CRM</h1>
      <p>Premium Collection Intelligence Portal • MIS • Productivity • Recovery • Customer 360</p>
    </div>
    <div class="tp-login-shell">
      <div class="tp-login-title">🔐 Authorized User Access</div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        username = st.text_input("Username", value="", placeholder="Enter your CRM username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")
        submitted = st.form_submit_button("🔐  Sign in to CRM", use_container_width=True)

    st.markdown("""
      <div class="tp-login-note"><span>Protected access • Role-based permissions</span><span class="tp-secure">● Secure Session</span></div>
    </div>
    <div class="tp-security-bar">TrustPaisa Disposition CRM • Production Collection MIS • Authorized Personnel Only</div>
    """, unsafe_allow_html=True)

    if submitted:
        user = authenticate(username, password)
        if user:
            st.session_state["authenticated"] = True
            st.session_state["user"] = user
            st.rerun()
        else:
            st.error("Invalid username/password or inactive account.")

    st.stop()

user = st.session_state["user"]

# ---------------------------
# Data logic
# ---------------------------
NON_CONNECTED = {
    "no answer","no answer call","not answered","not answer","busy",
    "switched-off","switched off","not reachable","unreachable",
    "disconnect","disconnected","call disconnected","no incoming calls",
    "call forwarding","left message","ivr bot","invalid number",
    "number not in service"
}

def _norm_text(value):
    if pd.isna(value):
        return ""
    return " ".join(str(value).strip().lower().replace("_", " ").split())

def is_connected_row(row):
    """
    TrustPaisa connectivity logic:
    1) Respect an explicit Connected/Non-Connected value in Status or Status 2.
    2) Otherwise infer connectivity from the disposition.
       PTP/payment/follow-up/customer-response dispositions are connected;
       known unanswered/busy/disconnected dispositions are non-connected.
    """
    status = _norm_text(row.get("Status", row.get("status", "")))
    status2 = _norm_text(row.get("Status 2", row.get("status2", "")))
    disp = _norm_text(row.get("Disposition", row.get("disposition", "")))

    explicit = {status, status2}
    if "connected" in explicit:
        return True
    if any(v in {"non-connected", "non connected", "not connected", "disconnected"} for v in explicit):
        return False

    if disp in NON_CONNECTED:
        return False

    # These are customer-contact outcomes and therefore count as connected.
    connected_dispositions = {
        "ptp","bptp","b - ptp","broken ptp","f-ptp","f - ptp","full ptp",
        "call back","callback","call-back","full paid","full payment",
        "partial paid","partial payment","pay later","paylater","rtp",
        "already paid","paid during call","partially paid","promise to pay",
        "broken ptp","dispute","customer expired","language barrier"
    }
    if disp in connected_dispositions:
        return True

    # If there is a non-empty disposition and it is not a known
    # non-connected outcome, treat it as a connected interaction.
    return bool(disp) and disp not in NON_CONNECTED

def connected_flags(status, status2, disp):
    """Vectorised version of is_connected_row (same rules, ~100x faster on big data)."""
    def _n(s):
        return (pd.Series(s).fillna("").astype(str).str.strip().str.lower()
                .str.replace("_", " ", regex=False).str.split().str.join(" "))
    st_, st2, d = _n(status), _n(status2), _n(disp)
    non_vals = {"non-connected", "non connected", "not connected", "disconnected"}
    explicit_conn = (st_ == "connected") | (st2 == "connected")
    explicit_non = st_.isin(non_vals) | st2.isin(non_vals)
    return explicit_conn | (~explicit_non & ~d.isin(NON_CONNECTED) & (d != ""))

def disposition_group(value):
    x = "" if pd.isna(value) else " ".join(str(value).strip().lower().replace("_", " ").split())
    if x in {"b ptp", "b-ptp", "b- ptp", "b -ptp"}:
        x = "b - ptp"
    if x in {"f ptp", "f-ptp", "f- ptp", "f -ptp"}:
        x = "f - ptp"
    if x == "ptp":
        return "PTP"
    if x in {"b - ptp","bptp","broken ptp"}:
        return "BPTP"
    if x in {"f - ptp","fptp","full ptp"}:
        return "F-PTP"
    if x in {"call back","callback","call-back"}:
        return "Call Back"
    if x in {"full paid","full payment"}:
        return "Full Paid"
    if x in {"partial paid","partial payment"}:
        return "Partial Paid"
    if x in {"pay later","paylater"}:
        return "Pay Later"
    if x == "rtp":
        return "RTP"
    if x in NON_CONNECTED:
        return "Non-Connected"
    if x == "other":
        return "Other"
    return str(value).strip() if not pd.isna(value) else "Blank"

# ---------------------------
# Robust file reading / header mapping
# ---------------------------
def _hkey(value):
    """Normalise a header: lower-case, letters+digits only ('Status-1' -> 'status1')."""
    return "".join(ch for ch in str(value).lower() if ch.isalnum())

def _clean_id_series(s):
    """Loan IDs as clean text: no NaN, no spaces, no trailing '.0' from Excel floats."""
    s = s.copy()
    s = s.where(s.notna(), "")
    s = s.astype(str).str.strip()
    s = s.str.replace(r"\.0+$", "", regex=True)
    return s.where(~s.str.lower().isin(["nan", "none", "nat", "null"]), "")

DISP_ALIASES = {
    "Timestamp": ["Timestamp", "Time Stamp", "Date Time", "DateTime", "Call Date Time",
                  "Call Time", "Call Date", "Created At", "Created On", "Response Time", "AW@", "AW", "ll"],
    "Email Address": ["Email Address", "Email Address*", "Email*", "Email", "Email ID", "EmailID",
                      "Agent Email", "Agent Email ID"],
    "Loan ID": ["Loan ID", "Loan ID*", "Loan_ID", "LoanID", "Loan Number", "Loan_number", "Loan No",
                "Loan No.", "Loan Id", "Account Number", "Account No"],
    "Status": ["Status", "Status-1", "Status 1", "Status1", "Call Status", "Connected Status"],
    "Status 2": ["Status 2", "Status-2", "Status2", "Sub Status", "Status Two"],
    "Disposition": ["Disposition", "Disposition*", "Dispostion", "Dispositon", "Dispo", "Call Disposition",
                    "Disposition Name", "Disposition Code", "Final Disposition"],
    "PTP Date": ["PTP Date", "PTP_Date", "Promise Date", "Promise To Pay Date", "PTP Date*", "Next PTP Date"],
    "New Collection Remark": ["New Collection Remark", "Collection Remark", "Collection Remarks", "Remarks",
                              "Remark", "New Remark", "Comments", "Comment", "Notes"],
    "Agent Name": ["Agent Name", "Agent", "Agent Name*", "Agent Full Name", "Collector", "Collector Name",
                   "Caller Name", "Executive", "Executive Name"],
}
DISP_REQUIRED = ["Timestamp", "Loan ID", "Disposition", "Agent Name"]

ALLOC_ALIASES = {
    "loan_id": ["Loan_number", "Loan Number", "Loan ID", "Loan_ID", "LoanID", "Loan No", "Account Number", "loan_id"],
    "customer_name": ["Name_customer", "Customer Name", "Customer", "Name"],
    "user_id": ["User ID", "UserID", "User_ID", "Customer ID"],
    "total_debt": ["Total Debt", "Total Outstanding", "Outstanding", "POS", "Total Due"],
    "amount_to_pay": ["Amount to Pay", "Amount To Pay", "Amount_to_Pay", "Pay Amount"],
    "next_payment_amount": ["Next payment amount", "Next Payment Amount", "Next Payment"],
    "last_payment_amount": ["Last Payment Amount", "Last Paid Amount"],
    "dpd": ["Current DPD", "DPD", "Days Past Due", "Overdue Days"],
    "last_payment_date": ["Last Payment Date", "Last Paid Date"],
    "last_contact_date": ["Last Contact Date", "Last Contacted Date"],
    "last_ptp_date": ["Last PTP Date", "Last PTP"],
    "email": ["Email", "Email Address", "Email ID"],
    "product_type": ["Product type", "Product Type", "Product"],
    "allocation_date": ["Receive date", "Receive Date", "Allocation Receive Date", "Allocation Date", "Allocated Date", "Allocation_date", "Send to Agency Date"],
    "agent_name": ["Agent Name", "Agent", "Collector", "Assigned To", "Allocated To", "Executive", "Caller"],
    "mobile_phone": ["mobile_phone", "Mobile Number", "Phone Number", "Mobile", "Contact Number",
                     "Mobile Phone", "Customer Mobile", "Phone"],
}

def _flatten_aliases(*alias_maps):
    keys = set()
    for m in alias_maps:
        for names in m.values():
            for n in names:
                k = _hkey(n)
                if k:
                    keys.add(k)
    return keys

DISP_HINTS = _flatten_aliases(DISP_ALIASES)
ALLOC_HINTS = _flatten_aliases(ALLOC_ALIASES)
PAYMENT_HINTS = {_hkey(x) for x in [
    "Loan ID", "Loan_number", "Loan Number", "Paid Amount", "Payment Amount", "Amount Paid", "Paid Date",
    "Payment Date", "Transaction ID", "Customer Name", "Agent Name", "Payment Status", "Collected Amount"]}
REMOVED_HINTS = {_hkey(x) for x in [
    "Loan_number", "Loan Number", "Loan ID", "Name_customer", "Customer Name", "mobile_phone",
    "Mobile Number", "DATE", "Removed Date", "Removal Date"]}

def _sniff_sep(data, enc):
    """Guess the delimiter from the first lines (fast; avoids the slow python parser)."""
    try:
        head = data[:200000].decode(enc, errors="ignore").splitlines()[:30]
    except Exception:
        return ","
    best, best_n = ",", 0
    for cand in (",", "\t", ";", "|"):
        counts = [ln.count(cand) for ln in head if ln.strip()]
        if counts and min(counts) > 0 and min(counts) > best_n:
            best, best_n = cand, min(counts)
    return best

def _decode_csv_bytes(data):
    last = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
        try:
            sep = _sniff_sep(data, enc)
            try:
                return pd.read_csv(BytesIO(data), header=None, dtype=object, sep=sep,
                                   engine="c", encoding=enc, skip_blank_lines=True)
            except pd.errors.ParserError:
                try:
                    return pd.read_csv(BytesIO(data), header=None, dtype=object, sep=sep,
                                       engine="c", encoding=enc, on_bad_lines="skip")
                except Exception:
                    return pd.read_csv(BytesIO(data), header=None, dtype=object, sep=None,
                                       engine="python", encoding=enc, on_bad_lines="skip")
        except UnicodeDecodeError as exc:
            last = exc
    raise last or ValueError("Could not decode CSV")

def _header_score(raw, i, hints):
    vals = [_hkey(v) for v in raw.iloc[i].tolist() if not pd.isna(v)]
    if hints:
        return sum(1 for v in vals if v in hints)
    return len(vals)

def _pick_header_row(raw, hints, max_scan=25):
    n = min(max_scan, len(raw))
    if n == 0:
        return 0
    scores = [_header_score(raw, i, hints) for i in range(n)]
    if hints:
        best = max(scores)
        return scores.index(best) if best >= 2 else 0
    widest = max(scores)
    for i, sc in enumerate(scores):
        if widest and sc >= 0.6 * widest:
            return i
    return 0

def _frame_from_raw(raw, hints):
    """raw: header=None frame -> clean DataFrame with detected header row."""
    raw = raw.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
    if raw.empty:
        return pd.DataFrame()
    h = _pick_header_row(raw, hints)
    header, seen = [], {}
    for j, v in enumerate(raw.iloc[h].tolist()):
        name = f"Unnamed_{j}" if pd.isna(v) or str(v).strip() == "" else " ".join(str(v).split())
        if name in seen:
            seen[name] += 1
            name = f"{name}.{seen[name]}"
        else:
            seen[name] = 0
        header.append(name)
    data = raw.iloc[h + 1:].copy()
    data.columns = header
    data = data.dropna(how="all").reset_index(drop=True)
    return data.infer_objects()

def _read_table(uploaded, hints=None, pick_best_sheet=False):
    """Read xlsx / xls / csv (also 'fake' xls that are really CSV/HTML).
    Finds the real header row and (optionally) the best sheet. Returns (DataFrame, sheet_label)."""
    data = uploaded.getvalue()
    name = str(getattr(uploaded, "name", "")).lower()

    def _csv():
        return _frame_from_raw(_decode_csv_bytes(data), hints), "CSV"

    if name.endswith((".csv", ".txt", ".tsv")):
        return _csv()

    try:
        xl = pd.ExcelFile(BytesIO(data))
    except Exception as _xl_exc:
        if data[:2] == b"PK":
            # A real .xlsx (zip) file that failed to open. Do NOT fall back to CSV,
            # which only produces garbage; show the true reason instead.
            raise ValueError(
                f"Could not open this Excel workbook: {type(_xl_exc).__name__}: {_xl_exc}. "
                "If this mentions 'openpyxl', add openpyxl to requirements.txt."
            )
        try:
            return _csv()
        except Exception:
            tables = pd.read_html(BytesIO(data), header=None)
            if not tables:
                raise
            big = max(tables, key=len)
            return _frame_from_raw(big.astype(object), hints), "HTML"

    candidates = xl.sheet_names if pick_best_sheet else xl.sheet_names[:1]
    best = None
    for sh in candidates:
        try:
            raw = pd.read_excel(xl, sheet_name=sh, header=None, dtype=object)
        except Exception:
            continue
        frame = _frame_from_raw(raw, hints)
        if frame.empty:
            continue
        score = sum(1 for c in frame.columns if _hkey(c) in hints) if hints else len(frame.columns)
        key = (score, len(frame))
        if best is None or key > best[0]:
            best = (key, frame, sh)
    if best is None:
        # first sheet may be empty but others not (when pick_best_sheet=False)
        for sh in xl.sheet_names[1:]:
            raw = pd.read_excel(xl, sheet_name=sh, header=None, dtype=object)
            frame = _frame_from_raw(raw, hints)
            if not frame.empty:
                return frame, sh
        return pd.DataFrame(), xl.sheet_names[0]
    return best[1], best[2]

def map_disposition_columns(df):
    """Rename any recognised header variant to the standard internal name.
    Returns (df, mapping{standard: original}, missing[list of standard names not found])."""
    df = df.copy()
    df.columns = [" ".join(str(c).split()) for c in df.columns]
    cols = list(df.columns)
    norm = {}
    for c in cols:
        norm.setdefault(_hkey(c), c)
    used, mapping = set(), {}
    for target, names in DISP_ALIASES.items():
        found = None
        for n in names:
            c = norm.get(_hkey(n))
            if c is not None and c not in used:
                found = c
                break
        if found is None:  # careful fuzzy fallbacks
            for c in cols:
                k = _hkey(c)
                if c in used:
                    continue
                if (target == "Disposition" and k.startswith("dispo")) or \
                   (target == "Agent Name" and "agent" in k and "name" in k) or \
                   (target == "New Collection Remark" and "remark" in k) or \
                   (target == "PTP Date" and "ptp" in k and "date" in k) or \
                   (target == "Timestamp" and ("timestamp" in k or k.startswith("datetime"))) or \
                   (target == "Loan ID" and k.startswith("loan") and ("id" in k or "no" in k or "number" in k)):
                    found = c
                    break
        if found is not None:
            used.add(found)
            mapping[target] = found
    rename = {orig: std for std, orig in mapping.items() if orig != std}
    # avoid clashing with an unrelated column already carrying the standard name
    for orig, std in list(rename.items()):
        if std in df.columns and std not in mapping.values():
            df = df.rename(columns={std: f"{std} (original)"})
    df = df.rename(columns=rename)
    missing = [t for t in DISP_ALIASES if t not in mapping]
    return df, mapping, missing

def _parse_datetime_series(s):
    """Excel serials, real datetimes, dd/mm/yyyy and ISO strings."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s
    s = s.copy()
    num = pd.to_numeric(s, errors="coerce")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    serial_mask = num.notna() & num.between(20000, 80000)
    if serial_mask.any():
        out.loc[serial_mask] = pd.to_datetime(num[serial_mask], unit="D", origin="1899-12-30", errors="coerce")
    rest = ~serial_mask & s.notna()
    if rest.any():
        txt = s[rest].astype(str).str.strip()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            parsed = pd.to_datetime(txt, errors="coerce", dayfirst=True)
        bad = parsed.isna() & txt.ne("")
        if bad.any():
            parsed.loc[bad] = txt[bad].map(lambda v: pd.to_datetime(v, errors="coerce", dayfirst=False))
        out.loc[rest] = parsed
    return out

def prepare(df, source_sheet=""):
    df, _mapping, _missing = map_disposition_columns(df)

    required = [
        "Timestamp","Email Address","Loan ID","Status","Status 2",
        "Disposition","PTP Date","New Collection Remark","Agent Name"
    ]
    for c in required:
        if c not in df.columns:
            df[c] = ""

    df["Timestamp"] = _parse_datetime_series(df["Timestamp"])
    df["PTP Date"] = _parse_datetime_series(df["PTP Date"])
    df["Loan ID"] = _clean_id_series(df["Loan ID"])
    for c in ["Email Address","Status","Status 2","Disposition",
              "New Collection Remark","Agent Name"]:
        df[c] = df[c].where(df[c].notna(), "").astype(str).str.strip()
        df[c] = df[c].where(~df[c].str.lower().isin(["nan", "none", "nat"]), "")

    # drop completely empty / footer rows
    keep = (df["Loan ID"].ne("")) | (df["Disposition"].ne("")) | (df["Timestamp"].notna())
    df = df[keep].reset_index(drop=True)

    df["Disposition Group"] = df["Disposition"].map(disposition_group)
    df["Connected_Flag"] = (connected_flags(df["Status"], df["Status 2"], df["Disposition"]).astype(int).values if len(df) else pd.Series(dtype=int))
    df["Date"] = df["Timestamp"].dt.date
    df["Hour"] = df["Timestamp"].dt.hour
    df["Source Sheet"] = source_sheet
    return df

@st.cache_data(show_spinner=False)
def get_sheets(file_bytes):
    return pd.ExcelFile(BytesIO(file_bytes)).sheet_names

def read_sheet(file_bytes, sheet):
    return pd.read_excel(BytesIO(file_bytes), sheet_name=sheet)

def save_to_db(df, source_sheet, file_name="uploaded workbook"):
    """Fast bulk import: build rows once, then use SQLite executemany in one transaction."""
    if df.empty:
        return 0

    now = datetime.now().isoformat(timespec="seconds")
    work = df[[
        "Timestamp","Email Address","Loan ID","Status","Status 2",
        "Disposition","Disposition Group","PTP Date",
        "New Collection Remark","Agent Name"
    ]].copy()

    work["Timestamp"] = work["Timestamp"].apply(
        lambda v: "" if pd.isna(v) else pd.Timestamp(v).isoformat()
    )
    work["PTP Date"] = work["PTP Date"].apply(
        lambda v: "" if pd.isna(v) else pd.Timestamp(v).isoformat()
    )

    work = work.fillna("").astype(str)
    work["record_key"] = (
        work["Timestamp"] + "|" + work["Email Address"] + "|" +
        work["Loan ID"] + "|" + work["Agent Name"] + "|" +
        work["Disposition"]
    )

    rows = list(work[[
        "record_key","Timestamp","Email Address","Loan ID","Status","Status 2",
        "Disposition","Disposition Group","PTP Date","New Collection Remark",
        "Agent Name"
    ]].itertuples(index=False, name=None))

    sql = """
    INSERT OR IGNORE INTO crm_cases(
        record_key,timestamp,email,loan_id,status,status2,disposition,
        disposition_group,ptp_date,remark,agent_name,source_sheet,imported_at
    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
    """

    before = 0
    with db() as con:
        before = con.execute("SELECT COUNT(*) FROM crm_cases").fetchone()[0]
        con.executemany(
            sql,
            [tuple(r) + (source_sheet, now) for r in rows]
        )
        after = con.execute("SELECT COUNT(*) FROM crm_cases").fetchone()[0]
        con.execute(
            "INSERT INTO import_log(imported_at,file_name,rows_imported,sheet_name) VALUES(?,?,?,?)",
            (now, file_name, len(df), source_sheet)
        )
    return after - before

def _db_stamp():
    """Cheap fingerprint of the database files; changes whenever anything is written."""
    out = []
    for suffix in ("", "-wal"):
        try:
            stt = os.stat(str(DB_PATH) + suffix)
            out.append((stt.st_mtime_ns, stt.st_size))
        except OSError:
            out.append(None)
    return tuple(out)

def _db_data_uncached():
    """Load the shared CRM dataset from SQLite and expose the same internal
    column names expected by all reporting modules."""
    with db() as con:
        x = pd.read_sql_query(
            "SELECT * FROM crm_cases ORDER BY timestamp DESC, id DESC", con
        )
    if x.empty:
        return x

    x["timestamp"] = pd.to_datetime(x["timestamp"], errors="coerce")
    x["ptp_date"] = pd.to_datetime(x["ptp_date"], errors="coerce")

    # Internal names used throughout V17 reporting modules.
    x["agent_name"] = x["agent_name"].fillna("").astype(str).str.strip()
    x["disposition"] = x["disposition"].fillna("").astype(str).str.strip()
    x["disposition_group"] = x["disposition_group"].fillna("").astype(str).str.strip()
    x["loan_id"] = x["loan_id"].fillna("").astype(str).str.strip()
    x["status"] = x["status"].fillna("").astype(str).str.strip()
    x["status2"] = x["status2"].fillna("").astype(str).str.strip()
    x["email"] = x["email"].fillna("").astype(str).str.strip()
    x["remark"] = x["remark"].fillna("").astype(str).str.strip()
    x["source_sheet"] = x["source_sheet"].fillna("").astype(str).str.strip()

    x["Connected_Flag"] = connected_flags(x["status"], x["status2"], x["disposition"]).astype(int).values
    x["Non_Connected_Flag"] = 1 - x["Connected_Flag"]
    # Backward-compatible aliases used by the reporting layer.
    x["connected_flag"] = x["Connected_Flag"]
    x["non_connected_flag"] = x["Non_Connected_Flag"]
    x["Date"] = x["timestamp"].dt.date
    x["Hour"] = x["timestamp"].dt.hour

    return x

@st.cache_data(show_spinner=False, max_entries=2)
def _db_data_cached(stamp):
    return _db_data_uncached()

def db_data():
    return _db_data_cached(_db_stamp())

# ---------------------------
# Header
# ---------------------------
st.markdown("""
<div class="hero" style="max-width:none;margin:4px 0 24px;padding:24px 28px;">
  <div style="display:flex;align-items:center;gap:16px;position:relative;z-index:1;">
    <div class="tp-logo" style="width:56px;height:56px;margin:0;font-size:21px;">TP</div>
    <div style="flex:1;">
      <div class="tp-brand-line" style="margin-bottom:4px;"><span class="tp-brand-dot"></span> LIVE COLLECTION CRM</div>
      <h1 style="font-size:30px!important;">TrustPaisa Disposition CRM</h1>
      <p>Production Collection MIS • Agent Productivity • Customer 360 • PTP Recovery • Disposition Intelligence</p>
    </div>
    <div class="tp-status">● LIVE CRM</div>
  </div>
  <div style="position:relative;z-index:1;margin-top:14px;color:#64748b;font-size:11px;">Made By: <strong style="color:#38bdf8;">Deepak Kumar S</strong> • Quality Analyst • <strong style="color:#f8fafc;">Fairdebt Solutions Pvt. Ltd</strong></div>
</div>
""", unsafe_allow_html=True)

# ---------------------------
# Sidebar
# ---------------------------
st.sidebar.markdown("## ⚙️ CRM Control Center")
st.sidebar.markdown(f"**{user['name']}**")
st.sidebar.caption(f"{user['role']} • {user['employee_id']}")
if user.get("team"):
    st.sidebar.caption(f"Team: {user['team']} | Process: {user.get('process','')}")
if st.sidebar.button("🚪 Logout", use_container_width=True):
    logout()

# ---------------------------
# Dual-source data import
# ---------------------------
st.sidebar.markdown("### 📥 Data Import")
st.sidebar.caption("Keep Disposition Raw Dump and Allocation as separate sources.")

def _read_single_workbook(uploaded, sheet_name=None, hints=None, pick_best_sheet=False):
    """Backward-compatible wrapper around the robust reader (xlsx/xls/csv, header-row detection)."""
    return _read_table(uploaded, hints=hints, pick_best_sheet=pick_best_sheet)

def _num(v):
    if pd.isna(v): return 0.0
    if isinstance(v, (int,float,np.integer,np.floating)): return float(v)
    t = re.sub(r"[^0-9.\-]", "", str(v).replace(",","").replace("₹",""))
    try: return float(t)
    except: return 0.0

def save_allocation(df_alloc, file_name, sheet_name, replace=True):
    a = df_alloc.copy()
    a.columns = [str(c).strip() for c in a.columns]
    _norm_cols = {}
    for _c in a.columns:
        _norm_cols.setdefault(_hkey(_c), _c)
    for dst, names in ALLOC_ALIASES.items():
        if dst in a.columns:
            continue
        for n in names:
            _src = _norm_cols.get(_hkey(n))
            if _src is not None:
                a[dst] = a[_src]
                break
    if "loan_id" not in a.columns: return 0
    a["loan_id"]=_clean_id_series(a["loan_id"])
    a=a[a["loan_id"]!=""].copy()
    # drop footer / summary rows such as "Total", "Grand Total"
    a=a[~a["loan_id"].str.lower().str.match(r"^(grand\s*|sub\s*)?total\b")].copy()
    for c in ["customer_name","user_id","agent_name","email","product_type","allocation_date","last_payment_date","last_contact_date","last_ptp_date","mobile_phone"]:
        if c not in a.columns: a[c]=""
        a[c]=a[c].fillna("").astype(str).str.strip()
    for c in ["total_debt","amount_to_pay","next_payment_amount","last_payment_amount","dpd"]:
        if c not in a.columns: a[c]=0
        a[c]=a[c].map(_num)
    now=datetime.now().isoformat(timespec="seconds")
    rows=a[["loan_id","customer_name","user_id","total_debt","amount_to_pay","next_payment_amount","last_payment_amount","dpd","last_payment_date","last_contact_date","last_ptp_date","agent_name","email","product_type","allocation_date","mobile_phone"]].drop_duplicates("loan_id",keep="last")
    vals=[tuple(r)+(file_name,now) for r in rows.itertuples(index=False,name=None)]
    with db() as con:
        if replace:
            # New allocation file = new snapshot. Old loans that are not in this file must go,
            # otherwise they show up as "extra allocation".
            con.execute("DELETE FROM allocations")
        con.executemany("""INSERT INTO allocations(loan_id,customer_name,user_id,total_debt,amount_to_pay,next_payment_amount,last_payment_amount,dpd,last_payment_date,last_contact_date,last_ptp_date,agent_name,email,product_type,allocation_date,mobile_phone,source_file,imported_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(loan_id) DO UPDATE SET customer_name=excluded.customer_name,user_id=excluded.user_id,total_debt=excluded.total_debt,amount_to_pay=excluded.amount_to_pay,next_payment_amount=excluded.next_payment_amount,last_payment_amount=excluded.last_payment_amount,dpd=excluded.dpd,last_payment_date=excluded.last_payment_date,last_contact_date=excluded.last_contact_date,last_ptp_date=excluded.last_ptp_date,agent_name=excluded.agent_name,email=excluded.email,product_type=excluded.product_type,allocation_date=excluded.allocation_date,mobile_phone=excluded.mobile_phone,source_file=excluded.source_file,imported_at=excluded.imported_at""", vals)
        con.execute("INSERT INTO import_log(imported_at,file_name,rows_imported,sheet_name) VALUES(?,?,?,?)",(now,file_name,len(rows),sheet_name))
    return len(rows)

def _allocation_data_uncached():
    with db() as con:
        a=pd.read_sql_query("SELECT * FROM allocations ORDER BY loan_id",con)
    if not a.empty:
        for c in ["total_debt","amount_to_pay","next_payment_amount","last_payment_amount","dpd"]: a[c]=pd.to_numeric(a[c],errors="coerce").fillna(0)
        a["loan_id"]=a["loan_id"].fillna("").astype(str).str.strip()
    return a

@st.cache_data(show_spinner=False, max_entries=2)
def _allocation_data_cached(stamp):
    return _allocation_data_uncached()

def allocation_data():
    return _allocation_data_cached(_db_stamp())


def _norm_col(value):
    return "".join(ch for ch in str(value).lower().strip() if ch.isalnum())


def _find_col(columns, candidates):
    lookup={_norm_col(c):c for c in columns}
    for candidate in candidates:
        key=_norm_col(candidate)
        if key in lookup:
            return lookup[key]
    # Fuzzy contains match for common TrustPaisa/Bank MIS headers.
    for c in columns:
        n=_norm_col(c)
        if not n:
            continue
        for candidate in candidates:
            k=_norm_col(candidate)
            if k and (k in n or n in k):
                return c
    return None


def save_payment(df_payment, file_name, sheet_name, period_type, period_label):
    """Import weekly/monthly payment MIS without replacing previous payment history."""
    a=df_payment.copy()
    a.columns=[str(c).strip() for c in a.columns]
    cols=list(a.columns)

    loan_col=_find_col(cols, [
        "Loan ID","Loan_ID","LoanID","Loan_number","Loan Number","loan_id",
        "Account Number","Account No","Loan No"
    ])
    amount_col=_find_col(cols, [
        "Paid Amount","Payment Amount","Amount Paid","Paid Value","Payment Value",
        "Collected Amount","Collection Amount","Amount","Paid_Amount","payment_amount"
    ])
    date_col=_find_col(cols, [
        "Paid Date","Payment Date","Date of Payment","Transaction Date","Payment_Date",
        "Paid_Date","Collection Date","Date"
    ])
    customer_col=_find_col(cols, ["Customer Name","Customer","Name_customer","Name"])
    agent_col=_find_col(cols, ["Agent Name","Agent","Collector","Executive","User Name"])
    status_col=_find_col(cols, ["Payment Status","Paid Status","Status","Disposition"])
    txn_col=_find_col(cols, ["Transaction ID","Transaction_ID","Txn ID","TxnID","Receipt No","Receipt Number","Reference No"])

    if not loan_col or not amount_col:
        return 0, f"Could not identify Loan ID and Paid Amount columns. Available columns: {', '.join(cols)}"

    work=pd.DataFrame()
    work["loan_id"]=_clean_id_series(a[loan_col])
    work["paid_amount"]=a[amount_col].map(_num)
    work["paid_date"]=pd.to_datetime(a[date_col],errors="coerce") if date_col else pd.NaT
    work["customer_name"]=a[customer_col].fillna("").astype(str).str.strip() if customer_col else ""
    work["agent_name"]=a[agent_col].fillna("").astype(str).str.strip() if agent_col else ""
    work["payment_status"]=a[status_col].fillna("").astype(str).str.strip() if status_col else "Paid"
    work["transaction_id"]=a[txn_col].fillna("").astype(str).str.strip() if txn_col else ""
    work=work[(work["loan_id"]!="") & (work["paid_amount"]!=0)].copy()

    if work.empty:
        return 0, "No rows with a valid Loan ID and non-zero Paid Amount were found."

    # If the user leaves the label blank, derive a useful period from payment date.
    ptype=str(period_type or "Monthly").strip().title()
    plabel=str(period_label or "").strip()
    if not plabel:
        if work["paid_date"].notna().any():
            first_date=work.loc[work["paid_date"].notna(),"paid_date"].min()
            if ptype=="Weekly":
                iso=first_date.isocalendar()
                plabel=f"{int(iso.year)}-W{int(iso.week):02d}"
            else:
                plabel=first_date.strftime("%Y-%m")
        else:
            plabel="Unspecified"

    now=datetime.now().isoformat(timespec="seconds")
    rows=[]
    for idx,row in work.reset_index(drop=True).iterrows():
        paid_date="" if pd.isna(row["paid_date"]) else pd.Timestamp(row["paid_date"]).isoformat()
        txn=str(row["transaction_id"]).strip()
        if txn:
            record_key="TXN|"+txn
        else:
            # Stable key for weekly/monthly re-uploads when no transaction ID exists.
            record_key="PAY|{}|{}|{}|{}|{}".format(
                row["loan_id"],paid_date,_num(row["paid_amount"]),
                row["customer_name"],row["agent_name"]
            )
        rows.append((
            record_key,row["loan_id"],row["customer_name"],row["agent_name"],
            paid_date,float(row["paid_amount"]),row["payment_status"],txn,
            ptype,plabel,file_name,now
        ))

    with db() as con:
        before=con.execute("SELECT COUNT(*) FROM payments").fetchone()[0]
        con.executemany("""
            INSERT OR IGNORE INTO payments(
                record_key,loan_id,customer_name,agent_name,paid_date,paid_amount,
                payment_status,transaction_id,period_type,period_label,source_file,imported_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)
        """,rows)
        after=con.execute("SELECT COUNT(*) FROM payments").fetchone()[0]
        inserted=after-before
        con.execute(
            "INSERT INTO import_log(imported_at,file_name,rows_imported,sheet_name) VALUES(?,?,?,?)",
            (now,file_name,len(rows),sheet_name)
        )
    return inserted, ""


def _payment_data_uncached():
    with db() as con:
        p=pd.read_sql_query("SELECT * FROM payments ORDER BY paid_date DESC, id DESC",con)
    if p.empty:
        return p
    p["loan_id"]=p["loan_id"].fillna("").astype(str).str.strip()
    for c in ["customer_name","agent_name","payment_status","transaction_id","period_type","period_label","source_file"]:
        p[c]=p[c].fillna("").astype(str).str.strip()
    p["paid_date"]=pd.to_datetime(p["paid_date"],errors="coerce")
    p["paid_amount"]=pd.to_numeric(p["paid_amount"],errors="coerce").fillna(0.0)
    return p

@st.cache_data(show_spinner=False, max_entries=2)
def _payment_data_cached(stamp):
    return _payment_data_uncached()

def payment_data():
    return _payment_data_cached(_db_stamp())


def _normalise_mobile(value):
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    return digits[-10:] if len(digits) >= 10 else ""


def _read_dialer_file(uploaded):
    data = uploaded.getvalue()
    name = uploaded.name.lower()
    if name.endswith('.csv'):
        try:
            return pd.read_csv(BytesIO(data), low_memory=False), 'CSV'
        except UnicodeDecodeError:
            return pd.read_csv(BytesIO(data), encoding='latin1', low_memory=False), 'CSV'
    xl = pd.ExcelFile(BytesIO(data))
    sheet = xl.sheet_names[0]
    return pd.read_excel(BytesIO(data), sheet_name=sheet), sheet


def import_pd_dialer(df_dialer, file_name, sheet_name):
    d = df_dialer.copy()
    d.columns = [str(c).strip() for c in d.columns]
    cols = list(d.columns)
    phone_col = _find_col(cols, ['PHONE NUMBER','Phone Number','Mobile Number','Mobile','Contact Number','Customer Mobile'])
    if not phone_col:
        return 0, 0, 0, f"Could not identify phone/mobile column. Available columns: {', '.join(cols)}"

    def series_for(candidates, default=''):
        col = _find_col(cols, candidates)
        return d[col] if col else pd.Series([default] * len(d), index=d.index)

    work = pd.DataFrame(index=d.index)
    work['phone_number'] = d[phone_col].fillna('').astype(str).str.strip()
    work['mobile_norm'] = work['phone_number'].map(_normalise_mobile)
    work['report_date'] = series_for(['REPORTDATE','Report Date','ReportDate']).fillna('').astype(str)
    work['call_start_date'] = series_for(['CALLSTARTDATE','Call Start Date','CallStartDate']).fillna('').astype(str)
    work['agent'] = series_for(['AGENT','Agent']).fillna('').astype(str).str.strip()
    work['agent_full_name'] = series_for(['AGENTFULLNAME','Agent Full Name']).fillna('').astype(str).str.strip()
    work['call_type'] = series_for(['CALLTYPE','Call Type']).fillna('').astype(str).str.strip()
    work['call_status'] = series_for(['CALLSTATUS','Call Status']).fillna('').astype(str).str.strip()
    work['disposition_type'] = series_for(['DISPOSITION TYPE','Disposition Type']).fillna('').astype(str).str.strip()
    work['disposition'] = series_for(['DISPOSITION DESCRIPTION','DISPOSITION','Disposition Description','Disposition']).fillna('').astype(str).str.strip()
    work = work[work['mobile_norm'] != ''].copy()

    with db() as con:
        alloc = pd.read_sql_query("SELECT loan_id, mobile_phone FROM allocations", con)
    if alloc.empty or 'mobile_phone' not in alloc.columns:
        return 0, len(work), 0, 'Import the Allocation file with a Mobile/Phone Number column before importing the PD Dialer Dump.'
    alloc['mobile_norm'] = alloc['mobile_phone'].map(_normalise_mobile)
    alloc = alloc[alloc['mobile_norm'] != ''].copy()
    counts = alloc.groupby('mobile_norm')['loan_id'].nunique()
    unique_map = alloc.drop_duplicates('mobile_norm').set_index('mobile_norm')['loan_id'].to_dict()
    ambiguous = set(counts[counts > 1].index)
    work['loan_id'] = work['mobile_norm'].map(unique_map).fillna('')
    work.loc[work['mobile_norm'].isin(ambiguous), 'loan_id'] = ''
    mapped = int((work['loan_id'] != '').sum())
    unmatched = int(len(work) - mapped)
    now = datetime.now().isoformat(timespec='seconds')
    keys = (file_name + '|' + work['call_start_date'] + '|' + work['agent'] + '|' +
            work['phone_number'] + '|' + work['call_status'] + '|' + work['disposition'])
    record_keys = [hashlib.sha256(k.encode('utf-8')).hexdigest() for k in keys]
    rows = list(zip(record_keys, work['loan_id'], work['phone_number'], work['mobile_norm'],
                    work['report_date'], work['call_start_date'], work['agent'], work['agent_full_name'],
                    work['call_type'], work['call_status'], work['disposition_type'], work['disposition'],
                    [file_name] * len(work), [now] * len(work)))
    with db() as con:
        before = con.execute('SELECT COUNT(*) FROM pd_dialer_calls').fetchone()[0]
        con.executemany("""INSERT OR IGNORE INTO pd_dialer_calls(
            record_key,loan_id,phone_number,mobile_norm,report_date,call_start_date,agent,
            agent_full_name,call_type,call_status,disposition_type,disposition,source_file,imported_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", rows)
        after = con.execute('SELECT COUNT(*) FROM pd_dialer_calls').fetchone()[0]
        con.execute("INSERT INTO import_log(imported_at,file_name,rows_imported,sheet_name) VALUES(?,?,?,?)",
                    (now, file_name, len(rows), sheet_name))
    return after-before, mapped, unmatched, ''

def save_removed_cases(df_removed, file_name, sheet_name):
    """Persist Removed Cases by Loan ID; full source row is retained for audit."""
    r = df_removed.copy()
    r.columns = [str(c).strip() for c in r.columns]
    loan_col = _find_col(list(r.columns), [
        "Loan_number", "Loan Number", "Loan ID", "Loan_ID", "loan_id", "Account Number"
    ])
    if not loan_col:
        return 0, f"Loan ID column not found. Available columns: {', '.join(map(str, r.columns))}"
    customer_col = _find_col(list(r.columns), ["Name_customer", "Customer Name", "Customer", "Name"])
    mobile_col = _find_col(list(r.columns), ["mobile_phone", "Mobile Phone", "Mobile Number", "Phone Number"])
    date_col = _find_col(list(r.columns), ["DATE", "Removed Date", "Removal Date", "Date"])
    r["_loan_id"] = _clean_id_series(r[loan_col])
    r = r[r["_loan_id"].ne("")].copy()
    if r.empty:
        return 0, "No valid Loan IDs found in the Removed Cases file."
    now = datetime.now().isoformat(timespec="seconds")
    rows = []
    for _, row in r.iterrows():
        loan_id = str(row["_loan_id"]).strip()
        customer = str(row[customer_col]).strip() if customer_col and pd.notna(row[customer_col]) else ""
        mobile = str(row[mobile_col]).strip() if mobile_col and pd.notna(row[mobile_col]) else ""
        removed_date = "" if not date_col or pd.isna(row[date_col]) else str(row[date_col])
        payload = {}
        for col, value in row.drop(labels=["_loan_id"]).items():
            if pd.isna(value):
                payload[str(col)] = None
            elif isinstance(value, (pd.Timestamp, datetime)):
                payload[str(col)] = value.isoformat()
            else:
                payload[str(col)] = str(value)
        rows.append((loan_id, customer, mobile, removed_date, file_name,
                     json.dumps(payload, ensure_ascii=False), now))
    with db() as con:
        before = con.execute("SELECT COUNT(*) FROM removed_cases").fetchone()[0]
        con.executemany("""
            INSERT INTO removed_cases(loan_id,customer_name,mobile_phone,removed_date,source_file,payload_json,imported_at)
            VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(loan_id) DO UPDATE SET
                customer_name=excluded.customer_name,
                mobile_phone=excluded.mobile_phone,
                removed_date=excluded.removed_date,
                source_file=excluded.source_file,
                payload_json=excluded.payload_json,
                imported_at=excluded.imported_at
        """, rows)
        after = con.execute("SELECT COUNT(*) FROM removed_cases").fetchone()[0]
        con.execute(
            "INSERT INTO import_log(imported_at,file_name,rows_imported,sheet_name) VALUES(?,?,?,?)",
            (now, file_name, len(rows), sheet_name)
        )
    return len(rows), ""


def _removed_cases_data_uncached():
    with db() as con:
        r = pd.read_sql_query("SELECT * FROM removed_cases ORDER BY removed_date DESC, loan_id", con)
    if not r.empty:
        r["loan_id"] = r["loan_id"].fillna("").astype(str).str.strip()
    return r

@st.cache_data(show_spinner=False, max_entries=2)
def _removed_cases_data_cached(stamp):
    return _removed_cases_data_uncached()

def removed_cases_data():
    return _removed_cases_data_cached(_db_stamp())


for _kind, _msg in st.session_state.pop("import_report", []):
    getattr(st.sidebar, _kind)(_msg)

disp_files = st.sidebar.file_uploader("📞 1. Disposition Raw Dump", type=["xlsx","xls","csv"], accept_multiple_files=True, key="disp_upload", help="Upload daily/periodic disposition response raw dumps (Excel or CSV).")
if disp_files:
    st.sidebar.caption(f"{len(disp_files)} disposition file(s) selected")
    if st.sidebar.button("⬆️ Import Disposition Raw Dump", use_container_width=True, key="import_disp"):
        total_inserted = 0
        report = []
        for f in disp_files:
            try:
                raw, sheet = _read_table(f, hints=DISP_HINTS, pick_best_sheet=True)
                if raw.empty:
                    report.append(("error", f"{f.name}: file is empty or no readable rows found."))
                    continue
                mapped_raw, cmap, missing = map_disposition_columns(raw)
                prepared = prepare(raw, sheet)
                ts_ok = int(prepared["Timestamp"].notna().sum())
                disp_ok = int(prepared["Disposition"].ne("").sum())
                inserted = save_to_db(prepared, sheet, f.name)
                total_inserted += inserted
                critical_missing = [c for c in DISP_REQUIRED if c in missing]
                line = (f"{f.name} [{sheet}]: {len(prepared):,} rows read, {inserted:,} new | "
                        f"valid dates {ts_ok:,} | dispositions {disp_ok:,}")
                if critical_missing:
                    report.append(("error", line + f" | ⚠ columns NOT found: {', '.join(critical_missing)}. "
                                   f"Headers in file: {', '.join(map(str, raw.columns[:25]))}"))
                elif ts_ok < len(prepared) * 0.9 or disp_ok < len(prepared) * 0.9:
                    report.append(("warning", line + " | ⚠ many blank dates/dispositions — check file format."))
                else:
                    report.append(("success", "✅ " + line))
            except Exception as exc:
                report.append(("error", f"{f.name}: could not read file ({exc})"))
        report.insert(0, ("info", f"Disposition import finished: {total_inserted:,} new records"))
        st.session_state["import_report"] = report
        st.rerun()

alloc_mode = st.sidebar.radio(
    "Allocation import mode",
    ["Replace (new allocation snapshot)", "Add / Update (keep old loans)"],
    key="alloc_mode",
    help="Replace = database holds ONLY the loans in the file you upload (recommended). Add / Update = old loans stay."
)
alloc_file = st.sidebar.file_uploader("📋 2. Allocation", type=["xlsx","xls","csv"], accept_multiple_files=False, key="alloc_upload", help="Upload the allocation MIS separately.")
if alloc_file:
    if st.sidebar.button("⬆️ Import Allocation", use_container_width=True, key="import_alloc"):
        try:
            raw,sheet=_read_table(alloc_file,hints=ALLOC_HINTS,pick_best_sheet=True)
            n=save_allocation(raw,alloc_file.name,sheet,replace=alloc_mode.startswith("Replace"))
            if n:
                st.session_state["import_report"]=[("success",f"✅ Allocation imported: {n:,} unique Loan IDs from {len(raw):,} rows [{sheet}] • mode: {alloc_mode.split(' (')[0]}")]
            else:
                st.session_state["import_report"]=[("error",f"Allocation: Loan ID column not found. Headers: {', '.join(map(str,raw.columns[:25]))}")]
        except Exception as exc:
            st.session_state["import_report"]=[("error",f"Allocation file could not be read ({exc})")]
        st.rerun()

st.sidebar.markdown("### 💰 3. Paid / Payment MIS")
st.sidebar.caption("Upload weekly or monthly paid files. Previous payment history is retained.")
payment_period_type=st.sidebar.selectbox(
    "Payment File Type",["Monthly","Weekly"],index=0,key="payment_period_type"
)
payment_period_label=st.sidebar.text_input(
    "Period Label (optional)",
    placeholder="e.g. Aug-2026 or 2026-W34",
    key="payment_period_label"
)
payment_files=st.sidebar.file_uploader(
    "💰 Paid File",type=["xlsx","xls","csv"],accept_multiple_files=True,
    key="payment_upload",
    help="Upload one or more weekly/monthly payment MIS files."
)
if payment_files:
    st.sidebar.caption(f"{len(payment_files)} paid file(s) selected")
    if st.sidebar.button("⬆️ Import Paid File(s)",use_container_width=True,key="import_payment"):
        total_payment_inserted=0
        payment_errors=[]
        for f in payment_files:
            try:
                raw,sheet=_read_table(f,hints=PAYMENT_HINTS,pick_best_sheet=True)
            except Exception as exc:
                payment_errors.append(f"{f.name}: could not read file ({exc})")
                continue
            n,err=save_payment(
                raw,f.name,sheet,payment_period_type,payment_period_label
            )
            total_payment_inserted += n
            if err:
                payment_errors.append(f"{f.name}: {err}")
        if payment_errors:
            for err in payment_errors:
                st.sidebar.error(err)
        else:
            st.sidebar.success(
                f"✅ Paid MIS imported: {total_payment_inserted:,} new payment records"
            )
        if total_payment_inserted or not payment_errors:
            st.rerun()

st.sidebar.markdown("### 📞 4. PD Dialer Dump")
st.sidebar.caption("Upload the PD dialer CDR dump and map call attempts to allocated loans using the mobile number.")
pd_files = st.sidebar.file_uploader(
    "📞 PD Dialer File", type=["csv", "xlsx", "xls"], accept_multiple_files=True,
    key="pd_dialer_upload", help="Supports CSV and Excel dialer CDR files. Allocation must contain a mobile/phone number column."
)
if pd_files:
    st.sidebar.caption(f"{len(pd_files)} PD Dialer file(s) selected")
    if st.sidebar.button("⬆️ Import & Map PD Dialer", use_container_width=True, key="import_pd_dialer"):
        inserted_total = mapped_total = unmatched_total = 0
        errors = []
        for f in pd_files:
            try:
                raw_pd, pd_sheet = _read_dialer_file(f)
                inserted, mapped, unmatched, err = import_pd_dialer(raw_pd, f.name, pd_sheet)
                inserted_total += inserted
                mapped_total += mapped
                unmatched_total += unmatched
                if err:
                    errors.append(f"{f.name}: {err}")
            except Exception as exc:
                errors.append(f"{f.name}: {exc}")
        if errors:
            for err in errors:
                st.sidebar.error(err)
        if inserted_total or mapped_total:
            st.sidebar.success(f"✅ PD Dialer imported: {inserted_total:,} new calls | {mapped_total:,} mapped | {unmatched_total:,} unmatched")
            st.rerun()

st.sidebar.markdown("### 🗂️ 5. Removed Cases")
st.sidebar.caption("Upload the Removed Cases file. Loan_number is mapped to Allocation, Disposition, PD Dialer and Payment MIS.")
removed_files = st.sidebar.file_uploader(
    "🗂️ Removed Cases File", type=["xlsx", "xls", "csv"],
    accept_multiple_files=True, key="removed_cases_upload",
    help="Loan_number is the primary mapping key."
)
if removed_files:
    if st.sidebar.button("⬆️ Import & Map Removed Cases", use_container_width=True, key="import_removed_cases"):
        removed_total = 0
        removed_errors = []
        for f in removed_files:
            try:
                raw_removed, sheet_removed = _read_table(f, hints=REMOVED_HINTS, pick_best_sheet=True)
                n, err = save_removed_cases(raw_removed, f.name, sheet_removed)
                removed_total += n
                if err:
                    removed_errors.append(f"{f.name}: {err}")
            except Exception as exc:
                removed_errors.append(f"{f.name}: {exc}")
        for err in removed_errors:
            st.sidebar.error(err)
        if removed_total:
            st.sidebar.success(f"✅ Removed Cases imported: {removed_total:,} Loan IDs")
            st.rerun()

shared_df = db_data()
alloc_df = allocation_data()
pay_df = payment_data()
st.sidebar.caption(f"📞 Disposition records: {len(shared_df):,}")
st.sidebar.caption(f"📋 Allocation loans: {len(alloc_df):,}")
st.sidebar.caption(f"💰 Payment records: {len(pay_df):,}")
removed_df = removed_cases_data()
st.sidebar.caption(f"🗂️ Removed cases: {len(removed_df):,}")
exclude_removed = st.sidebar.checkbox(
    "Exclude Removed Cases from Allocation", value=True, key="excl_removed",
    help="Loans present in the Removed Cases file are taken out of Allocation counts/values."
)
alloc_active = alloc_df
if exclude_removed and not removed_df.empty and not alloc_df.empty:
    alloc_active = alloc_df[~alloc_df["loan_id"].isin(set(removed_df["loan_id"]))].copy()
    st.sidebar.caption(f"📋 Active allocation after removals: {len(alloc_active):,}")
with db() as con:
    pd_call_count = con.execute("SELECT COUNT(*) FROM pd_dialer_calls").fetchone()[0]
    pd_mapped_count = con.execute("SELECT COUNT(*) FROM pd_dialer_calls WHERE loan_id <> ''").fetchone()[0]
st.sidebar.caption(f"📞 PD Dialer calls: {pd_call_count:,} ({pd_mapped_count:,} mapped)")

# Shared database (cached by file stamp, so every session still sees the latest data).
if shared_df.empty:
    st.sidebar.caption("⚪ Shared CRM database is empty — import an Excel response dump to begin")
else:
    st.sidebar.caption(f"🟢 Shared CRM data • {len(shared_df):,} records available")

st.sidebar.divider()

st.sidebar.divider()
all_pages = [
    "🏠 Executive Dashboard",
    "📋 Allocation MIS",
    "👥 Agent Performance",
    "📅 Date & Hour MIS",
    "📞 Disposition Intelligence",
    "🤝 PTP / BPTP Tracker",
    "🔔 Call Back / Pay Later / Part Paid",
    "👤 Customer 360",
    "🎯 Loan Attempt Analysis",
    "📅 Loan ID Connectivity",
    "📊 Loan ID Disposition Analysis",
    "💰 Payment Tracker",
    "🗂️ Removed Cases MIS",
    "🩺 Data Health Check",
    "📦 Raw Data",
    "📑 Import History",
    "👤 User Management",
]

if user["role"] == "Agent":
    allowed_pages = [
        "🏠 Executive Dashboard",
        "👤 Customer 360",
        "🎯 Loan Attempt Analysis",
        "📅 Loan ID Connectivity",
        "📊 Loan ID Disposition Analysis",
        "🤝 PTP / BPTP Tracker",
        "🔔 Call Back / Pay Later / Part Paid",
        "💰 Payment Tracker",
    ]
elif user["role"] == "QA":
    allowed_pages = [
        "🏠 Executive Dashboard",
        "📋 Allocation MIS",
        "👥 Agent Performance",
        "📅 Date & Hour MIS",
        "📞 Disposition Intelligence",
        "👤 Customer 360",
        "🎯 Loan Attempt Analysis",
        "📅 Loan ID Connectivity",
        "📊 Loan ID Disposition Analysis",
        "🤝 PTP / BPTP Tracker",
        "🔔 Call Back / Pay Later / Part Paid",
        "💰 Payment Tracker",
        "🗂️ Removed Cases MIS",
        "🩺 Data Health Check",
        "📑 Import History",
    ]
elif user["role"] == "TL":
    allowed_pages = [
        "🏠 Executive Dashboard",
        "📋 Allocation MIS",
        "👥 Agent Performance",
        "📅 Date & Hour MIS",
        "📞 Disposition Intelligence",
        "🤝 PTP / BPTP Tracker",
        "🔔 Call Back / Pay Later / Part Paid",
        "👤 Customer 360",
        "🎯 Loan Attempt Analysis",
        "📅 Loan ID Connectivity",
        "💰 Payment Tracker",
        "🗂️ Removed Cases MIS",
        "📑 Import History",
    ]
else:
    allowed_pages = all_pages

page = st.sidebar.radio("CRM Modules", allowed_pages)

# Dashboard/report data comes from the shared SQLite database so every
# laptop/browser session sees the same imported CRM records.
df = shared_df.copy()

if df.empty and alloc_df.empty:
    st.info("📥 Upload a Disposition Raw Dump and/or Allocation file from the sidebar to begin.")
    st.stop()

# Keep the call-data dataframe safe when only Allocation has been imported.
if df.empty:
    df = pd.DataFrame(columns=["agent_name","disposition","disposition_group","loan_id","connected_flag","timestamp"])

agents=sorted([v for v in df["agent_name"].unique() if v])
agent_filter=st.sidebar.multiselect("Agent",agents)
disp=sorted([v for v in df["disposition"].unique() if v])
disp_filter=st.sidebar.multiselect("Disposition",disp)

x = df.copy()
if user["role"] == "Agent":
    x=x[x["agent_name"].str.casefold()==user["name"].strip().casefold()]
if agent_filter:
    x=x[x["agent_name"].isin(agent_filter)]
if disp_filter:
    x=x[x["disposition"].isin(disp_filter)]

# Defensive call-data aliases MUST exist before any KPI is calculated.
if "connected_flag" not in x.columns:
    if "Connected_Flag" in x.columns:
        x["connected_flag"] = pd.to_numeric(x["Connected_Flag"], errors="coerce").fillna(0).astype(int)
    else:
        x["connected_flag"] = x.apply(is_connected_row, axis=1).astype(int)
if "non_connected_flag" not in x.columns:
    x["non_connected_flag"] = 1 - pd.to_numeric(x["connected_flag"], errors="coerce").fillna(0).astype(int)
if "disposition_group" not in x.columns:
    x["disposition_group"] = x["disposition"].map(disposition_group)

total = len(x)
connected = int(x["connected_flag"].sum())
conn_pct = connected / total * 100 if total else 0
ptp = int(x["disposition_group"].eq("PTP").sum())
bptp = int(x["disposition_group"].eq("BPTP").sum())
callback = int(x["disposition_group"].eq("Call Back").sum())
full_paid = int(x["disposition_group"].eq("Full Paid").sum())
partial = int(x["disposition_group"].eq("Partial Paid").sum())

st.markdown(
    f'<div class="tp-status">● LIVE DATA &nbsp;•&nbsp; {len(x):,} filtered records &nbsp;•&nbsp; '
    f'{connected:,} connected &nbsp;•&nbsp; {conn_pct:.2f}% connectivity</div>',
    unsafe_allow_html=True
)

def kpi(label, value, small):
    return f'<div class="kpi"><div class="label">{label}</div><div class="value">{value}</div><div class="small">{small}</div></div>'

def _build_excel_bytes(sheets):
    """Create a professionally formatted, module-specific Excel workbook."""
    bio = BytesIO()
    with pd.ExcelWriter(bio, engine="openpyxl") as writer:
        used = set()
        for sheet_name, frame in sheets:
            if frame is None:
                continue
            frame = frame.copy()
            name = str(sheet_name)[:31] or "Report"
            base = name
            n = 2
            while name in used:
                suffix = f"_{n}"
                name = (base[:31-len(suffix)] + suffix)[:31]
                n += 1
            used.add(name)
            frame.to_excel(writer, sheet_name=name, index=False)

            ws = writer.book[name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            ws.sheet_view.showGridLines = False

            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
            header_fill = PatternFill("solid", fgColor="0F2747")
            header_font = Font(color="FFFFFF", bold=True, size=11)
            thin = Side(style="thin", color="D9E2F3")
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = Border(bottom=thin)
            ws.row_dimensions[1].height = 24

            for col_idx, col_name in enumerate(frame.columns, start=1):
                values = [str(col_name)] + [str(v) for v in frame.iloc[:500, col_idx-1].tolist()]
                width = min(max(len(v) for v in values) + 2, 38)
                ws.column_dimensions[get_column_letter(col_idx)].width = max(width, 12)

            for row in ws.iter_rows(min_row=2):
                for cell in row:
                    if hasattr(cell.value, "strftime"):
                        cell.number_format = "dd-mm-yyyy hh:mm:ss"
    return bio.getvalue()

_XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

def excel_download(label, filename, sheets, key):
    """Lazy Excel export.

    The workbook is only built when the user clicks "Prepare", NOT on every
    Streamlit rerun. Building openpyxl workbooks on every rerun (including the
    full-CRM export in the sidebar) was exhausting the Streamlit Cloud memory
    limit and killing the app. Only one prepared file is kept in the session.
    """
    st.markdown(
        f'<div class="tp-export"><div class="tp-export-title">📥 Excel Export · {filename}</div>',
        unsafe_allow_html=True
    )
    ready_key = f"_xl_{key}"
    sig = (filename, tuple(-1 if f is None else len(f) for _, f in sheets))
    ready = st.session_state.get(ready_key)

    if ready and ready["sig"] == sig:
        st.download_button(
            label, ready["bytes"], filename, _XLSX_MIME,
            use_container_width=True, key=key, on_click="ignore"
        )
    else:
        if st.button(f"⚙️ Prepare: {label}", key=f"{key}_prep", use_container_width=True):
            for k in [k for k in st.session_state.keys() if str(k).startswith("_xl_")]:
                del st.session_state[k]          # keep only one file in memory
            with st.spinner("Building Excel file..."):
                st.session_state[ready_key] = {"sig": sig, "bytes": _build_excel_bytes(sheets)}
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)



DPD_BUCKET_BINS = [-1, 30, 60, 90, 120, 150, 180, 240, 300, 10**7]
DPD_BUCKET_LABELS = ["0-30", "31-60", "61-90", "91-120", "121-150", "151-180", "181-240", "241-300", "300+"]

def build_dpd_bucket_mis(q):
    """DPD bucket-wise Allocation MIS: cases, value, dialing, connectivity and paid."""
    cols = ["DPD Bucket","Cases","% of Cases","Allocation Value","Total Debt","Avg Debt per Case",
            "Dialed","Dialed %","Connected","Connected %","Paid Cases","Paid %","Paid Value"]
    if q is None or q.empty:
        return pd.DataFrame(columns=cols)
    d = q.copy()
    d["DPD Bucket"] = pd.cut(pd.to_numeric(d["dpd"], errors="coerce").fillna(0),
                             bins=DPD_BUCKET_BINS, labels=DPD_BUCKET_LABELS)
    g = d.groupby("DPD Bucket", observed=False).agg(
        Cases=("loan_id", "nunique"),
        **{"Allocation Value": ("amount_to_pay", "sum"), "Total Debt": ("total_debt", "sum")},
        Dialed=("Dialed_Flag", "sum"), Connected=("Connected_Flag", "sum"),
        **{"Paid Cases": ("Paid_Flag", "sum"), "Paid Value": ("Paid_Value", "sum")},
    ).reset_index()
    g["DPD Bucket"] = g["DPD Bucket"].astype(str)
    tot = {"DPD Bucket": "TOTAL"}
    for c in ["Cases","Allocation Value","Total Debt","Dialed","Connected","Paid Cases","Paid Value"]:
        tot[c] = g[c].sum()
    g = pd.concat([g, pd.DataFrame([tot])], ignore_index=True)
    total_cases = float(tot["Cases"]) or 1.0
    g["% of Cases"] = (g["Cases"] / total_cases * 100).round(1)
    g["Avg Debt per Case"] = (g["Total Debt"] / g["Cases"].replace(0, np.nan)).fillna(0).round(0)
    for num, pct in [("Dialed","Dialed %"),("Connected","Connected %"),("Paid Cases","Paid %")]:
        g[pct] = (g[num] / g["Cases"].replace(0, np.nan) * 100).fillna(0).round(1)
    for c in ["Cases","Dialed","Connected","Paid Cases"]:
        g[c] = g[c].astype(int)
    return g[cols]


def build_allocation_view(allocations, call_df, payments=None):
    """Reconcile the Allocation MIS to call-level Disposition data by Loan ID.

    One row per allocated Loan ID.  Call-level fields are aggregated from the
    currently filtered disposition dataframe, while allocation/value fields
    come from the separately imported allocation MIS.
    """
    base_cols = [
        "loan_id","customer_name","user_id","total_debt","amount_to_pay",
        "next_payment_amount","last_payment_amount","dpd","last_payment_date",
        "last_contact_date","last_ptp_date","agent_name","email","product_type",
        "allocation_date","source_file","imported_at"
    ]
    if allocations is None or allocations.empty:
        return pd.DataFrame(columns=base_cols + [
            "Total_Dials","Connected_Dials","Non_Connected_Dials","Dialed_Flag",
            "Connected_Flag","Disposition_Flag","Latest_Disposition",
            "Latest_Disposition_Group","Paid_Flag","Paid_Value"
        ])

    a = allocations.copy()
    if "loan_id" not in a.columns:
        a["loan_id"] = ""
    a["loan_id"] = a["loan_id"].fillna("").astype(str).str.strip()
    a = a[a["loan_id"] != ""].drop_duplicates("loan_id", keep="last").copy()

    # Guarantee expected allocation columns exist and are numeric where needed.
    for c in ["amount_to_pay","total_debt","next_payment_amount","last_payment_amount","dpd"]:
        if c not in a.columns:
            a[c] = 0.0
        a[c] = pd.to_numeric(a[c], errors="coerce").fillna(0.0)
    for c in ["customer_name","user_id","agent_name","email","product_type","allocation_date"]:
        if c not in a.columns:
            a[c] = ""
        a[c] = a[c].fillna("").astype(str).str.strip()

    if call_df is None or call_df.empty or "loan_id" not in call_df.columns:
        summary = pd.DataFrame(columns=[
            "loan_id","Total_Dials","Connected_Dials","Non_Connected_Dials",
            "Latest_Disposition","Latest_Disposition_Group"
        ])
    else:
        c = call_df.copy()
        c["loan_id"] = c["loan_id"].fillna("").astype(str).str.strip()
        c = c[c["loan_id"] != ""].copy()
        if "timestamp" in c.columns:
            c["timestamp"] = pd.to_datetime(c["timestamp"], errors="coerce")
            c = c.sort_values(["loan_id","timestamp"], na_position="first")
        if "connected_flag" not in c.columns:
            if "Connected_Flag" in c.columns:
                c["connected_flag"] = pd.to_numeric(c["Connected_Flag"], errors="coerce").fillna(0).astype(int)
            else:
                c["connected_flag"] = c.apply(is_connected_row, axis=1).astype(int)
        if "disposition" not in c.columns:
            c["disposition"] = ""
        if "disposition_group" not in c.columns:
            c["disposition_group"] = c["disposition"].map(disposition_group)
        latest = c.groupby("loan_id", as_index=False).tail(1)[["loan_id","disposition","disposition_group","agent_name"]].rename(
            columns={"disposition":"Latest_Disposition","disposition_group":"Latest_Disposition_Group","agent_name":"Latest_Agent_Name"}
        )
        summary = c.groupby("loan_id", as_index=False).agg(
            Total_Dials=("loan_id","size"),
            Connected_Dials=("connected_flag","sum")
        )
        summary["Non_Connected_Dials"] = summary["Total_Dials"] - summary["Connected_Dials"]
        summary = summary.merge(latest, on="loan_id", how="left")

    av = a.merge(summary, on="loan_id", how="left")
    # Allocation source has no Agent Name column. Do NOT use emergency-contact
    # fields (e.g. Name_EC_1 / Relation_EC1_with_customer) as an agent.
    # Agent ownership is taken from the latest disposition/call record by Loan ID.
    if "Latest_Agent_Name" in av.columns:
        latest_agent = av["Latest_Agent_Name"].fillna("").astype(str).str.strip()
        alloc_agent = av["agent_name"].fillna("").astype(str).str.strip()
        av["agent_name"] = latest_agent.where(latest_agent.ne(""), alloc_agent)
    av["agent_name"] = av["agent_name"].fillna("").astype(str).str.strip()
    for c in ["Total_Dials","Connected_Dials","Non_Connected_Dials"]:
        av[c] = pd.to_numeric(av[c], errors="coerce").fillna(0).astype(int)
    av["Dialed_Flag"] = av["Total_Dials"].gt(0)
    av["Connected_Flag"] = av["Connected_Dials"].gt(0)
    av["Disposition_Flag"] = av["Latest_Disposition"].fillna("").astype(str).str.strip().ne("")
    av["Latest_Disposition"] = av["Latest_Disposition"].fillna("").astype(str).str.strip()
    av["Latest_Disposition_Group"] = av["Latest_Disposition_Group"].fillna("").astype(str).str.strip()

    # Actual Paid MIS takes priority over disposition-based payment inference.
    # This allows weekly/monthly payment files to drive Paid Count and Paid Value.
    has_payment_mis = payments is not None and not payments.empty
    if has_payment_mis:
        p=payments.copy()
        p["loan_id"]=p["loan_id"].fillna("").astype(str).str.strip()
        p=p[p["loan_id"]!=""].copy()
        p["paid_amount"]=pd.to_numeric(p["paid_amount"],errors="coerce").fillna(0.0)
        p_summary=p.groupby("loan_id",as_index=False).agg(
            Payment_Count=("loan_id","size"),
            Paid_Value=("paid_amount","sum"),
            Latest_Paid_Date=("paid_date","max")
        )
        av=av.merge(p_summary,on="loan_id",how="left")
        av["Payment_Count"]=pd.to_numeric(av["Payment_Count"],errors="coerce").fillna(0).astype(int)
        av["Paid_Value"]=pd.to_numeric(av["Paid_Value"],errors="coerce").fillna(0.0)
        av["Paid_Flag"]=av["Payment_Count"].gt(0)
    else:
        av["Payment_Count"]=av["Latest_Disposition_Group"].isin({"Full Paid","Partial Paid","RTP"}).astype(int)
        av["Paid_Flag"]=av["Payment_Count"].gt(0)
        av["Paid_Value"]=np.where(av["Paid_Flag"], av["last_payment_amount"], 0.0)
        av["Latest_Paid_Date"]=pd.NaT
    return av


FOLLOWUP_GROUPS = ["Call Back", "Pay Later", "Partial Paid"]

def _clean_mobile(v):
    s = "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip().lstrip("=+")
    if s.lower() in ("nan", "none", "nat"):
        return ""
    return s[:-2] if s.endswith(".0") else s

def build_followup_view(calls_all, calls_filtered, alloc, removed):
    """Latest Call Back / Pay Later / Partial Paid entry per Loan ID.

    Keeps ONLY loans that are in the current Allocation and NOT in Removed Cases,
    and attaches Allocation Receive Date, Current DPD, Cx Name and Cx Mobile Number.
    Returns (view, stats).
    """
    stats = {"entries": 0, "unique": 0, "removed": 0, "not_allocated": 0, "active": 0}
    cols = ["Loan ID", "Cx Name", "Cx Mobile Number", "Current DPD", "Allocation Receive Date",
            "Allocation Agent", "Disposition", "PTP Date", "Call Agent", "Last Call", "Remark",
            "Entries", "Latest Disposition (Any)"]
    empty = pd.DataFrame(columns=cols)
    if alloc is None or alloc.empty:
        return empty, stats
    f = calls_filtered[calls_filtered["disposition_group"].isin(FOLLOWUP_GROUPS)].copy()
    f["loan_id"] = f["loan_id"].astype(str).str.strip()
    f = f[f["loan_id"] != ""]
    stats["entries"] = len(f)
    f = f.sort_values("timestamp", ascending=False)
    entries = f.groupby("loan_id").size().rename("Entries")
    f = f.drop_duplicates("loan_id").join(entries, on="loan_id")
    stats["unique"] = len(f)
    removed_ids = set(removed["loan_id"]) if removed is not None and not removed.empty else set()
    alloc_ids = set(alloc["loan_id"])
    in_removed = f["loan_id"].isin(removed_ids)
    in_alloc = f["loan_id"].isin(alloc_ids)
    stats["removed"] = int(in_removed.sum())
    stats["not_allocated"] = int((~in_removed & ~in_alloc).sum())
    f = f[in_alloc & ~in_removed].copy()
    stats["active"] = len(f)
    if f.empty:
        return empty, stats
    c = calls_all.copy()
    c["loan_id"] = c["loan_id"].astype(str).str.strip()
    latest_any = c[c["loan_id"] != ""].sort_values("timestamp", ascending=False).drop_duplicates("loan_id").set_index("loan_id")["disposition"]
    A = alloc.drop_duplicates("loan_id").set_index("loan_id")
    v = pd.DataFrame({
        "Loan ID": f["loan_id"].values,
        "Cx Name": f["loan_id"].map(A["customer_name"]).fillna("").values,
        "Cx Mobile Number": f["loan_id"].map(A["mobile_phone"]).map(_clean_mobile).values,
        "Current DPD": pd.to_numeric(f["loan_id"].map(A["dpd"]), errors="coerce").fillna(0).astype(int).values,
        "Allocation Receive Date": pd.to_datetime(f["loan_id"].map(A["allocation_date"]), errors="coerce").dt.strftime("%d-%m-%Y").fillna("").values,
        "Allocation Agent": f["loan_id"].map(A["agent_name"]).fillna("").values,
        "Disposition": f["disposition_group"].values,
        "PTP Date": (f["ptp_date"].dt.strftime("%d-%m-%Y").fillna("").values if "ptp_date" in f.columns else ""),
        "Call Agent": f["agent_name"].values,
        "Last Call": f["timestamp"].dt.strftime("%d-%m-%Y %H:%M").values,
        "Remark": f["remark"].fillna("").values if "remark" in f.columns else "",
        "Entries": f["Entries"].astype(int).values,
        "Latest Disposition (Any)": f["loan_id"].map(latest_any).fillna("").values,
    })
    v["_ts"] = f["timestamp"].values
    v = v.sort_values(["Disposition", "_ts"], ascending=[True, False]).drop(columns="_ts").reset_index(drop=True)
    return v, stats

def module_header(title, icon="📊", subtitle="", chips=None):
    chips = chips or []
    chips_html = "".join(f"<span class=\"tp-chip\">{c}</span>" for c in chips)
    html = (
        f'<div class="tp-module">'
        f'<div><span class="icon">{icon}</span><h2>{title}</h2></div>'
        f'<p>{subtitle}</p><div>{chips_html}</div></div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def section_title(title, subtitle=""):
    st.markdown(
        f'<div class="tp-section"><div class="tp-section-title">{title}</div>'
        f'<div class="tp-section-sub">{subtitle}</div></div>',
        unsafe_allow_html=True
    )


def pipeline_strip():
    items = [
        ("📞", "Disposition", len(shared_df)),
        ("📋", "Allocation", len(alloc_active)),
        ("💰", "Payments", len(pay_df)),
        ("🗂️", "Removed", len(removed_df)),
        ("☎️", "PD Dialer", int(pd_call_count)),
    ]
    html = '<div class="tp-pipe">' + "".join(
        f'<div class="tp-pipe-item"><div class="tp-pipe-ico">{i}</div><div><div class="tp-pipe-name">{n}</div>'
        f'<div class="tp-pipe-val">{v:,}</div></div><div class="tp-pipe-dot{"" if v else " off"}"></div></div>'
        for i, n, v in items) + '</div>'
    st.markdown(html, unsafe_allow_html=True)

pipeline_strip()

# Build the allocation/call/payment reconciliation once, before any module uses it.
# Cached: recomputed only when the database or the sidebar filters change.
@st.cache_data(show_spinner="Building allocation view...", max_entries=4)
def _cached_alloc_view(key, _alloc_active, _x, _pay):
    return build_allocation_view(_alloc_active, _x, _pay)

alloc_view = _cached_alloc_view(
    (_db_stamp(), bool(exclude_removed), user["role"], user["name"], tuple(agent_filter), tuple(disp_filter)),
    alloc_active, x, pay_df)
av = alloc_view.copy()

# ---------------------------
# Executive Dashboard
# ---------------------------
if page == "🏠 Executive Dashboard":
    module_header("Executive Dashboard","🏠","Allocation vs Dialer vs Recovery control center for Operations and QA.",["ALLOCATION","DIAL ATTEMPTS","RECOVERY","QA + OPS"])
    av=alloc_view.copy()
    alloc_count=len(av)
    alloc_value=float(av["amount_to_pay"].sum()) if not av.empty and "amount_to_pay" in av else 0
    total_dials=int(av["Total_Dials"].sum()) if not av.empty else len(x)
    unique_dialed=int(av["Dialed_Flag"].sum()) if not av.empty else x["loan_id"].replace("",np.nan).nunique()
    connected_loans=int(av["Connected_Flag"].sum()) if not av.empty else int(x["connected_flag"].sum())
    nonconn_loans=int(alloc_count-connected_loans) if not av.empty else max(len(x)-int(x["connected_flag"].sum()),0)
    with_disp=av["Disposition_Flag"].sum() if not av.empty else int(x["disposition"].ne("").sum())
    paid_count=int(av["Paid_Flag"].sum()) if not av.empty else int(x["disposition_group"].isin(["Full Paid","Partial Paid","RTP"]).sum())
    paid_value=float(av["Paid_Value"].sum()) if not av.empty else 0
    conn_value=float(av.loc[av["Connected_Flag"],"amount_to_pay"].sum()) if not av.empty else 0
    nonconn_value=float(av.loc[~av["Connected_Flag"],"amount_to_pay"].sum()) if not av.empty else 0
    avg_attempts=total_dials/unique_dialed if unique_dialed else 0
    cols=st.columns(6)
    cards=[("TOTAL ALLOCATION",f"{alloc_count:,}",f"₹{alloc_value:,.0f}"),("TOTAL DIAL ATTEMPTS",f"{total_dials:,}",f"{unique_dialed:,} unique loans dialed"),("CONNECTED",f"{connected_loans:,}",f"₹{conn_value:,.0f} allocation value"),("NON-CONNECTED",f"{nonconn_loans:,}",f"₹{nonconn_value:,.0f} allocation value"),("WITH DISPOSITION",f"{int(with_disp):,}","Allocated loans with latest disposition"),("TOTAL PAID",f"{paid_count:,}",f"₹{paid_value:,.0f} last payment value")]
    for c,(a,b,d) in zip(cols,cards): c.markdown(kpi(a,b,d),unsafe_allow_html=True)
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Average Attempts / Dialed Loan",f"{avg_attempts:.2f}")
    c2.metric("Connected % of Allocated Loans",f"{connected_loans/alloc_count*100:.2f}%" if alloc_count else "0.00%")
    c3.metric("Paid % of Allocation",f"{paid_count/alloc_count*100:.2f}%" if alloc_count else "0.00%")
    c4.metric("Payment MIS Records",f"{len(pay_df):,}")
    if not av.empty:
        st.markdown('<div class="panel"><h3>📊 Allocation Reconciliation</h3>',unsafe_allow_html=True)
        rec=pd.DataFrame({"Metric":["Total Allocation","Dialed Loans","Not Yet Dialed","Connected Loans","Non-Connected Loans","With Disposition","Without Disposition","Paid Loans"],"Count":[alloc_count,unique_dialed,alloc_count-unique_dialed,connected_loans,nonconn_loans,int(with_disp),alloc_count-int(with_disp),paid_count],"Value":[alloc_value,float(av.loc[av.Dialed_Flag,"amount_to_pay"].sum()),float(av.loc[~av.Dialed_Flag,"amount_to_pay"].sum()),conn_value,nonconn_value,float(av.loc[av.Disposition_Flag,"amount_to_pay"].sum()),float(av.loc[~av.Disposition_Flag,"amount_to_pay"].sum()),paid_value]})
        rec["Value"]=rec["Value"].round(2)
        rec_display=rec.copy()
        rec_display["Value"]=rec_display["Value"].map(lambda v:f"₹{float(v):,.2f}")
        st.dataframe(rec_display,use_container_width=True,hide_index=True)
        st.markdown('</div>',unsafe_allow_html=True)
        agent=av.groupby(av["agent_name"].replace("", "Unassigned")).agg(Allocation_Count=("loan_id","nunique"),Allocation_Value=("amount_to_pay","sum"),Unique_Loans_Dialed=("Dialed_Flag","sum"),Total_Dials=("Total_Dials","sum"),Connected=("Connected_Flag","sum"),Non_Connected=("Connected_Flag",lambda s:(~s).sum()),Paid_Count=("Paid_Flag","sum"),Paid_Value=("Paid_Value","sum")).reset_index().rename(columns={"agent_name":"Agent Name"})
        agent["Attempts / Dialed Loan"]= (agent["Total_Dials"]/agent["Unique_Loans_Dialed"].replace(0,np.nan)).fillna(0).round(2)
        agent["Connectivity %"]=(agent["Connected"]/agent["Allocation_Count"].replace(0,np.nan)*100).fillna(0).round(2)
        section_title("👥 Agent Allocation + Dialer Performance","Allocation value, dialing effort, connectivity and payment.")
        agent_display=agent.sort_values("Total_Dials",ascending=False).copy()
        for money_col in ["Allocation_Value","Paid_Value"]:
            agent_display[money_col]=agent_display[money_col].map(lambda v:f"₹{float(v):,.2f}")
        st.dataframe(agent_display,use_container_width=True,hide_index=True)
        disp_summary=av[av["Disposition_Flag"]].groupby(av.loc[av["Disposition_Flag"],"Latest_Disposition_Group"]).agg(Count=("loan_id","nunique"),Value=("amount_to_pay","sum")).reset_index().rename(columns={"Latest_Disposition_Group":"Disposition"}) if av["Disposition_Flag"].any() else pd.DataFrame(columns=["Disposition","Count","Value"])
        section_title("📞 Disposition + Allocation Value","Unique allocated loans by latest disposition.")
        disp_display=disp_summary.copy()
        if "Value" in disp_display.columns:
            disp_display["Value"]=disp_display["Value"].map(lambda v:f"₹{float(v):,.2f}")
        st.dataframe(disp_display,use_container_width=True,hide_index=True)
        excel_download("📥 Download Executive Dashboard Excel","TrustPaisa_Executive_Dashboard.xlsx",[("Reconciliation",rec),("Agent Performance",agent),("Disposition Value",disp_summary),("Allocation Loan MIS",av)],"export_exec_v4")
    else:
        st.info("Upload Allocation to unlock Allocation vs Dialer vs Recovery value reporting.")
        excel_download("📥 Download Executive Dashboard Excel","TrustPaisa_Executive_Dashboard.xlsx",[("Disposition Summary",x)],"export_exec_v4_empty")

# ---------------------------
# Allocation MIS
# ---------------------------
elif page == "📋 Allocation MIS":
    module_header("Allocation MIS","📋","One row per allocated Loan ID with dialing, connectivity, disposition and payment reconciliation.",["ALLOCATION","LOAN ID","DIALER"])
    if av.empty:
        st.warning("No Allocation file has been imported yet. Upload the Allocation Excel from the sidebar.")
    else:
        search=st.text_input("Search Loan ID / Customer / Agent")
        q=av.copy()
        if search:
            term=search.strip().lower()
            q=q[q["loan_id"].str.lower().str.contains(term,na=False) | q["customer_name"].str.lower().str.contains(term,na=False) | q["agent_name"].str.lower().str.contains(term,na=False)]
        show=q[["loan_id","customer_name","agent_name","amount_to_pay","total_debt","Total_Dials","Connected_Dials","Non_Connected_Dials","Latest_Disposition","Latest_Disposition_Group","Payment_Count","Paid_Flag","Paid_Value","dpd"]].copy()
        show=show.rename(columns={"loan_id":"Loan ID","customer_name":"Customer","agent_name":"Agent","amount_to_pay":"Allocation Value","total_debt":"Total Debt","Total_Dials":"Total Dials","Connected_Dials":"Connected Dials","Non_Connected_Dials":"Non-Connected Dials","Latest_Disposition":"Latest Disposition","Latest_Disposition_Group":"Disposition Group","Payment_Count":"Paid Count","Paid_Flag":"Paid","Paid_Value":"Paid Value","dpd":"DPD"})
        for money_col in ["Allocation Value","Total Debt","Paid Value"]:
            show[money_col]=show[money_col].map(lambda v:f"₹{float(v):,.2f}")
        st.dataframe(show,use_container_width=True,hide_index=True)
        section_title("📊 DPD Bucket-wise Allocation MIS","Cases, allocation value, dialing, connectivity and paid by DPD bucket.")
        dpd_mis=build_dpd_bucket_mis(q)
        if not dpd_mis.empty:
            tr=dpd_mis[dpd_mis["DPD Bucket"]=="TOTAL"].iloc[0]
            k1,k2,k3,k4=st.columns(4)
            k1.markdown(kpi("Allocated Cases",f"{int(tr['Cases']):,}","Unique Loan IDs"),unsafe_allow_html=True)
            k2.markdown(kpi("Total Debt",f"₹{tr['Total Debt']/10000000:,.2f} Cr","Outstanding"),unsafe_allow_html=True)
            k3.markdown(kpi("Dialed",f"{tr['Dialed %']:.1f}%",f"{int(tr['Dialed']):,} cases"),unsafe_allow_html=True)
            k4.markdown(kpi("Paid",f"{tr['Paid %']:.1f}%",f"{int(tr['Paid Cases']):,} cases"),unsafe_allow_html=True)
            dpd_show=dpd_mis.copy()
            for money_col in ["Allocation Value","Total Debt","Avg Debt per Case","Paid Value"]:
                dpd_show[money_col]=dpd_show[money_col].map(lambda v:f"₹{float(v):,.0f}")
            for pct_col in ["% of Cases","Dialed %","Connected %","Paid %"]:
                dpd_show[pct_col]=dpd_show[pct_col].map(lambda v:f"{float(v):.1f}%")
            st.dataframe(dpd_show,use_container_width=True,hide_index=True)
            st.bar_chart(dpd_mis[dpd_mis["DPD Bucket"]!="TOTAL"].set_index("DPD Bucket")["Cases"])
        disp_q=q[q["Disposition_Flag"]].groupby("Latest_Disposition_Group").agg(Count=("loan_id","nunique"),Value=("amount_to_pay","sum")).reset_index().rename(columns={"Latest_Disposition_Group":"Disposition"})
        excel_download("📥 Download Allocation MIS Excel","TrustPaisa_Allocation_MIS.xlsx",[("DPD Bucket MIS",dpd_mis),("Allocation MIS",show),("Disposition Value",disp_q)],"export_alloc_mis")

# ---------------------------
# Agent Performance
# ---------------------------
elif page == "🗂️ Removed Cases MIS":
    module_header("Removed Cases MIS", "🗂️",
        "Reconcile removed Loan IDs against Allocation, Disposition Raw Dump, PD Dialer attempts and Payment MIS.",
        ["REMOVED CASES", "LOAN ID MAPPING", "FULL RECONCILIATION"])
    if removed_df.empty:
        st.info("Upload the Removed Cases file from Data Import to generate the reconciliation.")
    else:
        rem = removed_df.copy()
        # Allocation mapping: direct Loan ID match.
        if not alloc_df.empty:
            alloc_cols = [c for c in ["loan_id", "customer_name", "agent_name", "amount_to_pay", "dpd"] if c in alloc_df.columns]
            alloc_map = alloc_df[alloc_cols].drop_duplicates("loan_id", keep="last").copy()
            alloc_map = alloc_map.rename(columns={c: f"Allocation_{c}" for c in alloc_cols if c != "loan_id"})
            rem = rem.merge(alloc_map, on="loan_id", how="left")
        else:
            rem["Allocation_customer_name"] = ""
            rem["Allocation_agent_name"] = ""
            rem["Allocation_amount_to_pay"] = np.nan
            rem["Allocation_dpd"] = np.nan
        rem["Allocation_Match"] = rem.get("Allocation_customer_name", pd.Series(index=rem.index, dtype=object)).notna()
        rem["Allocation_Match"] &= rem.get("Allocation_customer_name", pd.Series(index=rem.index, dtype=object)).astype(str).ne("")
        # Disposition mapping by exact Loan ID.
        disp_source = shared_df.copy()
        if not disp_source.empty and "loan_id" in disp_source.columns:
            disp_source["loan_id"] = disp_source["loan_id"].fillna("").astype(str).str.strip()
            disp_source["timestamp"] = pd.to_datetime(disp_source.get("timestamp"), errors="coerce")
            disp_source = disp_source.sort_values("timestamp", na_position="first")
            disp_summary = disp_source[disp_source["loan_id"].ne("")].groupby("loan_id").agg(
                Disposition_Records=("loan_id", "size"),
                Latest_Disposition=("disposition", "last"),
                Disposition_Agents=("agent_name", lambda z: ", ".join(sorted(set(v for v in z.astype(str) if v))))
            ).reset_index()
            rem = rem.merge(disp_summary, on="loan_id", how="left")
        else:
            rem["Disposition_Records"] = 0
            rem["Latest_Disposition"] = ""
            rem["Disposition_Agents"] = ""
        rem["Disposition_Records"] = pd.to_numeric(rem["Disposition_Records"], errors="coerce").fillna(0).astype(int)
        # PD Dialer reconciliation: use both the imported Loan ID link AND
        # the customer's normalized mobile number. The mobile fallback is
        # essential for removed loans that were not present in Allocation at
        # the time the dialer file was imported.
        with db() as con:
            pd_summary = pd.read_sql_query("""
                SELECT loan_id, COUNT(*) AS PD_Dialer_Attempts_By_Loan,
                       SUM(CASE WHEN LOWER(COALESCE(call_status,''))='connected' THEN 1 ELSE 0 END) AS PD_Connected_By_Loan,
                       MAX(call_start_date) AS PD_Last_Dial_Date_By_Loan,
                       GROUP_CONCAT(DISTINCT agent_full_name) AS PD_Dialer_Agents_By_Loan
                FROM pd_dialer_calls WHERE COALESCE(loan_id,'') <> ''
                GROUP BY loan_id
            """, con)
            pd_mobile_summary = pd.read_sql_query("""
                SELECT mobile_norm, COUNT(*) AS PD_Dialer_Attempts_By_Mobile,
                       SUM(CASE WHEN LOWER(COALESCE(call_status,''))='connected' THEN 1 ELSE 0 END) AS PD_Connected_By_Mobile,
                       MAX(call_start_date) AS PD_Last_Dial_Date_By_Mobile,
                       GROUP_CONCAT(DISTINCT agent_full_name) AS PD_Dialer_Agents_By_Mobile
                FROM pd_dialer_calls WHERE COALESCE(mobile_norm,'') <> ''
                GROUP BY mobile_norm
            """, con)
        if not pd_summary.empty:
            rem = rem.merge(pd_summary, on="loan_id", how="left")
        else:
            for c in ["PD_Dialer_Attempts_By_Loan", "PD_Connected_By_Loan"]:
                rem[c] = 0
            rem["PD_Last_Dial_Date_By_Loan"] = ""
            rem["PD_Dialer_Agents_By_Loan"] = ""
        rem["Removed_Mobile_Norm"] = rem["mobile_phone"].map(_normalise_mobile)
        if not pd_mobile_summary.empty:
            rem = rem.merge(pd_mobile_summary, left_on="Removed_Mobile_Norm", right_on="mobile_norm", how="left")
        else:
            for c in ["PD_Dialer_Attempts_By_Mobile", "PD_Connected_By_Mobile"]:
                rem[c] = 0
            rem["PD_Last_Dial_Date_By_Mobile"] = ""
            rem["PD_Dialer_Agents_By_Mobile"] = ""
        for c in ["PD_Dialer_Attempts_By_Loan", "PD_Connected_By_Loan", "PD_Dialer_Attempts_By_Mobile", "PD_Connected_By_Mobile"]:
            rem[c] = pd.to_numeric(rem.get(c, 0), errors="coerce").fillna(0).astype(int)
        # Do not add Loan-ID and mobile counts: they can represent the same call.
        # A positive match from either key is sufficient evidence that the phone was dialed.
        rem["PD_Dialer_Attempts"] = rem[["PD_Dialer_Attempts_By_Loan", "PD_Dialer_Attempts_By_Mobile"]].max(axis=1)
        rem["PD_Connected_Attempts"] = rem[["PD_Connected_By_Loan", "PD_Connected_By_Mobile"]].max(axis=1)
        rem["PD_Last_Dial_Date"] = rem["PD_Last_Dial_Date_By_Loan"].fillna("").where(
            rem["PD_Last_Dial_Date_By_Loan"].fillna("").astype(str).ne(""),
            rem["PD_Last_Dial_Date_By_Mobile"].fillna("")
        )
        rem["PD_Dialer_Agents"] = rem["PD_Dialer_Agents_By_Loan"].fillna("").where(
            rem["PD_Dialer_Agents_By_Loan"].fillna("").astype(str).ne(""),
            rem["PD_Dialer_Agents_By_Mobile"].fillna("")
        )
        # Flag repeated mobile numbers in Removed Cases; phone-level evidence
        # cannot uniquely identify which of those loans the call concerned.
        mobile_case_counts = rem[rem["Removed_Mobile_Norm"].ne("")].groupby("Removed_Mobile_Norm")["loan_id"].nunique()
        rem["Mobile_Shared_Removed_Cases"] = rem["Removed_Mobile_Norm"].map(mobile_case_counts).fillna(0).astype(int).gt(1)
        rem["PD_Match_Basis"] = np.select(
            [rem["PD_Dialer_Attempts_By_Loan"].gt(0), rem["PD_Dialer_Attempts_By_Mobile"].gt(0)],
            ["LOAN ID", "MOBILE NUMBER"], default="NO DIALER MATCH"
        )
        # Payment mapping by exact Loan ID.
        if not pay_df.empty:
            pay_summary = pay_df.groupby("loan_id").agg(
                Payment_Records=("loan_id", "size"),
                Total_Paid=("paid_amount", "sum"),
                Latest_Payment_Date=("paid_date", "max")
            ).reset_index()
            rem = rem.merge(pay_summary, on="loan_id", how="left")
        else:
            rem["Payment_Records"] = 0
            rem["Total_Paid"] = 0.0
            rem["Latest_Payment_Date"] = pd.NaT
        rem["Payment_Records"] = pd.to_numeric(rem["Payment_Records"], errors="coerce").fillna(0).astype(int)
        rem["Total_Paid"] = pd.to_numeric(rem["Total_Paid"], errors="coerce").fillna(0.0)
        rem["Disposition_Match"] = rem["Disposition_Records"].gt(0)
        rem["PD_Dialer_Match"] = rem["PD_Dialer_Attempts"].gt(0)
        rem["Payment_Match"] = rem["Payment_Records"].gt(0)
        # Undialed = no PD dialer call found by Loan ID OR normalized mobile.
        # Untouched = undialed AND no disposition record. Payment alone is not contact.
        rem["Undialed_Flag"] = ~rem["PD_Dialer_Match"]
        rem["Untouched_Flag"] = rem["Undialed_Flag"] & (~rem["Disposition_Match"])
        rem["Touched_Flag"] = ~rem["Untouched_Flag"]
        rem["Mapping_Status"] = np.select(
            [rem["Untouched_Flag"], rem["Disposition_Match"] & rem["PD_Dialer_Match"], rem["Disposition_Match"], rem["PD_Dialer_Match"]],
            ["UNTOUCHED / UNTOUCHED + UNDIALED", "DIALER + DISPOSITION", "DISPOSITION ONLY / UNDIALED", "DIALED ONLY"],
            default="NO ACTIVITY"
        )
        c1,c2,c3,c4,c5,c6 = st.columns(6)
        c1.metric("Removed Loans", f"{len(rem):,}")
        c2.metric("Undialed Cases", f"{int(rem['Undialed_Flag'].sum()):,}")
        c3.metric("Untouched Cases", f"{int(rem['Untouched_Flag'].sum()):,}")
        c4.metric("Allocation Matched", f"{int(rem['Allocation_Match'].sum()):,}")
        c5.metric("PD Dialer Matched", f"{int(rem['PD_Dialer_Match'].sum()):,}")
        c6.metric("Disposition Matched", f"{int(rem['Disposition_Match'].sum()):,}")
        st.caption("Undialed = no PD Dialer call matched by Loan ID or normalized mobile number. Untouched = Undialed + no Disposition Raw Dump record. Payment-only records do not count as collection contact. Shared mobile numbers are flagged because phone-level calls cannot be uniquely attributed to one loan.")
        search_removed = st.text_input("Search Loan ID / Customer / Mobile", key="removed_search")
        show_removed = rem.copy()
        if search_removed:
            qterm = search_removed.strip().lower()
            mask = show_removed["loan_id"].astype(str).str.lower().str.contains(qterm, na=False)
            for col in ["customer_name", "mobile_phone", "Allocation_customer_name"]:
                if col in show_removed.columns:
                    mask |= show_removed[col].astype(str).str.lower().str.contains(qterm, na=False)
            show_removed = show_removed[mask]
        display_cols = [c for c in [
            "loan_id","customer_name","mobile_phone","removed_date","Mapping_Status","Undialed_Flag","Untouched_Flag",
            "Allocation_Match","Allocation_agent_name","Allocation_amount_to_pay",
            "Disposition_Match","Disposition_Records","Latest_Disposition",
            "PD_Dialer_Match","PD_Match_Basis","PD_Dialer_Attempts","PD_Connected_Attempts",
            "PD_Dialer_Attempts_By_Loan","PD_Dialer_Attempts_By_Mobile","Mobile_Shared_Removed_Cases","PD_Last_Dial_Date",
            "Payment_Match","Payment_Records","Total_Paid","Latest_Payment_Date"
        ] if c in show_removed.columns]
        st.dataframe(show_removed[display_cols], use_container_width=True, hide_index=True)
        undialed = rem[rem["Undialed_Flag"]].copy()
        untouched = rem[rem["Untouched_Flag"]].copy()
        st.subheader("📵 Undialed Cases – No PD Dialer Call Match")
        st.dataframe(undialed[display_cols], use_container_width=True, hide_index=True)
        st.subheader("🟠 Untouched Cases – No Dialer or Disposition Activity")
        st.dataframe(untouched[display_cols], use_container_width=True, hide_index=True)
        unmatched = rem[~(rem["Allocation_Match"] & rem["Disposition_Match"] & rem["PD_Dialer_Match"] & rem["Payment_Match"])].copy()
        excel_download(
            "📥 Download Removed Cases Full Mapping Excel",
            "TrustPaisa_Removed_Cases_Reconciliation.xlsx",
            [("All Removed Cases", rem), ("Undialed Cases", undialed), ("Untouched Cases", untouched), ("Unmatched or Partial", unmatched)],
            "export_removed_cases"
        )

elif page == "👥 Agent Performance":
    module_header("Agent Performance","👥","Agent-level productivity, connectivity and payment conversion.",["AGENT MIS","PERFORMANCE"])
    a=x.groupby("agent_name").agg(
        Total_Calls=("status","size"),
        Connected=("connected_flag","sum"),
        PTP=("disposition_group",lambda s:s.eq("PTP").sum()),
        BPTP=("disposition_group",lambda s:s.eq("BPTP").sum()),
        Call_Back=("disposition_group",lambda s:s.eq("Call Back").sum()),
        Pay_Later=("disposition_group",lambda s:s.eq("Pay Later").sum()),
        Full_Paid=("disposition_group",lambda s:s.eq("Full Paid").sum()),
        Partial_Paid=("disposition_group",lambda s:s.eq("Partial Paid").sum()),
        RTP=("disposition_group",lambda s:s.eq("RTP").sum()),
    ).reset_index()
    a["Non-Connected"]=a["Total_Calls"]-a["Connected"]
    a["Connectivity %"]=(a["Connected"]/a["Total_Calls"]*100).round(2)
    a["Payment Conversion %"]=((a["Full_Paid"]+a["Partial_Paid"]+a["RTP"])/a["Total_Calls"]*100).round(2)
    a=a.sort_values(["PTP","Connectivity %"],ascending=False)
    st.dataframe(a,use_container_width=True,hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Agent Performance Excel", "TrustPaisa_Agent_Performance.xlsx", [("Agent Performance", a)], "export_agent")

# ---------------------------
# Date / Hour
# ---------------------------
elif page == "📅 Date & Hour MIS":
    module_header("Date & Hour MIS","📅","Daily and hourly operational productivity with connectivity tracking.",["DAILY","HOURLY"])
    daily=x.groupby("Date").agg(
        Total_Calls=("status","size"),
        Connected=("connected_flag","sum"),
        PTP=("disposition_group",lambda s:s.eq("PTP").sum()),
        BPTP=("disposition_group",lambda s:s.eq("BPTP").sum()),
        Call_Back=("disposition_group",lambda s:s.eq("Call Back").sum())
    ).reset_index()
    daily["Non-Connected"]=daily["Total_Calls"]-daily["Connected"]
    daily["Connectivity %"]=(daily["Connected"]/daily["Total_Calls"]*100).round(2)
    st.dataframe(daily,use_container_width=True,hide_index=True)

    section_title("⏰ Hourly Productivity","Calls, connected cases and PTP by hour.")
    h=x.groupby("Hour").agg(
        Total_Calls=("status","size"),
        Connected=("connected_flag","sum"),
        PTP=("disposition_group",lambda s:s.eq("PTP").sum())
    ).reset_index()
    h["Connectivity %"]=(h["Connected"]/h["Total_Calls"]*100).round(2)
    st.dataframe(h,use_container_width=True,hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Date & Hour MIS Excel", "TrustPaisa_Date_Hour_MIS.xlsx", [("Daily MIS", daily), ("Hourly MIS", h)], "export_date_hour")

# ---------------------------
# Disposition
# ---------------------------
elif page == "📞 Disposition Intelligence":
    module_header("Disposition Intelligence","📞","Disposition mix, standardized categories and customer-contact outcomes.",["DISPOSITION","CONNECTIVITY"])
    d=x["disposition"].value_counts().rename_axis("Disposition").reset_index(name="Count")
    d["% of Total"]=(d["Count"]/len(x)*100).round(2)
    st.dataframe(d,use_container_width=True,hide_index=True)

    section_title("Standardized Categories","Normalized operational outcome groups.")
    g=x["disposition_group"].value_counts().rename_axis("Category").reset_index(name="Count")
    g["% of Total"]=(g["Count"]/len(x)*100).round(2)
    st.dataframe(g,use_container_width=True,hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Disposition Intelligence Excel", "TrustPaisa_Disposition_Intelligence.xlsx", [("Disposition", d), ("Categories", g)], "export_disposition")

# ---------------------------
# PTP
# ---------------------------
elif page == "🤝 PTP / BPTP Tracker":
    module_header("PTP / BPTP Tracker","🤝","Promise-to-pay pipeline, broken PTP and follow-up recovery cases.",["PTP","BPTP","F-PTP"])
    p=x[x["disposition_group"].isin(["PTP","BPTP","F-PTP"])].copy()
    p["PTP Date"]=p["ptp_date"].dt.strftime("%d-%m-%Y").fillna("")
    p=p[["timestamp","agent_name","loan_id","email","status","disposition",
         "disposition_group","PTP Date","remark"]]
    p_export = p.sort_values("timestamp",ascending=False)
    st.dataframe(p_export,use_container_width=True,hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download PTP / BPTP Excel", "TrustPaisa_PTP_BPTP_Tracker.xlsx", [("PTP BPTP", p_export)], "export_ptp")

# ---------------------------
# Call Back / Pay Later / Partial Paid
# ---------------------------
elif page == "🔔 Call Back / Pay Later / Part Paid":
    module_header("Call Back · Pay Later · Partial Paid","🔔",
        "Active allocated loans whose latest follow-up outcome is Call Back, Pay Later or Partial Paid. Removed cases are excluded.",
        ["CALL BACK","PAY LATER","PARTIAL PAID","ACTIVE ONLY"])
    if alloc_df.empty:
        st.warning("No Allocation file has been imported yet. Upload the Allocation Excel from the sidebar — only loans in the current allocation are shown.")
    else:
        _calls_all = df
        if user["role"] == "Agent":
            _calls_all = df[df["agent_name"].str.casefold() == user["name"].strip().casefold()]
        fu_all, fu_stats = build_followup_view(_calls_all, x, alloc_df, removed_df)

        def _fu_kpi(label, value, small, color):
            return (f'<div class="kpi" style="border-top:3px solid {color}!important">'
                    f'<div class="label">{label}</div><div class="value" style="color:{color}">{value:,}</div>'
                    f'<div class="small">{small}</div></div>')
        cnt = fu_all["Disposition"].value_counts() if not fu_all.empty else pd.Series(dtype=int)
        k = st.columns(6)
        k[0].markdown(_fu_kpi("ACTIVE CASES", fu_stats["active"], "In allocation • not removed", "#38bdf8"), unsafe_allow_html=True)
        k[1].markdown(_fu_kpi("CALL BACK", int(cnt.get("Call Back", 0)), "Latest entry per loan", "#60a5fa"), unsafe_allow_html=True)
        k[2].markdown(_fu_kpi("PAY LATER", int(cnt.get("Pay Later", 0)), "Latest entry per loan", "#fbbf24"), unsafe_allow_html=True)
        k[3].markdown(_fu_kpi("PARTIAL PAID", int(cnt.get("Partial Paid", 0)), "Latest entry per loan", "#34d399"), unsafe_allow_html=True)
        k[4].markdown(_fu_kpi("REMOVED", fu_stats["removed"], "Excluded • in Removed Cases", "#f87171"), unsafe_allow_html=True)
        k[5].markdown(_fu_kpi("NOT IN ALLOCATION", fu_stats["not_allocated"], "Excluded • no allocation match", "#94a3b8"), unsafe_allow_html=True)

        if fu_all.empty:
            st.info("No active Call Back / Pay Later / Partial Paid loans match the current filters.")
        else:
            section_title("🎛️ Filters", "Narrow the list by outcome, allocation agent or search text.")
            f1, f2, f3 = st.columns([2, 2, 3])
            sel_groups = f1.multiselect("Disposition", FOLLOWUP_GROUPS, default=FOLLOWUP_GROUPS, key="fu_groups")
            agent_opts = sorted([a for a in fu_all["Allocation Agent"].unique() if a])
            sel_agents = f2.multiselect("Allocation Agent", agent_opts, key="fu_agents")
            term = f3.text_input("Search Loan ID / Name / Mobile", key="fu_search")
            hide_paid = st.checkbox("Hide loans whose latest call of any kind is Full Paid", value=False, key="fu_hide_paid")

            q = fu_all[fu_all["Disposition"].isin(sel_groups)]
            if sel_agents:
                q = q[q["Allocation Agent"].isin(sel_agents)]
            if hide_paid:
                q = q[q["Latest Disposition (Any)"].str.casefold() != "full paid"]
            if term:
                t = term.strip().lower()
                q = q[q["Loan ID"].str.lower().str.contains(t, na=False)
                      | q["Cx Name"].str.lower().str.contains(t, na=False)
                      | q["Cx Mobile Number"].str.contains(t, na=False)]

            section_title("📊 Breakdown", "Active cases by allocation agent and by Current DPD bucket.")
            b1, b2 = st.columns(2)
            by_agent = (q.assign(**{"Allocation Agent": q["Allocation Agent"].replace("", "Unassigned")})
                          .pivot_table(index="Allocation Agent", columns="Disposition", values="Loan ID", aggfunc="count", fill_value=0))
            for g in FOLLOWUP_GROUPS:
                if g not in by_agent.columns: by_agent[g] = 0
            by_agent = by_agent[FOLLOWUP_GROUPS]
            by_agent["Total"] = by_agent.sum(axis=1)
            b1.dataframe(by_agent.sort_values("Total", ascending=False).reset_index(), use_container_width=True, hide_index=True)
            bins = [-1, 30, 60, 90, 180, 365, 10**9]
            labels = ["0-30", "31-60", "61-90", "91-180", "181-365", "365+"]
            bucket = pd.cut(q["Current DPD"], bins=bins, labels=labels)
            by_dpd = (q.assign(**{"DPD Bucket": bucket})
                        .pivot_table(index="DPD Bucket", columns="Disposition", values="Loan ID", aggfunc="count", fill_value=0, observed=False))
            for g in FOLLOWUP_GROUPS:
                if g not in by_dpd.columns: by_dpd[g] = 0
            by_dpd = by_dpd[FOLLOWUP_GROUPS]
            by_dpd["Total"] = by_dpd.sum(axis=1)
            b2.dataframe(by_dpd.reset_index(), use_container_width=True, hide_index=True)

            section_title(f"📋 Case List • {len(q):,} of {len(fu_all):,} active loans", "Latest entry per Loan ID, sorted by outcome and most recent call.")
            _colors = {"Call Back": "background-color:rgba(96,165,250,.18);color:#93c5fd;font-weight:700",
                       "Pay Later": "background-color:rgba(251,191,36,.16);color:#fcd34d;font-weight:700",
                       "Partial Paid": "background-color:rgba(52,211,153,.16);color:#6ee7b7;font-weight:700"}
            _fn = lambda val: _colors.get(val, "")
            try:
                _sty = q.style.map(_fn, subset=["Disposition"]) if hasattr(q.style, "map") else q.style.applymap(_fn, subset=["Disposition"])
                st.dataframe(_sty, use_container_width=True, hide_index=True,
                             column_config={"Current DPD": st.column_config.NumberColumn("Current DPD", format="%d"),
                                            "Entries": st.column_config.NumberColumn("Entries", format="%d")})
            except Exception:
                st.dataframe(q, use_container_width=True, hide_index=True)

            section_title("📥 Excel Export", "Download the filtered case list and summary as a formatted workbook.")
            export = q.copy()
            export["Cx Mobile Number"] = pd.to_numeric(export["Cx Mobile Number"], errors="coerce").astype("Int64")
            summary = pd.DataFrame({
                "Item": ["Entries (Call Back / Pay Later / Partial Paid)", "Unique loans", "Removed (excluded)",
                         "Not in Allocation (excluded)", "Active cases", "Call Back", "Pay Later", "Partial Paid"],
                "Count": [fu_stats["entries"], fu_stats["unique"], fu_stats["removed"], fu_stats["not_allocated"],
                          fu_stats["active"], int(cnt.get("Call Back", 0)), int(cnt.get("Pay Later", 0)), int(cnt.get("Partial Paid", 0))]})
            excel_download("📥 Download Call Back / Pay Later / Partial Paid Excel", "TrustPaisa_CallBack_PayLater_PartialPaid.xlsx",
                           [("Active Cases", export), ("By Agent", by_agent.reset_index()), ("By DPD", by_dpd.reset_index()), ("Summary", summary)], "export_followup")

# ---------------------------
# Customer 360
# ---------------------------
elif page == "👤 Customer 360":
    module_header("Customer 360","👤","Searchable customer and loan interaction history across the CRM.",["SEARCH","HISTORY"])
    search=st.text_input("Search Loan ID / Email / Agent / Remark")
    z=x.copy()
    if search:
        q=search.lower()
        mask=(
            z["loan_id"].str.lower().str.contains(q,na=False) |
            z["email"].str.lower().str.contains(q,na=False) |
            z["agent_name"].str.lower().str.contains(q,na=False) |
            z["remark"].str.lower().str.contains(q,na=False) |
            z["disposition"].str.lower().str.contains(q,na=False)
        )
        z=z[mask]
    z_export = z.sort_values("timestamp",ascending=False)[
        ["timestamp","loan_id","email","agent_name","status",
         "disposition","disposition_group","ptp_date","remark"]
    ]
    st.dataframe(z_export, use_container_width=True, hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Customer 360 Excel", "TrustPaisa_Customer_360.xlsx", [("Customer 360", z_export)], "export_customer360")

# ---------------------------
# Loan Attempt Analysis
# ---------------------------
elif page == "🎯 Loan Attempt Analysis":
    module_header("Loan Attempt Analysis","🎯","Attempt depth, connectivity, agents, dates and disposition history by Loan ID.",["LOAN 360","ATTEMPTS"])
    st.caption("One row per unique Loan ID with total attempts, agents, dates, connectivity and disposition history.")

    loan_df = x[x["loan_id"].ne("")].copy()

    if loan_df.empty:
        st.warning("No Loan IDs are available in the imported data.")
        st.stop()

    loan_df["Connected_Flag"] = loan_df["status"].str.lower().eq("connected")
    loan_df["Non_Connected_Flag"] = ~loan_df["Connected_Flag"]

    summary = loan_df.groupby("loan_id").agg(
        Total_Attempts=("loan_id","size"),
        Connected=("Connected_Flag","sum"),
        Non_Connected=("Non_Connected_Flag","sum"),
        First_Attempt=("timestamp","min"),
        Last_Attempt=("timestamp","max"),
        Agents=("agent_name", lambda s: ", ".join(sorted(set(v for v in s if v)))),
        Dates=("Date", lambda s: ", ".join(sorted(set(str(v) for v in s if pd.notna(v))))),
        Dispositions=("disposition", lambda s: ", ".join(sorted(set(v for v in s if v)))),
    ).reset_index()

    summary["Connectivity %"] = (
        summary["Connected"] / summary["Total_Attempts"] * 100
    ).round(2)

    summary["Attempts Band"] = pd.cut(
        summary["Total_Attempts"],
        bins=[0,1,2,3,5,10,np.inf],
        labels=["1 Attempt","2 Attempts","3 Attempts","4-5 Attempts","6-10 Attempts","11+ Attempts"]
    )

    summary = summary.rename(columns={"loan_id":"Loan ID"})
    summary = summary.sort_values(["Total_Attempts","Last_Attempt"], ascending=[False,False])

    c1,c2,c3 = st.columns(3)
    c1.metric("Unique Loan IDs", f"{len(summary):,}")
    c2.metric("Loans Attempted 3+ Times", f"{(summary['Total_Attempts'] >= 3).sum():,}")
    c3.metric("Loans Attempted 1 Time", f"{(summary['Total_Attempts'] == 1).sum():,}")

    section_title("Loan-wise Summary","One row per Loan ID with attempt depth and disposition history.")
    st.dataframe(summary, use_container_width=True, hide_index=True)

    section_title("Selected Loan History","Detailed interaction timeline for the selected Loan ID.")
    selected_loan = st.text_input("Enter Loan ID to view complete attempt history")
    if selected_loan:
        history = loan_df[
            loan_df["loan_id"].astype(str).str.contains(selected_loan.strip(), case=False, na=False)
        ].copy()

        if history.empty:
            st.warning("No matching Loan ID found.")
        else:
            history = history.sort_values("timestamp", ascending=True)
            st.dataframe(
                history[
                    ["timestamp","loan_id","agent_name","status","disposition",
                     "disposition_group","ptp_date","remark"]
                ],
                use_container_width=True,
                hide_index=True
            )

    section_title("Agent-wise Loan Attempts","Attempt volume and connectivity by agent.")
    agent_loan = loan_df.groupby("agent_name").agg(
        Unique_Loans=("loan_id","nunique"),
        Total_Attempts=("loan_id","size"),
        Connected=("Connected_Flag","sum"),
        Non_Connected=("Non_Connected_Flag","sum"),
    ).reset_index()

    agent_loan["Attempts per Loan"] = (
        agent_loan["Total_Attempts"] / agent_loan["Unique_Loans"]
    ).round(2)
    agent_loan["Connectivity %"] = (
        agent_loan["Connected"] / agent_loan["Total_Attempts"] * 100
    ).round(2)

    st.dataframe(
        agent_loan.sort_values("Total_Attempts", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    section_title("Disposition History by Loan","Disposition frequency by Loan ID.")
    disp_loan = loan_df.groupby(["loan_id","disposition"]).size().reset_index(name="Attempts")
    disp_loan = disp_loan.rename(columns={"loan_id":"Loan ID"})
    disp_loan_export = disp_loan.sort_values(["Loan ID","Attempts"], ascending=[True,False])
    st.dataframe(disp_loan_export, use_container_width=True, hide_index=True)
    history_export = history[["timestamp","loan_id","agent_name","status","disposition","disposition_group","ptp_date","remark"]].copy() if 'history' in locals() and not history.empty else None
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Loan Attempt Analysis Excel", "TrustPaisa_Loan_Attempt_Analysis.xlsx", [("Loan Summary", summary), ("Agent Attempts", agent_loan), ("Disposition History", disp_loan_export), ("Selected Loan History", history_export)], "export_loan_attempt")

# ---------------------------
# Loan ID Connectivity
# ---------------------------
elif page == "📅 Loan ID Connectivity":
    module_header("Loan ID Connectivity","📅","Date-wise connectivity and attempt analysis at Loan ID level.",["DATE","LOAN ID"])
    st.caption("Unique Loan ID + Date with Connected / Non-Connected attempts and agent details.")

    loan_df = x[x["loan_id"].ne("")].copy()
    if loan_df.empty:
        st.warning("No Loan IDs are available in the imported data.")
        st.stop()

    loan_df["Connected_Flag"] = loan_df["status"].str.lower().eq("connected")
    loan_df["Non_Connected_Flag"] = ~loan_df["Connected_Flag"]

    daily_loan = loan_df.groupby(["Date","loan_id"]).agg(
        Total_Attempts=("loan_id","size"),
        Connected=("Connected_Flag","sum"),
        Non_Connected=("Non_Connected_Flag","sum"),
        Agents=("agent_name", lambda s: ", ".join(sorted(set(v for v in s if v)))),
        Dispositions=("disposition", lambda s: ", ".join(sorted(set(v for v in s if v)))),
    ).reset_index()

    daily_loan["Connectivity %"] = (
        daily_loan["Connected"] / daily_loan["Total_Attempts"] * 100
    ).round(2)

    daily_loan = daily_loan.rename(columns={"loan_id":"Loan ID"})
    daily_loan = daily_loan.sort_values(["Date","Loan ID"], ascending=[False,True])

    section_title("Date + Loan ID","Daily attempt and connectivity detail.")
    st.dataframe(daily_loan, use_container_width=True, hide_index=True)

    section_title("Date-wise Unique Loan Connectivity","Unique loans and attempts by date.")
    date_loan = loan_df.groupby("Date").agg(
        Unique_Loans=("loan_id","nunique"),
        Total_Attempts=("loan_id","size"),
        Connected=("Connected_Flag","sum"),
        Non_Connected=("Non_Connected_Flag","sum"),
    ).reset_index()

    date_loan["Connectivity %"] = (
        date_loan["Connected"] / date_loan["Total_Attempts"] * 100
    ).round(2)

    st.dataframe(date_loan.sort_values("Date", ascending=False),
                 use_container_width=True, hide_index=True)

    section_title("Agent + Date + Loan ID","Operational detail by agent, date and loan.")
    agent_date_loan = loan_df.groupby(["Date","agent_name","loan_id"]).agg(
        Attempts=("loan_id","size"),
        Connected=("Connected_Flag","sum"),
        Non_Connected=("Non_Connected_Flag","sum"),
        Dispositions=("disposition", lambda s: ", ".join(sorted(set(v for v in s if v)))),
    ).reset_index()

    agent_date_loan["Connectivity %"] = (
        agent_date_loan["Connected"] / agent_date_loan["Attempts"] * 100
    ).round(2)

    agent_date_loan = agent_date_loan.rename(
        columns={"agent_name":"Agent Name","loan_id":"Loan ID"}
    )

    agent_date_loan_export = agent_date_loan.sort_values(["Date","Agent Name","Loan ID"], ascending=[False,True,True])
    st.dataframe(agent_date_loan_export, use_container_width=True, hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Loan ID Connectivity Excel", "TrustPaisa_Loan_ID_Connectivity.xlsx", [("Date Loan", daily_loan), ("Date Summary", date_loan), ("Agent Date Loan", agent_date_loan_export)], "export_loan_connectivity")

# ---------------------------
# Loan ID Disposition Analysis
# ---------------------------
elif page == "📊 Loan ID Disposition Analysis":
    module_header("Loan ID Disposition Analysis","📊","Loan-wise disposition counts and complete disposition history.",["LOAN × DISPOSITION"])
    st.caption("Loan-wise disposition counts — see exactly how many times each Loan ID received each disposition.")

    loan_df = x[x["loan_id"].ne("")].copy()

    if loan_df.empty:
        st.warning("No Loan IDs are available in the imported data.")
        st.stop()

    # One row per Loan ID, one column per disposition, with attempt counts.
    pivot = pd.crosstab(loan_df["loan_id"], loan_df["disposition"])

    # Make the common dispositions visible first, followed by any other dispositions.
    preferred = [
        "PTP", "BPTP", "B - PTP", "F-PTP", "Call Back",
        "Full Paid", "Partial Paid", "Pay Later", "RTP",
        "No Answer", "Busy", "Switched-off", "Not reachable",
        "Disconnect", "Call forwarding"
    ]
    ordered = [c for c in preferred if c in pivot.columns]
    ordered += [c for c in pivot.columns if c not in ordered]
    pivot = pivot[ordered]

    pivot.insert(0, "Total Attempts", pivot.sum(axis=1))
    pivot["Unique Dispositions"] = (pivot > 0).sum(axis=1)

    # Add agents and dates for operational tracking.
    meta = loan_df.groupby("loan_id").agg(
        Agents=("agent_name", lambda s: ", ".join(sorted(set(v for v in s if v)))),
        Dates=("Date", lambda s: ", ".join(sorted(set(str(v) for v in s if pd.notna(v))))),
        First_Attempt=("timestamp", "min"),
        Last_Attempt=("timestamp", "max"),
    )

    result = pivot.join(meta).reset_index().rename(columns={"loan_id": "Loan ID"})
    result = result[[
        "Loan ID", "Total Attempts", "Unique Dispositions",
        "Agents", "Dates", "First_Attempt", "Last_Attempt"
    ] + ordered]

    result = result.sort_values(
        ["Total Attempts", "Last_Attempt"],
        ascending=[False, False]
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Unique Loan IDs", f"{len(result):,}")
    c2.metric("Total Disposition Attempts", f"{len(loan_df):,}")
    c3.metric("Loans with Multiple Dispositions", f"{(result['Unique Dispositions'] > 1).sum():,}")

    section_title("Loan ID × Disposition Count","Count of each disposition recorded for every Loan ID.")
    st.dataframe(result, use_container_width=True, hide_index=True)

    section_title("Disposition Summary","Overall disposition volume and unique-loan coverage.")
    summary = (
        loan_df["disposition"]
        .value_counts()
        .rename_axis("Disposition")
        .reset_index(name="Count")
    )
    summary["% of Attempts"] = (summary["Count"] / len(loan_df) * 100).round(2)
    summary["Unique Loans"] = summary["Disposition"].map(
        loan_df.groupby("disposition")["loan_id"].nunique()
    )
    st.dataframe(summary, use_container_width=True, hide_index=True)

    section_title("Selected Loan Disposition History","Chronological disposition history for the selected Loan ID.")
    selected_loan = st.text_input("Enter Loan ID")
    if selected_loan:
        history = loan_df[
            loan_df["loan_id"].astype(str).str.contains(
                selected_loan.strip(), case=False, na=False
            )
        ].copy()

        if history.empty:
            st.warning("No matching Loan ID found.")
        else:
            history["Date"] = history["timestamp"].dt.strftime("%d-%m-%Y %H:%M:%S")
            history = history.sort_values("timestamp")
            history_export = history[[
                "Date", "loan_id", "agent_name", "status",
                "disposition", "disposition_group", "ptp_date", "remark"
            ]].rename(columns={"loan_id":"Loan ID", "agent_name":"Agent Name"})
            st.dataframe(history_export, use_container_width=True, hide_index=True)

    history_export2 = history_export if 'history_export' in locals() else None
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Loan ID Disposition Excel", "TrustPaisa_Loan_ID_Disposition.xlsx", [("Loan Disposition", result), ("Disposition Summary", summary), ("Selected Loan History", history_export2)], "export_loan_disposition")

# ---------------------------
# Payment
# ---------------------------
elif page == "💰 Payment Tracker":
    module_header(
        "Payment Tracker","💰",
        "Actual paid MIS with weekly/monthly history, Loan ID reconciliation and recovery value.",
        ["PAYMENT MIS","WEEKLY / MONTHLY","RECOVERY"]
    )

    if pay_df.empty:
        st.info("💰 No Paid MIS uploaded yet. Upload a weekly or monthly Paid File from the sidebar.")
    else:
        pview=pay_df.copy()
        period_types=["All"] + sorted([v for v in pview["period_type"].unique() if v])
        selected_type=st.selectbox("Payment Period Type",period_types,key="pay_period_type_filter")
        if selected_type!="All":
            pview=pview[pview["period_type"].eq(selected_type)]

        period_labels=["All"] + sorted([v for v in pview["period_label"].unique() if v],reverse=True)
        selected_label=st.selectbox("Payment Period",period_labels,key="pay_period_label_filter")
        if selected_label!="All":
            pview=pview[pview["period_label"].eq(selected_label)]

        c1,c2,c3,c4=st.columns(4)
        payment_count=len(pview)
        paid_loans=pview["loan_id"].nunique()
        paid_value=float(pview["paid_amount"].sum())
        avg_payment=paid_value/payment_count if payment_count else 0
        c1.metric("Paid Records",f"{payment_count:,}")
        c2.metric("Paid Loans",f"{paid_loans:,}")
        c3.metric("Paid Value",f"₹{paid_value:,.2f}")
        c4.metric("Avg Payment",f"₹{avg_payment:,.2f}")

        display=pview[[
            "paid_date","loan_id","customer_name","agent_name","paid_amount",
            "payment_status","transaction_id","period_type","period_label","source_file"
        ]].copy()
        display=display.rename(columns={
            "paid_date":"Paid Date","loan_id":"Loan ID","customer_name":"Customer",
            "agent_name":"Agent","paid_amount":"Paid Value","payment_status":"Payment Status",
            "transaction_id":"Transaction ID","period_type":"Period Type",
            "period_label":"Period","source_file":"Source File"
        })
        if "Paid Value" in display.columns:
            display["Paid Value"]=display["Paid Value"].map(lambda v:f"₹{float(v):,.2f}")
        st.dataframe(display,use_container_width=True,hide_index=True)

        section_title(
            "📊 Payment by Period",
            "Cumulative history is retained; filter by weekly or monthly upload period."
        )
        period_summary=pview.groupby(
            ["period_type","period_label"],dropna=False
        ).agg(
            Paid_Records=("loan_id","size"),
            Paid_Loans=("loan_id","nunique"),
            Paid_Value=("paid_amount","sum")
        ).reset_index().sort_values(
            ["period_type","period_label"],ascending=[True,False]
        )
        period_summary["Paid_Value"]=period_summary["Paid_Value"].map(lambda v:f"₹{float(v):,.2f}")
        st.dataframe(period_summary,use_container_width=True,hide_index=True)

        section_title("📥 Excel Export","Download the selected payment period.")
        excel_download(
            "📥 Download Payment Tracker Excel",
            "TrustPaisa_Payment_Tracker.xlsx",
            [("Payment Tracker",display),("Period Summary",period_summary)],
            "export_payment"
        )

# ---------------------------
# Data health
# ---------------------------
elif page == "🩺 Data Health Check":
    module_header("Data Health Check","🩺","Cross-check Disposition, Allocation, Paid and Removed Cases dumps on Loan ID in one place.",["QA","RECONCILIATION","LOAN ID"])

    def _ids(frame, col="loan_id"):
        if frame is None or frame.empty or col not in frame.columns:
            return set()
        s = frame[col].fillna("").astype(str).str.strip()
        return set(s[s != ""])

    ids_disp = _ids(shared_df)
    ids_alloc_all = _ids(alloc_df)
    ids_alloc = _ids(alloc_active)
    ids_pay = _ids(pay_df)
    ids_rem = _ids(removed_df)

    alloc_value = float(alloc_active["amount_to_pay"].sum()) if not alloc_active.empty else 0.0
    pay_value = float(pay_df["paid_amount"].sum()) if not pay_df.empty else 0.0
    if not shared_df.empty and shared_df["timestamp"].notna().any():
        d_from = shared_df["timestamp"].min().strftime("%d %b %Y"); d_to = shared_df["timestamp"].max().strftime("%d %b %Y")
        d_range = f"{d_from} → {d_to}"
    else:
        d_range = "no valid dates"

    k = st.columns(4)
    k[0].markdown(kpi("DISPOSITION", f"{len(shared_df):,}", f"{len(ids_disp):,} unique loans • {d_range}"), unsafe_allow_html=True)
    k[1].markdown(kpi("ALLOCATION", f"{len(ids_alloc):,}", f"₹{alloc_value:,.0f} • file has {len(ids_alloc_all):,} loans"), unsafe_allow_html=True)
    k[2].markdown(kpi("PAID", f"{len(pay_df):,}", f"{len(ids_pay):,} unique loans • ₹{pay_value:,.0f}"), unsafe_allow_html=True)
    k[3].markdown(kpi("REMOVED", f"{len(ids_rem):,}", f"{len(ids_rem & ids_alloc_all):,} of them are in Allocation file"), unsafe_allow_html=True)

    disp_not_alloc = sorted(ids_disp - ids_alloc) if ids_alloc else []
    alloc_not_dialed = sorted(ids_alloc - ids_disp) if ids_disp else []
    paid_not_alloc = sorted(ids_pay - ids_alloc_all) if ids_alloc_all else []
    removed_still_alloc = sorted(ids_rem & ids_alloc) if ids_alloc else []
    removed_but_called = sorted(ids_rem & ids_disp)

    n_disp = len(shared_df)
    blank_ts = int(shared_df["timestamp"].isna().sum()) if n_disp else 0
    blank_agent = int(shared_df["agent_name"].eq("").sum()) if n_disp else 0
    blank_disp = int(shared_df["disposition"].eq("").sum()) if n_disp else 0
    blank_loan = int(shared_df["loan_id"].eq("").sum()) if n_disp else 0
    zero_amt = int((alloc_active["amount_to_pay"] <= 0).sum()) if not alloc_active.empty else 0
    pay_no_date = int(pay_df["paid_date"].isna().sum()) if not pay_df.empty else 0
    unknown_groups = 0
    if n_disp:
        known = {"PTP","BPTP","F-PTP","Call Back","Full Paid","Partial Paid","Pay Later","RTP","Non-Connected","Other","Blank"}
        unknown_groups = int((~shared_df["disposition_group"].isin(known) & shared_df["disposition"].ne("")).sum())

    checks = [
        ("Disposition rows with blank Loan ID", blank_loan, 0),
        ("Disposition rows with unreadable date/time", blank_ts, 0),
        ("Disposition rows with blank Agent", blank_agent, 0),
        ("Disposition rows with blank Disposition", blank_disp, 0),
        ("Disposition loans NOT in Allocation", len(disp_not_alloc), 0),
        ("Allocated loans with NO disposition (not dialed)", len(alloc_not_dialed), None),
        ("Paid loans NOT in Allocation file", len(paid_not_alloc), 0),
        ("Payment rows with no date", pay_no_date, 0),
        ("Removed loans still counted in active Allocation", len(removed_still_alloc), 0),
        ("Removed loans that still have disposition calls", len(removed_but_called), None),
        ("Allocation loans with zero Amount to Pay", zero_amt, 0),
        ("Dispositions outside the known groups (shown as-is)", unknown_groups, None),
    ]
    rows = []
    for name, cnt, expect in checks:
        if expect is None:
            badge = "ok" if cnt == 0 else "warn"
        else:
            badge = "ok" if cnt == expect else "bad"
        rows.append((name, cnt, badge))

    section_title("✅ Reconciliation Checks", "Red = should be zero. Amber = review. Green = clean.")
    html = '<div class="panel"><table style="width:100%;border-collapse:collapse;font-size:13.5px;">'
    for name, cnt, badge in rows:
        label = {"ok": "CLEAN", "warn": "REVIEW", "bad": "FIX"}[badge]
        html += (f'<tr style="border-bottom:1px solid rgba(125,170,230,.10);"><td style="padding:10px 6px;color:#dbe8fa;">{name}</td>'
                 f'<td style="padding:10px 6px;text-align:right;font-weight:800;color:#f8fafc;font-variant-numeric:tabular-nums;">{cnt:,}</td>'
                 f'<td style="padding:10px 6px;text-align:right;width:90px;"><span class="tp-badge {badge}">{label}</span></td></tr>')
    html += '</table></div>'
    st.markdown(html, unsafe_allow_html=True)

    section_title("🔎 Source Summary", "What each dump currently holds.")
    src_rows = pd.DataFrame([
        {"Source":"Disposition","Records":len(shared_df),"Unique Loans":len(ids_disp),"Value":"-","Period / Note":d_range},
        {"Source":"Allocation (active)","Records":len(alloc_active),"Unique Loans":len(ids_alloc),"Value":f"₹{alloc_value:,.2f}","Period / Note":(alloc_df["source_file"].iloc[-1] if not alloc_df.empty else "-")},
        {"Source":"Paid MIS","Records":len(pay_df),"Unique Loans":len(ids_pay),"Value":f"₹{pay_value:,.2f}","Period / Note":(", ".join(sorted(pay_df["period_label"].unique())[:6]) if not pay_df.empty else "-")},
        {"Source":"Removed Cases","Records":len(removed_df),"Unique Loans":len(ids_rem),"Value":"-","Period / Note":("excluded from allocation" if exclude_removed else "included in allocation")},
    ])
    st.dataframe(src_rows, use_container_width=True, hide_index=True)

    section_title("📋 Mismatch Loan IDs", "Open a list to see the exact Loan IDs.")
    lists = [
        ("Disposition loans not in Allocation", disp_not_alloc),
        ("Allocated loans with no disposition", alloc_not_dialed),
        ("Paid loans not in Allocation", paid_not_alloc),
        ("Removed loans still in active Allocation", removed_still_alloc),
        ("Removed loans with disposition calls", removed_but_called),
    ]
    sheets = []
    for title, ids in lists:
        with st.expander(f"{title} — {len(ids):,}"):
            frame = pd.DataFrame({"Loan ID": ids})
            st.dataframe(frame.head(2000), use_container_width=True, hide_index=True)
        sheets.append((title[:31], pd.DataFrame({"Loan ID": ids})))
    sheets.insert(0, ("Checks", pd.DataFrame(rows, columns=["Check","Count","Status"])))
    excel_download("📥 Download Data Health Excel", "TrustPaisa_Data_Health.xlsx", sheets, "export_health")

# ---------------------------
# Raw
# ---------------------------
elif page == "📦 Raw Data":
    module_header("CRM Raw Data","📦","Complete filtered CRM dataset for operational review and export.",["RAW","EXPORT"])
    raw_export = x.sort_values("timestamp",ascending=False)
    st.caption(f"Showing the latest {min(len(raw_export),5000):,} of {len(raw_export):,} records on screen. The Excel download contains all records.")
    st.dataframe(raw_export.head(5000),use_container_width=True,hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Raw CRM Data Excel", "TrustPaisa_CRM_Raw_Data.xlsx", [("CRM Data", raw_export)], "export_raw")

# ---------------------------
# User Management
# ---------------------------
elif page == "👤 User Management":
    if user["role"] != "Admin":
        st.error("Admin access required.")
        st.stop()

    module_header("User Management","👤","Admin controls for users, access roles, activation and login history.",["ADMIN","RBAC"])

    with st.expander("🔑 Change My Password"):
        with st.form("change_my_password"):
            old_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password", type="password")
            confirm_pw = st.text_input("Confirm New Password", type="password")
            change = st.form_submit_button("Change Password", use_container_width=True)

        if change:
            if authenticate(user["username"], old_pw) is None:
                st.error("Current password is incorrect.")
            elif not new_pw or new_pw != confirm_pw:
                st.error("New passwords do not match.")
            else:
                with db() as con:
                    con.execute(
                        "UPDATE users SET password_hash=? WHERE id=?",
                        (hash_password(new_pw), user["id"])
                    )
                st.success("Password changed. Please log in again.")
                logout()

    with st.expander("➕ Create New User", expanded=True):
        with st.form("create_user"):
            c1,c2,c3 = st.columns(3)
            emp_id = c1.text_input("Employee ID")
            name = c2.text_input("Name")
            username_new = c3.text_input("Username")

            c4,c5,c6 = st.columns(3)
            password_new = c4.text_input("Password", type="password")
            role_new = c5.selectbox("Role", ROLES)
            team_new = c6.text_input("Team")

            process_new = st.text_input("Process")
            create = st.form_submit_button("Create User", use_container_width=True)

        if create:
            if not all([emp_id.strip(), name.strip(), username_new.strip(), password_new]):
                st.error("Employee ID, Name, Username and Password are required.")
            else:
                try:
                    with db() as con:
                        con.execute("""
                            INSERT INTO users(
                                employee_id,name,username,password_hash,role,team,process,active,created_at
                            ) VALUES(?,?,?,?,?,?,?,?,?)
                        """, (
                            emp_id.strip(), name.strip(), username_new.strip(),
                            hash_password(password_new), role_new,
                            team_new.strip(), process_new.strip(), 1,
                            datetime.now().isoformat(timespec="seconds")
                        ))
                    st.success(f"User {username_new} created.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Employee ID or Username already exists.")

    with db() as con:
        users = pd.read_sql_query("""
            SELECT id,employee_id,name,username,role,team,process,active,created_at
            FROM users ORDER BY id
        """, con)

    section_title("👥 Users","Active and inactive CRM accounts.")
    st.dataframe(users, use_container_width=True, hide_index=True)

    if not users.empty:
        selected_id = st.selectbox("Select User ID", users["id"].tolist())
        selected = users[users["id"] == selected_id].iloc[0]
        action = "Deactivate User" if int(selected["active"]) else "Activate User"

        if st.button(action, use_container_width=True):
            new_status = 0 if int(selected["active"]) else 1
            with db() as con:
                con.execute("UPDATE users SET active=? WHERE id=?", (new_status, int(selected_id)))
            st.success("User status updated.")
            st.rerun()

    section_title("🔐 Login History","Latest authentication events.")
    with db() as con:
        logs = pd.read_sql_query("""
            SELECT username,login_at,success
            FROM login_log ORDER BY id DESC LIMIT 100
        """, con)

    logs["success"] = logs["success"].map({1:"Success",0:"Failed"})
    st.dataframe(logs, use_container_width=True, hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download User Management Excel", "TrustPaisa_User_Management.xlsx", [("Users", users), ("Login History", logs)], "export_users")

# ---------------------------
# Import history
# ---------------------------
else:
    module_header("Import History","📑","Audit trail of Excel uploads and records imported into the shared CRM.",["AUDIT","IMPORT LOG"])
    with db() as con:
        history=pd.read_sql_query(
            "SELECT imported_at,file_name,rows_imported,sheet_name FROM import_log ORDER BY id DESC",
            con
        )
    st.dataframe(history,use_container_width=True,hide_index=True)
    section_title("📥 Excel Export","Download the current module view as a formatted workbook.")
    excel_download("📥 Download Import History Excel", "TrustPaisa_Import_History.xlsx", [("Import History", history)], "export_import_history")

# ---------------------------
# Footer
# ---------------------------
st.markdown("""
<div style="text-align:center;padding:28px 0 8px;color:#64748b;font-size:12px;">
    <div style="font-weight:700;color:#94a3b8;">TrustPaisa Disposition CRM</div>
    <div>Made By : <strong style="color:#38bdf8;">Deepak Kumar S</strong><br><span style="color:#94a3b8;">Quality Analyst</span><br><strong style="color:#f8fafc;">Fairdebt Solutions Pvt. Ltd</strong></div>
    <div>Collection MIS • CRM • Productivity • Disposition Intelligence</div>
</div>
""", unsafe_allow_html=True)

# ---------------------------
# Global backup export
# ---------------------------
st.sidebar.divider()
excel_download("📥 Download Complete CRM Excel", "TrustPaisa_CRM_Complete_Export.xlsx", [("CRM Data", x)], "export_complete")


st.markdown("""
<div class="tp-footer">
<strong>TrustPaisa Disposition CRM</strong><br>
Made By: Deepak Kumar S • Quality Analyst • Fairdebt Solutions Pvt. Ltd
</div>
""", unsafe_allow_html=True)
