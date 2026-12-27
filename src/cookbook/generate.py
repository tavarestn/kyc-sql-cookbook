"""Synthetic bank data with known suspicious patterns planted in it.

Background activity is generated so that it never trips a rule on its own
(amounts carry cents, stay under R$3,000, and go to low-risk countries). Each
planted case is written to the ``truth`` table, so the tests can check that
every pattern finds exactly what was planted.

Everything is fictional and deterministic (fixed seed).
"""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta

import duckdb

START = date(2026, 10, 1)
DAYS = 60
AS_OF = START + timedelta(days=DAYS - 1)  # 2026-11-29

FIRST = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Felipe", "Gabriela", "Hugo", "Ines", "Joao",
         "Karina", "Lucas", "Marina", "Nelson", "Olivia", "Paulo", "Renata", "Sergio", "Tatiana", "Vitor"]
LAST = ["Almeida", "Barros", "Cardoso", "Duarte", "Esteves", "Fonseca", "Gomes", "Lima", "Moura",
        "Nunes", "Oliveira", "Pereira", "Queiroz", "Rocha", "Santos", "Teixeira", "Vieira"]
# Fictional sanctioned names, built from words that never appear in customer names.
WATCHLIST = [("FIC-001", "Viktor Drazenko"), ("FIC-002", "Amira Qadouri"), ("FIC-003", "Lev Ostrakhov"),
             ("FIC-004", "Selim Varkazian"), ("FIC-005", "Darya Kholmova"), ("FIC-006", "Omar Zelhadi"),
             ("FIC-007", "Ruslan Tebrikov"), ("FIC-008", "Nadia Ferhoun")]
SAFE_COUNTRIES = ["BR", "BR", "BR", "PT", "US", "AR", "DE", "ES"]
HIGH_RISK = ["KP", "IR", "MM"]


def _cents(rng: random.Random, low: float, high: float) -> float:
    value = round(rng.uniform(low, high), 2)
    return value + 0.01 if value == int(value) else value  # never a round amount


