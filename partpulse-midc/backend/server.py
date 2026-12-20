#!/usr/bin/env python3
"""
PartPulse MIDC — Full-Stack End-to-End Backend Server
Zero external dependencies (Python 3.9+ stdlib only: http.server + sqlite3).

Run:
    python3 backend/server.py
Then open:
    http://localhost:8080
"""

from __future__ import annotations

import json
import mimetypes
import os
import re
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = BACKEND_DIR / "partpulse.db"
PORT = int(os.environ.get("PARTPULSE_PORT", "8080"))
HOST = os.environ.get("PARTPULSE_HOST", "127.0.0.1")

DB_LOCK = threading.Lock()
SERVER_STARTED_AT = time.time()

# ---------------------------------------------------------------------------
# Seed Data — Nagpur Industrial Clusters (Hingna MIDC, Butibori MIDC, MIHAN)
# ---------------------------------------------------------------------------
REQUESTER_NODE = {
    "id": "org-req",
    "name": "Apex Gears & Turning Pvt Ltd",
    "cluster": "Hingna MIDC",
    "plot": "Plot E-04, Road 6, Hingna MIDC, Nagpur",
    "type": "factory",
    "phone": "+91 98230 11204",
    "contact": "Ramesh Deshmukh (Maint. Head)",
    "x": 245,
    "y": 185,
}

SEED_ORGS = [
    {
        "id": "org-1",
        "name": "Vidarbha Precision Works",
        "cluster": "Hingna MIDC",
        "plot": "Plot E-14, Phase II, Hingna MIDC",
        "type": "factory",
        "distance_km": 1.8,
        "eta_mins": 16,
        "trust_score": 96,
        "response_mins": 4,
        "contact": "Sandeep Kulkarni",
        "phone": "+91 98231 44510",
        "record_style": "Paper Ledger + Excel",
        "x": 315,
        "y": 155,
    },
    {
        "id": "org-2",
        "name": "Nagpur Bearing & Mill Store",
        "cluster": "Hingna T-Point",
        "plot": "Shop 12, Hingna T-Point Commercial",
        "type": "dealer",
        "distance_km": 2.4,
        "eta_mins": 21,
        "trust_score": 94,
        "response_mins": 6,
        "contact": "Mahesh Agrawal",
        "phone": "+91 94221 78022",
        "record_style": "Tally + WhatsApp Lists",
        "x": 410,
        "y": 130,
    },
    {
        "id": "org-3",
        "name": "Orange City CNC & Hydraulics",
        "cluster": "Butibori MIDC",
        "plot": "Plot B-22, Sector A, Butibori MIDC",
        "type": "repair",
        "distance_km": 11.4,
        "eta_mins": 38,
        "trust_score": 92,
        "response_mins": 9,
        "contact": "Prashant Tiwari",
        "phone": "+91 98901 66341",
        "record_style": "Basic Excel Sheet",
        "x": 270,
        "y": 310,
    },
    {
        "id": "org-4",
        "name": "MIHAN Agro-Pack Unit 2",
        "cluster": "MIHAN SEZ",
        "plot": "Sector 4, Near Air Cargo Hub, MIHAN",
        "type": "factory",
        "distance_km": 8.6,
        "eta_mins": 31,
        "trust_score": 95,
        "response_mins": 7,
        "contact": "Nitin Wankhede",
        "phone": "+91 97650 32198",
        "record_style": "Google Sheet + Registers",
        "x": 525,
        "y": 235,
    },
    {
        "id": "org-5",
        "name": "Deccan Pneumatics & Drives",
        "cluster": "Hingna Road",
        "plot": "W-9, Wadi-Hingna Link Road",
        "type": "dealer",
        "distance_km": 3.1,
        "eta_mins": 24,
        "trust_score": 91,
        "response_mins": 5,
        "contact": "Farhan Siddiqui",
        "phone": "+91 98225 90114",
        "record_style": "PDF Price List + WhatsApp",
        "x": 465,
        "y": 180,
    },
    {
        "id": "org-6",
        "name": "Sahyadri Auto Components",
        "cluster": "Hingna MIDC",
        "plot": "Plot C-07, Hingna MIDC, Nagpur",
        "type": "factory",
        "distance_km": 1.2,
        "eta_mins": 14,
        "trust_score": 97,
        "response_mins": 3,
        "contact": "Anil Joshi",
        "phone": "+91 98233 55109",
        "record_style": "Store Register Photo",
        "x": 210,
        "y": 130,
    },
]

