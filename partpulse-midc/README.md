# PartPulse MIDC — Final Prototype

Hyperlocal AI-powered spare-parts discovery and emergency exchange platform for Nagpur's industrial clusters (**Hingna MIDC**, **Butibori MIDC**, and **MIHAN SEZ**).

## How to Run (Zero Setup Required)
1. Unzip `partpulse-midc-final.zip`.
2. Double-click **`index.html`** to open it directly in any modern browser (Chrome, Edge, Safari, Firefox).
   - Works **100% offline** with zero external CDNs, API keys, or build steps.
   - Or serve locally with Python: `python3 -m http.server 8080` and open `http://localhost:8080`.

## Included Portals
1. **Line-Down SOS Console (Maintenance Engineer)**
   - Live Downtime Cost Ticker (configurable ₹/hr loss rate, default ₹45,000/hr).
   - 3 Fast Imperfect-Data Inputs: **Photo AI** (3 realistic demo sample photos + custom upload), **Voice/NLP** (Hinglish & English quick prompts), and **Part Number Search**.
   - AI Cross-Brand Equivalence Ranking (Exact vs. AI-Verified Compatible Equivalent, Direct Buy vs. 48h Borrow & Replace).
   - 1-Tap Broadcast Urgent Ping to Top 3 + 4-Stage Dispatch Tracker + printable **Digital Replacement Guarantee Note**.
2. **Supplier & Messy Data Portal (Small Factories & Local Dealers)**
   - Live Incoming Urgent SOS Alerts synced via `localStorage` with Portal 1.
   - 1-Tap `Confirm Available & Lock for Pickup`, `Suggest Alternate`, or `Out of Stock`.
   - **AI Messy Data Ingestor**: Handwritten Register Photo, Unformatted WhatsApp Stock List, and Messy Excel Paste — parses, flags surplus/dead stock, and publishes live to the searchable MIDC network.
3. **Cluster Map & Scale-Up Dashboard (Hingna Pilot → Butibori → MIHAN)**
   - Interactive monochrome Nagpur SVG Cluster Map with rotating radar sweep, expanding sonar rings, clickable nodes, and animated fulfillment arcs.
   - Live KPIs, Category Savings bars, Avg. Match Time Compression trend chart, and 3-Stage Growth Playbook.

## Guided Demo
Click **`Simulate Full Emergency Demo`** in the top bar for a step-by-step walkthrough from breakdown to ₹1,80,000 downtime saved.

## Contents
- `index.html` — Complete self-contained prototype (HTML + offline CSS + JS + embedded base64 demo images).
- `assets/` — Standalone copies of the 4 generated industrial demo photos (`bearing.jpg`, `sensor.jpg`, `belt.jpg`, `register.jpg`).
- `README.md` — This guide.