def build(con: duckdb.DuckDBPyConnection, seed: int = 42, customers: int = 300) -> None:
    rng = random.Random(seed)
    cust, txn, truth = [], [], []
    tid = 0

    def add_txn(cid: str, ts: datetime, kind: str, amount: float, country: str = "BR") -> None:
        nonlocal tid
        tid += 1
        txn.append((f"T{tid:07d}", cid, ts, kind, amount, country))

    def ts_on(day: date, hour: int | None = None) -> datetime:
        return datetime.combine(day, datetime.min.time()) + timedelta(
            hours=hour if hour is not None else rng.randint(8, 20), minutes=rng.randint(0, 59))

    for i in range(1, customers + 1):
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        risk = rng.choice(["low", "low", "medium", "high"])
        max_age = {"high": 300, "medium": 600, "low": 900}[risk]
        cust.append((f"C{i:04d}", name, risk, f"+55 11 9{i:04d}-{rng.randint(1000, 9999)}",
                     AS_OF - timedelta(days=rng.randint(10, max_age))))

    ids = [c[0] for c in cust]
    plants = rng.sample(ids, 30)
    p = iter(plants)
    dormant = {next(p), next(p)}

    for cid in ids:  # background activity
        for d in range(DAYS):
            day = START + timedelta(days=d)
            if cid in dormant and d <= 46:
                continue
            for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
                add_txn(cid, ts_on(day), rng.choice(["pix_in", "pix_out", "card", "transfer_out", "cash_deposit"]),
                        _cents(rng, 5, 2999), rng.choice(SAFE_COUNTRIES))

    for _ in range(3):  # structuring: cash deposits just under R$10,000 within 3 days
        cid = next(p)
        day = START + timedelta(days=rng.randint(5, 50))
        for k in range(4):
            add_txn(cid, ts_on(day + timedelta(days=k % 3)), "cash_deposit", _cents(rng, 9000, 9900))
        truth.append(("STRUCTURING", cid))

    for _ in range(3):  # pass-through: big transfer in, almost all of it out within hours
        cid = next(p)
        day = START + timedelta(days=rng.randint(5, 55))
        amount = _cents(rng, 20000, 50000)
        add_txn(cid, ts_on(day, 9), "transfer_in", amount)
        add_txn(cid, ts_on(day, 14), "pix_out", round(amount * rng.uniform(0.9, 0.98), 2))
        truth.append(("PASS_THROUGH", cid))

    for _ in range(3):  # velocity spike: one day of outflow far above the customer's normal
        cid = next(p)
        add_txn(cid, ts_on(START + timedelta(days=rng.randint(31, 58))), "pix_out", _cents(rng, 25000, 40000))
        truth.append(("VELOCITY_SPIKE", cid))

    for cid in dormant:  # dormant account suddenly receives a large amount
        add_txn(cid, ts_on(START + timedelta(days=46)), "transfer_in", _cents(rng, 15000, 30000))
        truth.append(("DORMANT_REACTIVATION", cid))

    for _ in range(2):  # many exact round-thousand transfers in one week
        cid = next(p)
        day = START + timedelta(days=rng.randint(5, 50))
        for k in range(6):
            add_txn(cid, ts_on(day + timedelta(days=k)), "transfer_out", float(rng.randint(5, 9) * 1000))
        truth.append(("ROUND_AMOUNTS", cid))

    for _ in range(2):  # transfer to a high-risk jurisdiction
        cid = next(p)
        add_txn(cid, ts_on(START + timedelta(days=rng.randint(5, 55))), "transfer_out",
                _cents(rng, 6000, 9500), rng.choice(HIGH_RISK))
        truth.append(("HIGH_RISK_CORRIDOR", cid))

    ring = [next(p) for _ in range(5)]  # five customers sharing one phone number
    shared = "+55 11 98888-0000"
    cust = [(c[0], c[1], c[2], shared if c[0] in ring else c[3], c[4]) for c in cust]
    truth += [("SHARED_IDENTIFIER", cid) for cid in ring]

    variants = ["DRAZENKO, Viktor", "Amira Qadoury", "Lev  Ostrakov"]  # order, spelling, typo
    named = [next(p) for _ in range(3)]
    cust = [(c[0], variants[named.index(c[0])] if c[0] in named else c[1], *c[2:]) for c in cust]
    truth += [("WATCHLIST_MATCH", cid) for cid in named]

    overdue = [next(p) for _ in range(3)]  # high-risk customers whose review is overdue
    cust = [(c[0], c[1], "high" if c[0] in overdue else c[2], c[3],
             AS_OF - timedelta(days=500) if c[0] in overdue else c[4]) for c in cust]
    truth += [("KYC_REVIEW_OVERDUE", cid) for cid in overdue]

    con.execute("create or replace table customers (customer_id varchar, full_name varchar, "
                "risk_rating varchar, phone varchar, last_review_date date)")
    con.executemany("insert into customers values (?, ?, ?, ?, ?)", cust)
    con.execute("create or replace table transactions (txn_id varchar, customer_id varchar, "
                "txn_ts timestamp, txn_type varchar, amount decimal(18, 2), counterparty_country varchar)")
    con.executemany("insert into transactions values (?, ?, ?, ?, ?, ?)", txn)
    con.execute("create or replace table watchlist (list_id varchar, listed_name varchar)")
    con.executemany("insert into watchlist values (?, ?)", WATCHLIST)
    con.execute("create or replace table high_risk_countries (country_code varchar)")
    con.executemany("insert into high_risk_countries values (?)", [(c,) for c in HIGH_RISK])
    con.execute("create or replace table truth (rule varchar, customer_id varchar)")
    con.executemany("insert into truth values (?, ?)", truth)
    con.execute(f"create or replace macro as_of() as date '{AS_OF.isoformat()}'")