SEED_INVENTORY = [
    ("inv-1", "org-1", "BEARING-6205-2RS", "Bearings", "FAG 6205-2RSR", "FAG (Schaeffler)", "Deep Groove Ball Bearing 6205-2RSR", 4, 385, "borrow", "fag 6205 2rsr - 4 nos (rack B2, unused from CNC job)", "25×52×15mm · 2RSR Seal · 14.0 kN", 98, "available", 140),
    ("inv-2", "org-2", "BEARING-6205-2RS", "Bearings", "NTN 6205LLU", "NTN", "Deep Groove Ball Bearing 6205LLU", 9, 420, "buy", "NTN 6205 LLU sealed box sealed 9pc @420", "25×52×15mm · LLU Double Seal · 14.0 kN", 96, "available", 22),
    ("inv-3", "org-6", "BEARING-6205-2RS", "Bearings", "SKF 6205-2RS1", "SKF", "Deep Groove Ball Bearing 6205-2RS1", 0, 465, "borrow", "skf 6205 2rs — issued to Lathe #4 (0 left)", "25×52×15mm · 2RS1 Seal · 14.8 kN", 99, "out", 12),
    ("inv-4", "org-3", "BEARING-6205-2RS", "Bearings", "SKF 6205-2RS", "SKF", "Deep Groove Ball Bearing 6205-2RS", 2, 490, "buy", "SKF 6205-2RS orig genuine 2pcs left butibori", "25×52×15mm · 2RS Seal · 14.8 kN", 99, "available", 35),
    ("inv-5", "org-6", "SENSOR-M12-PNP-NO", "Sensors", "Omron E2E-X5ME1", "Omron", "M12 Inductive Proximity Sensor 24V PNP", 2, 1450, "borrow", "omron prox e2e x5me1 24v pnp 2pc spare box", "M12 · 24V DC · PNP NO · 5mm · IP67", 97, "available", 95),
    ("inv-6", "org-5", "SENSOR-M12-PNP-NO", "Sensors", "Pepperl+Fuchs NBB4-12GM50-E2", "Pepperl+Fuchs", "Inductive Sensor M12 4mm PNP NO", 5, 1320, "buy", "P&F m12 pnp no 4mm NBB4-12GM50 (5 nos ready)", "M12 · 10-30V DC · PNP NO · 4mm · IP67", 95, "available", 18),
    ("inv-7", "org-4", "SENSOR-M12-PNP-NO", "Sensors", "Autonics PR12-4DP", "Autonics", "Cylindrical Inductive Sensor M12 PNP", 3, 890, "borrow", "autonic pr12 4dp pnp sens 24v 3 pc surplus", "M12 · 12-24V DC · PNP NO · 4mm · IP67", 93, "available", 210),
    ("inv-8", "org-2", "VBELT-B52", "V-Belts", "Fenner B-52", "Fenner", "Industrial Classical V-Belt B-52", 12, 295, "buy", "FENNER B 52 v belt compressor stock 12", "Section B · 17×11mm · 52\" Inside Len", 99, "available", 15),
    ("inv-9", "org-1", "VBELT-B52", "V-Belts", "Pix B-52 Muscle", "Pix", "Heavy Duty V-Belt B-52", 3, 260, "borrow", "pix b52 belt 3 pcs hanging store wall", "Section B · 17×11mm · 52\" Inside Len", 95, "available", 125),
    ("inv-10", "org-4", "VBELT-B52", "V-Belts", "Gates B52 Hi-Power II", "Gates", "Industrial V-Belt B52", 2, 340, "borrow", "gates B52 belt unused old line", "Section B · 17×11mm · 52\" Inside Len", 96, "available", 190),
    ("inv-11", "org-5", "VALVE-52-24VDC", "Valves", "Festo VUVG-L10-M52", "Festo", "5/2 Way Solenoid Valve 24V DC", 4, 2650, "buy", "Festo 5/2 valve 24v dc vuvg m52 — 4pcs shelf 3", "5/2 Way · 24V DC · G1/8\" · 2-8 bar", 97, "available", 28),
    ("inv-12", "org-3", "VALVE-52-24VDC", "Valves", "SMC SY5120-5LZD", "SMC", "5-Port Solenoid Valve 24V DC", 2, 2480, "borrow", "smc 5 port valve 24v sy5120 (repaired ok)", "5/2 Way · 24V DC · 1/8\" · Manual Override", 94, "available", 88),
    ("inv-13", "org-6", "RELAY-DPDT-24VDC", "PLC Relays", "Omron G2R-2-SND 24VDC", "Omron", "8-Pin Relay DPDT 24V DC w/ LED", 6, 340, "borrow", "omron relay 24v 8pin g2r-2 6pc panel spare", "24V DC Coil · DPDT 10A · LED Indicator", 98, "available", 60),
    ("inv-14", "org-5", "RELAY-DPDT-24VDC", "PLC Relays", "Finder 40.52 24VDC", "Finder", "Miniature PCB/Socket Relay 24V DC", 15, 290, "buy", "finder 40.52 24vdc dpdt relay box 15", "24V DC Coil · DPDT 8A · 8-Pin Plug-in", 95, "available", 19),
    ("inv-15", "org-1", "BEARING-6304", "Bearings", "SKF 6304-2Z", "SKF", "Deep Groove Ball Bearing 6304-2Z", 5, 310, "borrow", "6304 2z shield brg 5 pc", "20×52×15mm · Dual Metal Shield", 97, "available", 110),
    ("inv-16", "org-2", "BEARING-6304", "Bearings", "NBC 6304-ZZ", "NBC", "Deep Groove Ball Bearing 6304-ZZ", 18, 245, "buy", "nbc 6304 zz ball bearing carton 18", "20×52×15mm · Dual Metal Shield", 96, "available", 10),
    ("inv-17", "org-4", "SEAL-TC-35", "Bearings", "NOK TC 35×52×8", "NOK", "Oil Seal TC 35×52×8 NBR", 7, 145, "borrow", "oil seal 35 52 8 nbr - 7 nos", "35mm ID · 52mm OD · 8mm W · Nitrile", 94, "available", 240),
    ("inv-18", "org-3", "VALVE-52-24VDC", "Valves", "Janatics DS255SR61", "Janatics", "5/2 Solenoid Valve 24V DC G1/4\"", 3, 1890, "buy", "janatics 5/2 valve 24v dc 3pc sealed", "5/2 Way · 24V DC · G1/4\" · Made in India", 93, "available", 42),
]

