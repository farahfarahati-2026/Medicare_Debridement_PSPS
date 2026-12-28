"""Medicare debridement spending growth, 2013-2024, and the break-even point for claim review.

Reads the four small public-data extracts in this repository, checks them, and writes every table.
Run:  python spending_growth_breakeven.py --out results_growth
Method and data sources: see README.md, "Spending growth and break-even analysis".
"""
import argparse
import os

import numpy as np
import pandas as pd

CODES = [11042, 11043, 11044, 97597]
CPI = {2013: 232.957, 2014: 236.736, 2024: 313.689}  # BLS CPI-U, annual average
# GAO-16-394, p. 26, Supplemental Medical Review Contractor: (amount paid, claims reviewed) by fiscal year
GAO = {2013: (7_462_133, 67_697), 2014: (38_193_029, 110_470)}
PAY_2025 = 249_512_970 / 3_608_047  # 2025 PSPS, visible cells, primary codes, all places of service
TERMS = ["Enrollment", "Treated beneficiaries per enrollee", "Code mix", "Setting mix",
         "Services per treated beneficiary", "Payment per service"]


def log_mean(a, b):
    return a if a == b else (a - b) / np.log(a / b)


def decompose(geo, enroll, y0, y1, pay="avg_medicare_payment"):
    """Additive LMDI (Ang, 2005) over code x place-of-service group. Returns $ million by term."""
    a = geo[geo.year == y0].set_index(["code", "place_group"])
    b = geo[geo.year == y1].set_index(["code", "place_group"])
    n0, n1 = a.beneficiaries.sum(), b.beneficiaries.sum()
    c0, c1 = a.groupby("code").beneficiaries.sum(), b.groupby("code").beneficiaries.sum()
    out = np.zeros(6)
    for k in a.index:
        x, y, c = a.loc[k], b.loc[k], k[0]
        w = log_mean(y.services * y[pay], x.services * x[pay]) / 1e6
        out += w * np.log([enroll[y1] / enroll[y0],
                           (n1 / enroll[y1]) / (n0 / enroll[y0]),
                           (c1[c] / n1) / (c0[c] / n0),
                           (y.beneficiaries / c1[c]) / (x.beneficiaries / c0[c]),
                           (y.services / y.beneficiaries) / (x.services / x.beneficiaries),
                           y[pay] / x[pay]])
    total = ((b.services * b[pay]).sum() - (a.services * a[pay]).sum()) / 1e6
    assert abs(out.sum() - total) < 1e-6, "terms must add to the total change"
    return pd.Series(out, index=TERMS)


