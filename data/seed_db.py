"""
Seed script: creates and populates the SQLite CRM database.
Run once: python data/seed_db.py
"""

import sqlite3
import random
from datetime import datetime, timedelta

DB_PATH = "data/sales.db"

REPS = [
    ("R001", "Aisha Patel"),
    ("R002", "James O'Brien"),
    ("R003", "Sofia Reyes"),
    ("R004", "David Kim"),
    ("R005", "Priya Nair"),
]

PRODUCTS = ["EnterpriseCore", "DataSync Pro", "CloudBridge", "InsightHub", "SecureVault"]

STAGES = ["Prospecting", "Qualification", "Proposal", "Negotiation", "Closed Won", "Closed Lost"]

INDUSTRIES = ["Healthcare", "Finance", "Retail", "Manufacturing", "Technology", "Logistics"]

REGIONS = ["Northeast", "Southeast", "Midwest", "West", "Southwest"]


def random_date(start_days_ago=365, end_days_ago=0):
    delta = random.randint(end_days_ago, start_days_ago)
    return (datetime.today() - timedelta(days=delta)).strftime("%Y-%m-%d")


def seed():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # --- sales_reps ---
    cur.execute("DROP TABLE IF EXISTS sales_reps")
    cur.execute("""
        CREATE TABLE sales_reps (
            rep_id      TEXT PRIMARY KEY,
            name        TEXT,
            region      TEXT,
            quota       REAL
        )
    """)
    region_map = dict(zip([r[0] for r in REPS], REGIONS))
    quotas = {"R001": 800000, "R002": 750000, "R003": 900000, "R004": 700000, "R005": 850000}
    for rep_id, name in REPS:
        cur.execute("INSERT INTO sales_reps VALUES (?, ?, ?, ?)",
                    (rep_id, name, region_map[rep_id], quotas[rep_id]))

    # --- deals ---
    cur.execute("DROP TABLE IF EXISTS deals")
    cur.execute("""
        CREATE TABLE deals (
            deal_id         TEXT PRIMARY KEY,
            rep_id          TEXT,
            company         TEXT,
            industry        TEXT,
            product         TEXT,
            stage           TEXT,
            deal_value      REAL,
            probability     INTEGER,
            created_date    TEXT,
            close_date      TEXT,
            FOREIGN KEY (rep_id) REFERENCES sales_reps(rep_id)
        )
    """)

    companies = [
        "Acme Corp", "BlueStar Health", "Delta Logistics", "Evergreen Finance",
        "FusionTech", "GreenLeaf Retail", "Horizon Manufacturing", "IronClad Security",
        "JetStream Aviation", "KloudWorks", "LumaHealth", "MeshNet", "NovaBridge",
        "OmegaPharma", "PinnacleCare", "QuantumEdge", "RedRock Mining", "Skyline Bank",
        "TerraFirm", "UniCore Solutions", "VaultPay", "WaveSync", "XcelRetail",
        "YellowBrick AI", "ZenithCorp", "Apex Dynamics", "Bright Path", "Coastal Partners",
        "DriveForce", "EchoMed", "FlexPort", "GridCore", "HarbourLight",
        "IcePeak Analytics", "JunctionWorks", "KeyStone Capital", "Lodestar Finance",
        "MarbleTech", "NexusGrid", "OceanBridge", "PeakPoint", "QuickShip",
        "RapidScale", "SolidBase", "TrueNorth", "UrbanCore", "Vantage Health",
        "WestWave", "XtraEdge", "YieldPro", "ZeroGap"
    ]

    prob_map = {
        "Prospecting": 10, "Qualification": 25, "Proposal": 50,
        "Negotiation": 75, "Closed Won": 100, "Closed Lost": 0
    }

    deals = []
    for i in range(120):
        deal_id = f"D{str(i+1).zfill(4)}"
        rep_id = random.choice([r[0] for r in REPS])
        company = random.choice(companies)
        industry = random.choice(INDUSTRIES)
        product = random.choice(PRODUCTS)
        stage = random.choice(STAGES)
        value = round(random.uniform(15000, 280000), 2)
        prob = prob_map[stage]
        created = random_date(365, 30)
        close = random_date(30, 0) if stage in ("Closed Won", "Closed Lost") else random_date(0, -90)
        deals.append((deal_id, rep_id, company, industry, product, stage, value, prob, created, close))

    cur.executemany("INSERT INTO deals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", deals)

    # --- activities ---
    cur.execute("DROP TABLE IF EXISTS activities")
    cur.execute("""
        CREATE TABLE activities (
            activity_id     TEXT PRIMARY KEY,
            deal_id         TEXT,
            rep_id          TEXT,
            activity_type   TEXT,
            activity_date   TEXT,
            notes           TEXT,
            FOREIGN KEY (deal_id) REFERENCES deals(deal_id)
        )
    """)

    activity_types = ["Call", "Email", "Demo", "Meeting", "Proposal Sent", "Follow-up"]
    activity_notes = [
        "Client showed strong interest", "Requested pricing breakdown",
        "Decision delayed to next quarter", "Champion identified internally",
        "Competitor mentioned: Salesforce", "Demo went well, next step is POC",
        "Budget confirmed", "Legal review initiated", "Contract sent for signature",
        "No response after follow-up"
    ]

    activities = []
    for i, (deal_id, rep_id, *_) in enumerate(deals[:80]):
        num_activities = random.randint(1, 5)
        for j in range(num_activities):
            act_id = f"A{str(i * 10 + j).zfill(5)}"
            atype = random.choice(activity_types)
            adate = random_date(180, 0)
            note = random.choice(activity_notes)
            activities.append((act_id, deal_id, rep_id, atype, adate, note))

    cur.executemany("INSERT INTO activities VALUES (?, ?, ?, ?, ?, ?)", activities)

    conn.commit()
    conn.close()
    print(f"Database seeded at {DB_PATH}")
    print(f"  {len(REPS)} sales reps")
    print(f"  {len(deals)} deals")
    print(f"  {len(activities)} activities")


if __name__ == "__main__":
    seed()