MESSY_PRESETS = {
    "register": {
        "orgId": "org-1",
        "items": [
            {"raw": "6205 2RS - 3 pcs", "sku": "SKF 6205-2RS", "brand": "SKF", "name": "Deep Groove Ball Bearing 6205-2RS", "category": "Bearings", "group": "BEARING-6205-2RS", "qty": 3, "price": 460, "mode": "borrow", "spec": "25×52×15mm · 2RS Rubber Seal", "conf": 94, "surplus": True, "ageDays": 195},
            {"raw": "B-52 belt - 2", "sku": "Fenner B-52", "brand": "Fenner", "name": "Industrial V-Belt B-52", "category": "V-Belts", "group": "VBELT-B52", "qty": 2, "price": 295, "mode": "borrow", "spec": "Section B · 52\" Inside Len", "conf": 96, "surplus": False, "ageDays": 60},
            {"raw": "Omron prox 24V - 1 pc", "sku": "Omron E2E-X5ME1", "brand": "Omron", "name": "M12 Inductive Proximity Sensor", "category": "Sensors", "group": "SENSOR-M12-PNP-NO", "qty": 1, "price": 1420, "mode": "borrow", "spec": "M12 · 24V DC · PNP NO · 5mm", "conf": 89, "surplus": True, "ageDays": 230},
            {"raw": "Festo valve 5/2 - 2", "sku": "Festo VUVG-L10-M52", "brand": "Festo", "name": "5/2 Way Solenoid Valve 24V DC", "category": "Valves", "group": "VALVE-52-24VDC", "qty": 2, "price": 2590, "mode": "borrow", "spec": "5/2 Way · 24V DC · G1/8\"", "conf": 92, "surplus": False, "ageDays": 85},
        ],
    },
    "whatsapp": {
        "orgId": "org-2",
        "items": [
            {"raw": "skf 6205 2rs - 6 pc @450", "sku": "SKF 6205-2RS", "brand": "SKF", "name": "Deep Groove Ball Bearing 6205-2RS", "category": "Bearings", "group": "BEARING-6205-2RS", "qty": 6, "price": 450, "mode": "buy", "spec": "25×52×15mm · 2RS Seal", "conf": 97, "surplus": False, "ageDays": 5},
            {"raw": "b52 pix belt 8 nos godown", "sku": "Pix B-52 Muscle", "brand": "Pix", "name": "Heavy Duty V-Belt B-52", "category": "V-Belts", "group": "VBELT-B52", "qty": 8, "price": 255, "mode": "buy", "spec": "Section B · 52\" Inside Len", "conf": 93, "surplus": True, "ageDays": 180},
            {"raw": "g2r 24v relay 10 pc", "sku": "Omron G2R-2-SND 24VDC", "brand": "Omron", "name": "8-Pin Relay DPDT 24V DC", "category": "PLC Relays", "group": "RELAY-DPDT-24VDC", "qty": 10, "price": 325, "mode": "buy", "spec": "24V DC · DPDT 10A", "conf": 95, "surplus": False, "ageDays": 14},
        ],
    },
    "excel": {
        "orgId": "org-3",
        "items": [
            {"raw": "6205 2rs skf?? (old shelf dusty)", "sku": "SKF 6205-2RS", "brand": "SKF", "name": "Deep Groove Ball Bearing 6205-2RS", "category": "Bearings", "group": "BEARING-6205-2RS", "qty": 3, "price": 470, "mode": "buy", "spec": "25×52×15mm · 2RS Seal", "conf": 91, "surplus": True, "ageDays": 290},
            {"raw": "prox sens 24v pnp qty-2 old", "sku": "Autonics PR12-4DP", "brand": "Autonics", "name": "M12 Proximity Sensor PNP NO", "category": "Sensors", "group": "SENSOR-M12-PNP-NO", "qty": 2, "price": 1150, "mode": "buy", "spec": "M12 · 24V DC · PNP NO", "conf": 88, "surplus": True, "ageDays": 320},
            {"raw": "festo 5/2 valv 24dc", "sku": "Festo VUVG-L10-M52", "brand": "Festo", "name": "5/2 Way Solenoid Valve 24V DC", "category": "Valves", "group": "VALVE-52-24VDC", "qty": 2, "price": 2400, "mode": "buy", "spec": "5/2 Way · 24V DC · G1/8\"", "conf": 95, "surplus": False, "ageDays": 45},
        ],
    },
}


# ---------------------------------------------------------------------------
# SQLite Database Layer
# ---------------------------------------------------------------------------
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(force_reset: bool = False) -> None:
    with DB_LOCK:
        conn = get_conn()
        try:
            if force_reset:
                for tbl in ("audit_log", "dispatches", "alerts", "sos_incidents", "inventory", "orgs", "meta"):
                    conn.execute(f"DROP TABLE IF EXISTS {tbl}")

            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS orgs (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    cluster TEXT NOT NULL,
                    plot TEXT NOT NULL,
                    type TEXT NOT NULL,
                    distance_km REAL NOT NULL,
                    eta_mins INTEGER NOT NULL,
                    trust_score INTEGER NOT NULL,
                    response_mins INTEGER NOT NULL,
                    contact TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    record_style TEXT NOT NULL,
                    x INTEGER NOT NULL,
                    y INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS inventory (
                    id TEXT PRIMARY KEY,
                    org_id TEXT NOT NULL REFERENCES orgs(id),
                    eq_group TEXT NOT NULL,
                    category TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    brand TEXT NOT NULL,
                    name TEXT NOT NULL,
                    qty INTEGER NOT NULL,
                    price INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    raw_messy_text TEXT NOT NULL,
                    normalized_spec TEXT NOT NULL,
                    ai_confidence INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    age_days INTEGER NOT NULL,
                    created_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sos_incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT NOT NULL,
                    input_mode TEXT NOT NULL,
                    photo_id TEXT,
                    active_group TEXT NOT NULL,
                    hourly_loss_rate INTEGER NOT NULL DEFAULT 45000,
                    active INTEGER NOT NULL DEFAULT 1,
                    started_at INTEGER NOT NULL,
                    stopped_at INTEGER,
                    saved_amount INTEGER DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id TEXT PRIMARY KEY,
                    incident_id INTEGER,
                    org_id TEXT NOT NULL REFERENCES orgs(id),
                    inv_id TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    requested_query TEXT NOT NULL,
                    is_exact INTEGER NOT NULL,
                    mode TEXT NOT NULL,
                    price INTEGER NOT NULL,
                    eta_mins INTEGER NOT NULL,
                    distance_km REAL NOT NULL,
                    status TEXT NOT NULL,
                    alt_note TEXT DEFAULT '',
                    created_at INTEGER NOT NULL,
                    responded_at INTEGER
                );
                CREATE TABLE IF NOT EXISTS dispatches (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    note_id TEXT NOT NULL,
                    alert_id TEXT,
                    org_id TEXT,
                    inv_id TEXT,
                    sku TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    price INTEGER DEFAULT 0,
                    stage INTEGER NOT NULL,
                    eta_mins INTEGER NOT NULL,
                    distance_km REAL NOT NULL,
                    confirmed_at INTEGER,
                    saved_amount INTEGER DEFAULT 0,
                    baseline_hours REAL DEFAULT 4.0,
                    is_equivalent INTEGER DEFAULT 0,
                    requested_query TEXT NOT NULL,
                    updated_at INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts INTEGER NOT NULL,
                    method TEXT NOT NULL,
                    endpoint TEXT NOT NULL,
                    summary TEXT NOT NULL
                );
                """
            )

            org_count = conn.execute("SELECT COUNT(*) FROM orgs").fetchone()[0]
            if org_count == 0:
                now_ms = int(time.time() * 1000)
                conn.executemany(
                    """
                    INSERT INTO orgs (id, name, cluster, plot, type, distance_km, eta_mins, trust_score, response_mins, contact, phone, record_style, x, y)
                    VALUES (:id, :name, :cluster, :plot, :type, :distance_km, :eta_mins, :trust_score, :response_mins, :contact, :phone, :record_style, :x, :y)
                    """,
                    SEED_ORGS,
                )
                conn.executemany(
                    """
                    INSERT INTO inventory (id, org_id, eq_group, category, sku, brand, name, qty, price, mode, raw_messy_text, normalized_spec, ai_confidence, status, age_days, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [(*row, now_ms) for row in SEED_INVENTORY],
                )
                conn.executemany(
                    "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                    [
                        ("hourly_loss_rate", "45000"),
                        ("base_hours_prevented", "142.5"),
                        ("base_money_saved_lakhs", "64.1"),
                        ("base_avg_match_mins", "9.4"),
                        ("base_eq_pct", "43"),
                        ("base_exchanges", "38"),
                    ],
                )
                log_event(conn, "BOOT", "/api/init", "SQLite initialized with 6 Nagpur MIDC/MIHAN nodes & 18 verified SKUs")
            conn.commit()
        finally:
            conn.close()


