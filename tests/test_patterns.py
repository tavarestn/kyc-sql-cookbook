"""Every pattern must catch every planted case and never flag a background customer."""
import pytest

from cookbook.run import SQL_DIR, patterns, run_pattern

# A large transfer to a high-risk country, or a mule moving money out, is also a one-day spike.
ALLOWED_OVERLAP = {"VELOCITY_SPIKE": {"PASS_THROUGH", "HIGH_RISK_CORRIDOR"}}


def _truth(con, rule):
    return {r[0] for r in con.execute("select customer_id from truth where rule = ?", [rule]).fetchall()}


@pytest.mark.parametrize("path", patterns(), ids=lambda p: p.stem)
def test_pattern_catches_all_planted_cases(con, path):
    df = run_pattern(con, path)
    assert len(df), f"{path.name} returned nothing"
    rule = df["rule"].iloc[0]
    missed = _truth(con, rule) - set(df["customer_id"])
    assert not missed, f"{path.name} missed {missed}"


@pytest.mark.parametrize("path", patterns(), ids=lambda p: p.stem)
def test_pattern_flags_no_background_customer(con, path):
    df = run_pattern(con, path)
    rule = df["rule"].iloc[0]
    allowed = _truth(con, rule).union(*(_truth(con, r) for r in ALLOWED_OVERLAP.get(rule, ())))
    extra = set(df["customer_id"]) - allowed
    assert not extra, f"{path.name} flagged customers it should not: {extra}"


def test_every_alert_explains_itself(con):
    for path in patterns():
        df = run_pattern(con, path)
        assert df["evidence"].str.len().min() > 15, path.name


def test_watchlist_handles_order_spelling_and_spacing(con):
    df = run_pattern(con, SQL_DIR / "08_watchlist_screening.sql")
    names = set(df["full_name"])
    assert {"DRAZENKO, Viktor", "Amira Qadoury", "Lev  Ostrakov"} <= names


def test_same_seed_same_data():
    from cookbook.run import connect
    a = connect(seed=7).execute("select sum(amount) from transactions").fetchone()
    b = connect(seed=7).execute("select sum(amount) from transactions").fetchone()
    assert a == b