def decompose_services_only(geo, enroll, y0, y1):
    """Sensitivity check that uses no beneficiary counts."""
    a = geo[geo.year == y0].set_index(["code", "place_group"])
    b = geo[geo.year == y1].set_index(["code", "place_group"])
    s0, s1, out = a.services.sum(), b.services.sum(), np.zeros(4)
    for k in a.index:
        x, y = a.loc[k], b.loc[k]
        out += log_mean(y.payments, x.payments) / 1e6 * np.log([
            enroll[y1] / enroll[y0], (s1 / enroll[y1]) / (s0 / enroll[y0]),
            (y.services / s1) / (x.services / s0), y.avg_medicare_payment / x.avg_medicare_payment])
    return pd.Series(out, index=["Enrollment", "Services per enrollee", "Mix", "Payment per service"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--out", default="results_growth")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    read = lambda f: pd.read_csv(os.path.join(args.data, f))
    save = lambda t, name: (t.to_csv(os.path.join(args.out, name + ".csv")), print(f"\n{name}\n{t.round(3).to_string()}"))

    geo = read("geography_service_2013_2024.csv")
    geo["payments"] = geo.services * geo.avg_medicare_payment
    enroll = read("part_b_enrollment_2013_2024.csv").set_index("year").part_b_original_medicare
    assert len(geo) == 12 * 4 * 2 and set(geo.code) == set(CODES)

    # Table 1 and Appendix Table A1
    t = geo.groupby("year")[["services", "payments", "beneficiaries"]].sum()
    t["enrollees"] = enroll
    t["payment_per_enrollee"] = t.payments / t.enrollees
    t["services_per_1000"] = 1000 * t.services / t.enrollees
    t["treated_count_per_1000"] = 1000 * t.beneficiaries / t.enrollees
    t["services_per_treated"] = t.services / t.beneficiaries
    t["payment_per_service"] = t.payments / t.services
    t["nonfacility_share_pct"] = 100 * geo[geo.place_group == "O"].groupby("year").payments.sum() / t.payments
    save(t, "table1_and_A1_annual_measures")
    infl = CPI[2024] / CPI[2013]
    print("Real change, total: %.1f%%; per enrollee: %.1f%%" % (
        100 * (t.payments[2024] / (t.payments[2013] * infl) - 1),
        100 * (t.payment_per_enrollee[2024] / (t.payment_per_enrollee[2013] * infl) - 1)))

    # Table 2 and sensitivity checks
    d = pd.DataFrame({f"{a}-{b}": decompose(geo, enroll, a, b) for a, b in [(2013, 2019), (2019, 2024), (2013, 2024)]})
    d.loc["Net change"] = d.sum()
    d["share_of_net_change_pct"] = 100 * d["2013-2024"] / d.loc["Net change", "2013-2024"]
    save(d, "table2_decomposition")
    sens = pd.DataFrame({p: decompose(geo, enroll, 2013, 2024, p) for p in ["avg_allowed", "avg_standardized_payment"]})
    save(100 * sens / sens.sum(), "sensitivity_other_payment_measures_pct")
    so = decompose_services_only(geo, enroll, 2013, 2024)
    save((100 * so / so.sum()).to_frame("pct"), "sensitivity_no_beneficiary_counts_pct")

    # Table 3: PSPS by setting. Payments include cells with a suppressed service count.
    p = read("psps_by_setting_2013_2019_2024_2025.csv")
    v25 = p[p.year == 2025]
    assert round(v25.visible_services.sum()) == 3_608_047 and abs(v25.nch_visible.sum() - 249_512_970) < 50
    p["setting"] = p.setting.replace({"OFF": "Office", "HOPD": "Hospital outpatient", "NF31": "Nursing facility",
                                      "NF32": "Nursing facility", "HOME": "Home and assisted living", "OTH": "Other"})
    p["payments"] = (p.nch_visible + p.nch_suppressed) / 1e6
    g = p.groupby(["setting", "year"])[["payments", "nch_visible", "visible_services"]].sum()
    pps = g.nch_visible.unstack() / g.visible_services.unstack()
    pps.loc["All settings"] = g.nch_visible.unstack().sum() / g.visible_services.unstack().sum()
    pay = g.payments.unstack()
    pay.loc["All settings"] = pay.sum()
    growth = pay[2024] - pay[2013]
    s = pay.add_prefix("payments_")
    for y in (2013, 2024):
        s[f"share_{y}_pct"] = 100 * pay[y] / pay.loc["All settings", y]
        s[f"payment_per_service_{y}"] = pps[y]
    s["share_of_growth_pct"] = 100 * growth / growth["All settings"]
    save(s, "table3_settings")

    # Table 4: PSPS by clinician (specialty codes 48 podiatry, 50 nurse practitioner, 97 physician assistant)
    c = read("psps_by_clinician_2013_2024.csv")
    c["payments"] = (c.nch_visible + c.nch_suppressed) / 1e6
    k = c.pivot_table(index="specialty", columns="year", values="payments", aggfunc="sum")
    k.index = k.index.map({48: "Podiatrist", 50: "Nurse practitioner", 97: "Physician assistant"})
    allc = pay.loc["All settings", [2013, 2024]]
    k.loc["All other clinicians"] = allc - k.sum()
    k.loc["All clinicians"] = allc
    k["change"] = k[2024] - k[2013]
    k["share_of_growth_pct"] = 100 * k.change / k.change["All clinicians"]
    save(k, "table4_clinicians")
    save(c.pivot_table(index="specialty", columns=["setting", "year"], values="payments", aggfunc="sum"), "clinician_by_setting")

    # Table 5: break-even services prevented per claim reviewed = review cost / payment per service
    (p13, n13), (p14, n14) = GAO[2013], GAO[2014]
    nominal = {"low": p13 / n13, "middle": (p13 + p14) / (n13 + n14), "high": p14 / n14}
    r13, r14 = p13 * CPI[2024] / CPI[2013], p14 * CPI[2024] / CPI[2014]
    real = {"low": r13 / n13, "middle": (r13 + r14) / (n13 + n14), "high": r14 / n14}
    print("\nReview cost per claim, nominal:", nominal, "\nReview cost per claim, 2024 dollars:", real)
    b = geo[geo.year == 2024]
    groups = [("All four codes", b)] + [(str(x), b[b.code == x]) for x in CODES] + \
             [("Facility", b[b.place_group == "F"]), ("Nonfacility", b[b.place_group == "O"])]
    rows = []
    for name, x in groups:
        pps = x.payments.sum() / x.services.sum()
        rows.append(dict(group=name, payment_per_service=pps, **{q: v / pps for q, v in real.items()},
                         services_per_beneficiary=x.services.sum() / x.beneficiaries.sum()))
    pps = b.payments.sum() / b.services.sum()
    rows.append(dict(group="Unadjusted review costs", payment_per_service=pps, **{q: v / pps for q, v in nominal.items()}))
    rows.append(dict(group="Unadjusted costs, 2025 PSPS payment", payment_per_service=PAY_2025,
                     **{q: v / PAY_2025 for q, v in nominal.items()}))
    save(pd.DataFrame(rows).set_index("group"), "table5_breakeven")
    save(geo[geo.year.isin([2013, 2024])].set_index(["code", "place_group", "year"])[
        ["beneficiaries", "services", "avg_medicare_payment", "payments"]].unstack(), "tableA2_inputs")


if __name__ == "__main__":
    main()