def log_event(conn: sqlite3.Connection, method: str, endpoint: str, summary: str) -> None:
    conn.execute(
        "INSERT INTO audit_log (ts, method, endpoint, summary) VALUES (?, ?, ?, ?)",
        (int(time.time() * 1000), method, endpoint, summary),
    )


def infer_group(query: str) -> str:
    s = (query or "").lower()
    if any(k in s for k in ("6205", "25mm", "spindle", "bearing", "brg")):
        return "BEARING-6205-2RS"
    if "6304" in s:
        return "BEARING-6304"
    if "omron" in s and "relay" not in s and "g2r" not in s:
        return "SENSOR-M12-PNP-NO"
    if any(k in s for k in ("e2e", "prox", "sensor", "m12", "pnp", "autonic")):
        return "SENSOR-M12-PNP-NO"
    if any(k in s for k in ("b-52", "b52", "belt", "fenner", "pix", "gates", "compressor")):
        return "VBELT-B52"
    if any(k in s for k in ("festo", "5/2", "valve", "smc", "solenoid", "pneumatic")):
        return "VALVE-52-24VDC"
    if any(k in s for k in ("relay", "g2r", "40.52", "finder", "dpdt", "plc")):
        return "RELAY-DPDT-24VDC"
    if any(k in s for k in ("seal", "35")):
        return "SEAL-TC-35"
    return "BEARING-6205-2RS"


def is_exact_sku_match(query: str, sku: str, category: str) -> bool:
    q = (query or "").strip().lower()
    sl = sku.lower()
    if not q:
        return False
    return (
        sl == q
        or ("skf" in q and "skf" in sl)
        or ("omron" in q and "omron" in sl and category == "Sensors")
        or ("fenner" in q and "fenner" in sl)
        or ("festo" in q and "festo" in sl)
        or ("finder" in q and "finder" in sl)
        or ("g2r" in q and "g2r" in sl)
    )


def get_ranked_matches(conn: sqlite3.Connection, query: str, group: str) -> List[Dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT i.*, o.name AS org_name, o.cluster, o.plot, o.type AS org_type,
               o.distance_km, o.eta_mins, o.trust_score, o.response_mins, o.contact, o.phone, o.record_style
        FROM inventory i
        JOIN orgs o ON o.id = i.org_id
        WHERE i.eq_group = ? AND i.qty > 0 AND i.status != 'out'
        ORDER BY o.eta_mins ASC, o.trust_score DESC
        """,
        (group,),
    ).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        exact = is_exact_sku_match(query, r["sku"], r["category"])
        out.append(
            {
                "id": r["id"],
                "orgId": r["org_id"],
                "orgName": r["org_name"],
                "cluster": r["cluster"],
                "distanceKm": r["distance_km"],
                "etaMins": r["eta_mins"],
                "trustScore": r["trust_score"],
                "sku": r["sku"],
                "mode": r["mode"],
                "price": r["price"],
                "qty": r["qty"],
                "isExact": exact,
                "rawMessyText": r["raw_messy_text"],
                "normalizedSpec": r["normalized_spec"],
                "aiConfidence": r["ai_confidence"],
            }
        )
    return out


def parse_custom_messy_text(text: str) -> List[Dict[str, Any]]:
    """Lightweight heuristic parser for user-pasted messy Hinglish/CSV/WhatsApp lines."""
    items: List[Dict[str, Any]] = []
    for raw_line in text.splitlines():
        line = raw_line.strip(" •-*\"\t")
        if not line or line.upper().startswith("ITEM_DESC"):
            continue
        low = line.lower()
        qty_m = re.search(r"(\d+)\s*(?:pc|pcs|nos|qty|unit)?", low)
        qty = max(1, min(99, int(qty_m.group(1)))) if qty_m else 2
        price_m = re.search(r"@\s*(\d+)", low)
        price = int(price_m.group(1)) if price_m else 450
        grp = infer_group(low)
        if grp == "BEARING-6205-2RS":
            sku, brand, name, cat, spec = "SKF 6205-2RS", "SKF", "Deep Groove Ball Bearing 6205-2RS", "Bearings", "25×52×15mm · 2RS Seal"
        elif grp == "SENSOR-M12-PNP-NO":
            sku, brand, name, cat, spec = "Omron E2E-X5ME1", "Omron", "M12 Inductive Proximity Sensor", "Sensors", "M12 · 24V DC · PNP NO"
        elif grp == "VBELT-B52":
            sku, brand, name, cat, spec = "Fenner B-52", "Fenner", "Industrial V-Belt B-52", "V-Belts", "Section B · 52\" Inside Len"
        elif grp == "VALVE-52-24VDC":
            sku, brand, name, cat, spec = "Festo VUVG-L10-M52", "Festo", "5/2 Way Solenoid Valve 24V DC", "Valves", "5/2 Way · 24V DC · G1/8\""
        else:
            sku, brand, name, cat, spec = "Omron G2R-2-SND 24VDC", "Omron", "8-Pin Relay DPDT 24V DC", "PLC Relays", "24V DC · DPDT 10A"
        surplus = any(w in low for w in ("old", "surplus", "dusty", "extra", "unused", "godown"))
        items.append(
            {
                "raw": line[:68],
                "sku": sku,
                "brand": brand,
                "name": name,
                "category": cat,
                "group": grp,
                "qty": qty,
                "price": price,
                "mode": "borrow" if surplus else "buy",
                "spec": spec,
                "conf": 91 if not surplus else 87,
                "surplus": surplus,
                "ageDays": 210 if surplus else 24,
            }
        )
    return items[:8]


def hydrate_state(conn: sqlite3.Connection) -> Dict[str, Any]:
    meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM meta").fetchall()}
    hourly_rate = int(meta.get("hourly_loss_rate", "45000"))

    orgs = [
        {
            "id": r["id"],
            "name": r["name"],
            "cluster": r["cluster"],
            "plot": r["plot"],
            "type": r["type"],
            "distanceKm": r["distance_km"],
            "etaMins": r["eta_mins"],
            "trustScore": r["trust_score"],
            "responseMins": r["response_mins"],
            "contact": r["contact"],
            "phone": r["phone"],
            "recordStyle": r["record_style"],
            "x": r["x"],
            "y": r["y"],
        }
        for r in conn.execute("SELECT * FROM orgs ORDER BY id ASC").fetchall()
    ]

    inventory = [
        {
            "id": r["id"],
            "orgId": r["org_id"],
            "group": r["eq_group"],
            "category": r["category"],
            "sku": r["sku"],
            "brand": r["brand"],
            "name": r["name"],
            "qty": r["qty"],
            "price": r["price"],
            "mode": r["mode"],
            "rawMessyText": r["raw_messy_text"],
            "normalizedSpec": r["normalized_spec"],
            "aiConfidence": r["ai_confidence"],
            "status": r["status"],
            "ageDays": r["age_days"],
        }
        for r in conn.execute("SELECT * FROM inventory ORDER BY created_at DESC, id ASC").fetchall()
    ]

    inc = conn.execute("SELECT * FROM sos_incidents ORDER BY id DESC LIMIT 1").fetchone()
    alerts = [
        {
            "id": r["id"],
            "orgId": r["org_id"],
            "invId": r["inv_id"],
            "sku": r["sku"],
            "requestedQuery": r["requested_query"],
            "isExact": bool(r["is_exact"]),
            "mode": r["mode"],
            "price": r["price"],
            "etaMins": r["eta_mins"],
            "distanceKm": r["distance_km"],
            "status": r["status"],
            "altNote": r["alt_note"] or "",
            "createdAt": r["created_at"],
            "respondedAt": r["responded_at"],
        }
        for r in conn.execute("SELECT * FROM alerts ORDER BY created_at DESC").fetchall()
    ]

    disp_row = conn.execute("SELECT * FROM dispatches ORDER BY id DESC LIMIT 1").fetchone()
    dispatch = None
    if disp_row:
        dispatch = {
            "alertId": disp_row["alert_id"],
            "orgId": disp_row["org_id"],
            "invId": disp_row["inv_id"],
            "sku": disp_row["sku"],
            "mode": disp_row["mode"],
            "price": disp_row["price"],
            "stage": disp_row["stage"],
            "etaMins": disp_row["eta_mins"],
            "distanceKm": disp_row["distance_km"],
            "confirmedAt": disp_row["confirmed_at"],
            "savedAmount": disp_row["saved_amount"],
            "baselineHours": disp_row["baseline_hours"],
            "noteId": disp_row["note_id"],
            "isEquivalent": bool(disp_row["is_equivalent"]),
            "requestedQuery": disp_row["requested_query"],
        }

    # Aggregate real completed exchanges from DB on top of Hingna baseline
    confirmed_rows = conn.execute(
        "SELECT COUNT(*) AS cnt, COALESCE(SUM(saved_amount), 0) AS saved, COALESCE(SUM(baseline_hours), 0) AS hrs, COALESCE(SUM(is_equivalent), 0) AS eq_cnt FROM dispatches WHERE stage >= 2"
    ).fetchone()
    extra_cnt = confirmed_rows["cnt"] or 0
    extra_saved = confirmed_rows["saved"] or 0
    extra_hrs = confirmed_rows["hrs"] or 0.0
    extra_eq = confirmed_rows["eq_cnt"] or 0

    events = [
        {"id": r["id"], "ts": r["ts"], "method": r["method"], "endpoint": r["endpoint"], "summary": r["summary"]}
        for r in conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 15").fetchall()
    ]

    return {
        "backend": {
            "connected": True,
            "engine": "Python + SQLite",
            "dbFile": DB_PATH.name,
            "uptimeSec": int(time.time() - SERVER_STARTED_AT),
        },
        "orgs": orgs,
        "inventory": inventory,
        "hourlyLossRate": hourly_rate,
        "query": inc["query"] if inc else "SKF 6205-2RS",
        "inputMode": inc["input_mode"] if inc else "photo",
        "selectedPhotoId": inc["photo_id"] if inc else None,
        "activeGroup": inc["active_group"] if inc else "BEARING-6205-2RS",
        "sosActive": bool(inc["active"]) if inc else False,
        "sosStartedAt": inc["started_at"] if inc else None,
        "sosStoppedAt": inc["stopped_at"] if inc else None,
        "alerts": alerts,
        "dispatch": dispatch,
        "stats": {
            "downtimeHoursPrevented": round(float(meta.get("base_hours_prevented", 142.5)) + float(extra_hrs), 1),
            "downtimeMoneySavedLakhs": round(float(meta.get("base_money_saved_lakhs", 64.1)) + float(extra_saved) / 100000.0, 2),
            "avgMatchMinutes": float(meta.get("base_avg_match_mins", 9.4)),
            "equivalentFulfillmentPct": min(99, int(meta.get("base_eq_pct", 43)) + int(extra_eq)),
            "completedExchanges": int(meta.get("base_exchanges", 38)) + int(extra_cnt),
        },
        "events": events,
    }


# ---------------------------------------------------------------------------
# HTTP Request Handler (REST API + Static Frontend Hosting)
# ---------------------------------------------------------------------------
class PartPulseHandler(BaseHTTPRequestHandler):
    server_version = "PartPulseMIDC/2.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Concise server logs
        print(f"[{time.strftime('%H:%M:%S')}] {self.address_string()} - {format % args}")

    def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def _serve_static(self, req_path: str) -> None:
        if req_path in ("", "/"):
            file_path = BASE_DIR / "index.html"
        else:
            safe_rel = req_path.lstrip("/").replace("..", "")
            file_path = (BASE_DIR / safe_rel).resolve()
            if not str(file_path).startswith(str(BASE_DIR.resolve())) or not file_path.is_file():
                self._send_json({"error": "Not found"}, 404)
                return
        ctype, _ = mimetypes.guess_type(str(file_path))
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/health":
            with DB_LOCK:
                conn = get_conn()
                try:
                    inv_cnt = conn.execute("SELECT COUNT(*) FROM inventory WHERE qty > 0").fetchone()[0]
                    org_cnt = conn.execute("SELECT COUNT(*) FROM orgs").fetchone()[0]
                    alert_cnt = conn.execute("SELECT COUNT(*) FROM alerts WHERE status = 'pending'").fetchone()[0]
                finally:
                    conn.close()
            self._send_json(
                {
                    "ok": True,
                    "service": "PartPulse MIDC API",
                    "engine": "Python + SQLite",
                    "db": DB_PATH.name,
                    "activeSkus": inv_cnt,
                    "nodes": org_cnt,
                    "pendingAlerts": alert_cnt,
                    "uptimeSec": int(time.time() - SERVER_STARTED_AT),
                }
            )
            return

        if path == "/api/state":
            with DB_LOCK:
                conn = get_conn()
                try:
                    self._send_json(hydrate_state(conn))
                finally:
                    conn.close()
            return

        self._serve_static(path)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            body = self._read_json()
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON body"}, 400)
            return

        now_ms = int(time.time() * 1000)

        # ---- Update Hourly Loss Rate ----
        if path == "/api/sos/rate":
            rate = max(5000, min(500000, int(body.get("hourlyLossRate", 45000))))
            with DB_LOCK:
                conn = get_conn()
                try:
                    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('hourly_loss_rate', ?)", (str(rate),))
                    conn.execute("UPDATE sos_incidents SET hourly_loss_rate = ? WHERE active = 1 AND stopped_at IS NULL", (rate,))
                    log_event(conn, "POST", path, f"Updated line-down loss rate to ₹{rate:,}/hr")
                    conn.commit()
                    self._send_json({"ok": True, "state": hydrate_state(conn)})
                finally:
                    conn.close()
            return

        # ---- Search / Trigger SOS Incident ----
        if path == "/api/search":
            query = str(body.get("query", "")).strip() or "SKF 6205-2RS"
            mode = str(body.get("inputMode", "search"))
            photo_id = body.get("photoId")
            grp = infer_group(query)
            with DB_LOCK:
                conn = get_conn()
                try:
                    rate = int(conn.execute("SELECT value FROM meta WHERE key='hourly_loss_rate'").fetchone()[0])
                    latest = conn.execute("SELECT * FROM sos_incidents ORDER BY id DESC LIMIT 1").fetchone()
                    if not latest or latest["stopped_at"] is not None:
                        conn.execute(
                            "INSERT INTO sos_incidents (query, input_mode, photo_id, active_group, hourly_loss_rate, active, started_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                            (query, mode, photo_id, grp, rate, now_ms),
                        )
                        conn.execute("DELETE FROM alerts")
                        conn.execute("DELETE FROM dispatches WHERE stage = 1")
                    else:
                        conn.execute(
                            "UPDATE sos_incidents SET query=?, input_mode=?, photo_id=?, active_group=? WHERE id=?",
                            (query, mode, photo_id, grp, latest["id"]),
                        )
                    matches = get_ranked_matches(conn, query, grp)
                    log_event(conn, "POST", path, f"SOS query '{query}' ({mode}) → {len(matches)} matches in {grp}")
                    conn.commit()
                    self._send_json({"ok": True, "matches": matches, "state": hydrate_state(conn)})
                finally:
                    conn.close()
            return

        # ---- Broadcast Urgent Ping to Top 3 Matches ----
        if path == "/api/sos/broadcast":
            with DB_LOCK:
                conn = get_conn()
                try:
                    inc = conn.execute("SELECT * FROM sos_incidents ORDER BY id DESC LIMIT 1").fetchone()
                    query = body.get("query") or (inc["query"] if inc else "SKF 6205-2RS")
                    grp = infer_group(query)
                    if not inc or inc["stopped_at"] is not None:
                        rate = int(conn.execute("SELECT value FROM meta WHERE key='hourly_loss_rate'").fetchone()[0])
                        cur = conn.execute(
                            "INSERT INTO sos_incidents (query, input_mode, photo_id, active_group, hourly_loss_rate, active, started_at) VALUES (?, 'search', NULL, ?, ?, 1, ?)",
                            (query, grp, rate, now_ms),
                        )
                        inc_id = cur.lastrowid
                    else:
                        inc_id = inc["id"]
                    matches = get_ranked_matches(conn, query, grp)[:3]
                    if not matches:
                        self._send_json({"error": "No available stock matched"}, 404)
                        return
                    conn.execute("DELETE FROM alerts")
                    for idx, m in enumerate(matches):
                        conn.execute(
                            """
                            INSERT INTO alerts (id, incident_id, org_id, inv_id, sku, requested_query, is_exact, mode, price, eta_mins, distance_km, status, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                            """,
                            (
                                f"alt-{now_ms}-{idx}",
                                inc_id,
                                m["orgId"],
                                m["id"],
                                m["sku"],
                                query,
                                1 if m["isExact"] else 0,
                                m["mode"],
                                m["price"],
                                m["etaMins"],
                                m["distanceKm"],
                                now_ms,
                            ),
                        )
                    note_id = f"PP-NGP-{str(now_ms)[-5:]}"
                    conn.execute(
                        """
                        INSERT INTO dispatches (note_id, sku, mode, stage, eta_mins, distance_km, is_equivalent, requested_query, updated_at)
                        VALUES (?, ?, 'pending', 1, ?, ?, ?, ?, ?)
                        """,
                        (note_id, query, matches[0]["etaMins"], matches[0]["distanceKm"], 0 if matches[0]["isExact"] else 1, query, now_ms),
                    )
                    log_event(conn, "POST", path, f"Broadcast WhatsApp/SMS ping to Top {len(matches)} stores ({note_id})")
                    conn.commit()
                    self._send_json({"ok": True, "pingedCount": len(matches), "state": hydrate_state(conn)}, 201)
                finally:
                    conn.close()
            return

        # ---- Single Quick Ping ----
        if path == "/api/sos/ping":
            inv_id = body.get("invId")
            with DB_LOCK:
                conn = get_conn()
                try:
                    row = conn.execute(
                        """
                        SELECT i.*, o.distance_km, o.eta_mins, o.name AS org_name
                        FROM inventory i JOIN orgs o ON o.id = i.org_id WHERE i.id = ?
                        """,
                        (inv_id,),
                    ).fetchone()
                    if not row:
                        self._send_json({"error": "Inventory item not found"}, 404)
                        return
                    inc = conn.execute("SELECT * FROM sos_incidents ORDER BY id DESC LIMIT 1").fetchone()
                    query = body.get("query") or (inc["query"] if inc else row["sku"])
                    rate = int(conn.execute("SELECT value FROM meta WHERE key='hourly_loss_rate'").fetchone()[0])
                    if not inc or inc["stopped_at"] is not None:
                        cur = conn.execute(
                            "INSERT INTO sos_incidents (query, input_mode, active_group, hourly_loss_rate, active, started_at) VALUES (?, 'search', ?, ?, 1, ?)",
                            (query, row["eq_group"], rate, now_ms),
                        )
                        inc_id = cur.lastrowid
                    else:
                        inc_id = inc["id"]
                    exact = is_exact_sku_match(query, row["sku"], row["category"])
                    conn.execute("DELETE FROM alerts WHERE inv_id = ?", (inv_id,))
                    conn.execute(
                        """
                        INSERT INTO alerts (id, incident_id, org_id, inv_id, sku, requested_query, is_exact, mode, price, eta_mins, distance_km, status, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                        """,
                        (f"alt-{now_ms}", inc_id, row["org_id"], row["id"], row["sku"], query, 1 if exact else 0, row["mode"], row["price"], row["eta_mins"], row["distance_km"], now_ms),
                    )
                    note_id = f"PP-NGP-{str(now_ms)[-5:]}"
                    conn.execute(
                        """
                        INSERT INTO dispatches (note_id, sku, mode, stage, eta_mins, distance_km, is_equivalent, requested_query, updated_at)
                        VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?)
                        """,
                        (note_id, row["sku"], row["mode"], row["eta_mins"], row["distance_km"], 0 if exact else 1, query, now_ms),
                    )
                    log_event(conn, "POST", path, f"Direct ping sent to {row['org_name']} for {row['sku']}")
                    conn.commit()
                    self._send_json({"ok": True, "state": hydrate_state(conn)}, 201)
                finally:
                    conn.close()
            return

        # ---- Alert Actions: confirm | alternate | reject ----
        m_alert = re.match(r"^/api/alerts/([^/]+)/(confirm|alternate|reject)$", path)
        if m_alert:
            alert_id, action = m_alert.group(1), m_alert.group(2)
            with DB_LOCK:
                conn = get_conn()
                try:
                    alert = conn.execute("SELECT * FROM alerts WHERE id = ?", (alert_id,)).fetchone()
                    if not alert:
                        self._send_json({"error": "Alert not found"}, 404)
                        return

                    if action == "confirm":
                        conn.execute("UPDATE alerts SET status='confirmed', responded_at=? WHERE id=?", (now_ms, alert_id))
                        conn.execute("UPDATE alerts SET status='closed', responded_at=? WHERE id!=? AND status='pending'", (now_ms, alert_id))
                        conn.execute("UPDATE inventory SET qty = MAX(0, qty - 1) WHERE id = ?", (alert["inv_id"],))
                        rate = int(conn.execute("SELECT value FROM meta WHERE key='hourly_loss_rate'").fetchone()[0])
                        baseline_hours = 4.0
                        saved = 180000 if rate == 45000 else round(rate * baseline_hours - (alert["eta_mins"] / 60.0) * rate * 0.25)
                        conn.execute("UPDATE sos_incidents SET stopped_at=?, saved_amount=?, active=1 WHERE stopped_at IS NULL", (now_ms, saved))
                        note_id = f"PP-NGP-{str(now_ms)[-5:]}"
                        latest_disp = conn.execute("SELECT id FROM dispatches ORDER BY id DESC LIMIT 1").fetchone()
                        if latest_disp:
                            conn.execute(
                                """
                                UPDATE dispatches SET note_id=?, alert_id=?, org_id=?, inv_id=?, sku=?, mode=?, price=?, stage=2,
                                eta_mins=?, distance_km=?, confirmed_at=?, saved_amount=?, baseline_hours=?, is_equivalent=?, requested_query=?, updated_at=?
                                WHERE id=?
                                """,
                                (
                                    note_id, alert["id"], alert["org_id"], alert["inv_id"], alert["sku"], alert["mode"], alert["price"],
                                    alert["eta_mins"], alert["distance_km"], now_ms, saved, baseline_hours, 0 if alert["is_exact"] else 1,
                                    alert["requested_query"], now_ms, latest_disp["id"],
                                ),
                            )
                        else:
                            conn.execute(
                                """
                                INSERT INTO dispatches (note_id, alert_id, org_id, inv_id, sku, mode, price, stage, eta_mins, distance_km, confirmed_at, saved_amount, baseline_hours, is_equivalent, requested_query, updated_at)
                                VALUES (?, ?, ?, ?, ?, ?, ?, 2, ?, ?, ?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    note_id, alert["id"], alert["org_id"], alert["inv_id"], alert["sku"], alert["mode"], alert["price"],
                                    alert["eta_mins"], alert["distance_km"], now_ms, saved, baseline_hours, 0 if alert["is_exact"] else 1,
                                    alert["requested_query"], now_ms,
                                ),
                            )
                        log_event(conn, "POST", path, f"Locked {alert['sku']} · Saved ₹{saved:,} vs 4h wait")
                    elif action == "alternate":
                        note = str(body.get("note", "")).strip() or "Verified equivalent ready in rack B-4"
                        conn.execute("UPDATE alerts SET status='alternate', alt_note=?, responded_at=? WHERE id=?", (note, now_ms, alert_id))
                        log_event(conn, "POST", path, f"Alternate suggested: '{note}'")
                    else:
                        conn.execute("UPDATE alerts SET status='rejected', responded_at=? WHERE id=?", (now_ms, alert_id))
                        log_event(conn, "POST", path, f"Marked {alert['sku']} out of stock")

                    conn.commit()
                    self._send_json({"ok": True, "state": hydrate_state(conn)})
                finally:
                    conn.close()
            return

        # ---- Advance Dispatch Stage ----
        if path == "/api/dispatch/stage":
            stage = max(1, min(4, int(body.get("stage", 2))))
            with DB_LOCK:
                conn = get_conn()
                try:
                    latest = conn.execute("SELECT id, sku FROM dispatches ORDER BY id DESC LIMIT 1").fetchone()
                    if not latest:
                        self._send_json({"error": "No active dispatch"}, 404)
                        return
                    conn.execute("UPDATE dispatches SET stage=?, updated_at=? WHERE id=?", (stage, now_ms, latest["id"]))
                    label = {2: "Stock Confirmed", 3: "Auto/Runner Dispatched", 4: "Delivered to Gate E-04"}.get(stage, f"Stage {stage}")
                    log_event(conn, "POST", path, f"Dispatch {latest['sku']} → {label}")
                    conn.commit()
                    self._send_json({"ok": True, "state": hydrate_state(conn)})
                finally:
                    conn.close()
            return

        # ---- AI Messy Data Ingestor: Parse ----
        if path == "/api/ingestor/parse":
            preset_key = body.get("preset", "register")
            custom_text = str(body.get("customText", "")).strip()
            if custom_text:
                items = parse_custom_messy_text(custom_text)
                org_id = body.get("orgId", "org-1")
            else:
                preset = MESSY_PRESETS.get(preset_key, MESSY_PRESETS["register"])
                items = preset["items"]
                org_id = preset["orgId"]
            with DB_LOCK:
                conn = get_conn()
                try:
                    log_event(conn, "POST", path, f"Parsed {len(items)} messy entries ({'custom paste' if custom_text else preset_key})")
                    conn.commit()
                finally:
                    conn.close()
            self._send_json({"ok": True, "orgId": org_id, "items": items})
            return

        # ---- AI Messy Data Ingestor: Publish to SQLite ----
        if path == "/api/ingestor/publish":
            preset_key = body.get("preset", "register")
            items = body.get("items") or []
            org_id = body.get("orgId") or MESSY_PRESETS.get(preset_key, MESSY_PRESETS["register"])["orgId"]
            if not items:
                self._send_json({"error": "No parsed items to publish"}, 400)
                return
            with DB_LOCK:
                conn = get_conn()
                try:
                    for idx, p in enumerate(items):
                        conn.execute(
                            """
                            INSERT INTO inventory (id, org_id, eq_group, category, sku, brand, name, qty, price, mode, raw_messy_text, normalized_spec, ai_confidence, status, age_days, created_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'available', ?, ?)
                            """,
                            (
                                f"ing-{now_ms}-{idx}",
                                org_id,
                                p["group"],
                                p["category"],
                                p["sku"],
                                p["brand"],
                                p["name"],
                                int(p["qty"]),
                                int(p["price"]),
                                p["mode"],
                                p["raw"],
                                p["spec"],
                                int(p["conf"]),
                                int(p["ageDays"]),
                                now_ms,
                            ),
                        )
                    log_event(conn, "POST", path, f"Published {len(items)} normalized SKUs into SQLite network")
                    conn.commit()
                    self._send_json({"ok": True, "publishedCount": len(items), "state": hydrate_state(conn)}, 201)
                finally:
                    conn.close()
            return

        # ---- Reset Database ----
        if path == "/api/reset":
            init_db(force_reset=True)
            with DB_LOCK:
                conn = get_conn()
                try:
                    self._send_json({"ok": True, "state": hydrate_state(conn)})
                finally:
                    conn.close()
            return

        self._send_json({"error": f"Unknown endpoint: {path}"}, 404)


def main() -> None:
    init_db(force_reset=False)
    server = ThreadingHTTPServer((HOST, PORT), PartPulseHandler)
    print(f"\n  ⚡ PartPulse MIDC Full-Stack Server running")
    print(f"  → URL:      http://{HOST}:{PORT}")
    print(f"  → Health:   http://{HOST}:{PORT}/api/health")
    print(f"  → SQLite:   {DB_PATH}\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down PartPulse MIDC server...")
        server.server_close()


if __name__ == "__main__":
    main()
