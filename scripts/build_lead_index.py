#!/usr/bin/env python3
"""Build registry/lead-index.csv: every GlucoseDAO lead, scored, clustered and ranked.

The scheme is in registry/lead-clusters.md. This script is the only place its
cluster rule and its value/effort scoring are implemented.

Inputs, all in registry/:
- the older catalogues (cgm manufacturers, diabetes orgs, Japan contacts,
  LinkedIn people, media, workshop venues). They carry no fit scores, so this
  script gives them first-pass scores from their category; OVERRIDES holds the
  per-row judgement and lead-attributes.csv the effort inputs.
- the lead catalogues (LEAD_CATALOGUES), researched against the scheme. They
  carry their own fit_* scores and effort inputs.
- registry/local/warm-leads.csv, if present: which leads already replied or were
  written to. It is gitignored contact history. It changes only the Pareto view,
  which is written to registry/local/pareto.csv, never to a tracked file.

One lead is one row. ALIASES folds the same organisation's rows from several
catalogues into one lead, and `sources` lists every row it came from.

Channels (Facebook, LinkedIn and Telegram groups, destinations) are not leads.
They are all cluster K1 and are not indexed row by row.

Usage:  python scripts/build_lead_index.py [--check]
--check exits 1 on unknown roles, alias errors or likely duplicates.
Stdlib only.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REGISTRY = REPO / "registry"
LOCAL = REGISTRY / "local"
OUT = REGISTRY / "lead-index.csv"
PARETO_OUT = LOCAL / "pareto.csv"
PARETO_SHEET_OUT = LOCAL / "pareto-sheet.csv"

OFFERS = ["fit_study", "fit_models", "fit_watch", "fit_pivot", "fit_money"]
ROLES = {"", "sensor-market", "sensor-premarket", "research", "clinical", "funder"}
SCALES = {"enterprise", "mid", "startup", "individual", "community"}

LEAD_CATALOGUES = [
    "doctor-influencers-catalogue.csv",
    "glucose-apps-catalogue.csv",
    "academic-cohorts-catalogue.csv",
    "funders-catalogue.csv",
    "glucose-rnd-catalogue.csv",
    "other-analytes-catalogue.csv",
    "adjacent-creators-catalogue.csv",
]

CLUSTER_NAME = {
    "K1": "Recruiters", "K2": "Clinical voices", "K3": "Science partners", "K4": "Integrators",
    "K5": "Glucose sensor makers", "K6": "Pre-market glucose", "K7": "Other analytes",
    "K8": "Money", "": "Unclustered",
}
CLUSTER_GET = {
    "K1": "Content for their audience; a game to share",
    "K2": "A citable human-vs-AI result for patient education",
    "K3": "A human baseline and models to benchmark on their cohort",
    "K4": "An on-device forecast and a watch surface they don't have to build",
    "K5": "A forecast layer for their sensor; evidence of how users read traces",
    "K6": "Algorithms that make a noisy signal usable; fusion with PPG",
    "K7": "Our forecasting pipeline retrained on their analyte",
    "K8": "A fundable, ethics-cleared open project",
    "": "",
}
CLUSTER_ASK = {
    "K1": "A post or newsletter mention aimed at the remaining participant gap",
    "K2": "Endorse the study, point patients at it, a talk slot",
    "K3": "Data access, joint analysis, a co-authored paper",
    "K4": "An API, a pilot or a feature partnership, and their users for the study",
    "K5": "Sensors, API or sandbox access, an investigator-initiated study or validation partnership",
    "K6": "Research collaboration, a paid pilot, data",
    "K7": "A pilot on their data",
    "K8": "A grant, an accelerator place, an investment",
    "": "",
}
BUSINESS = {"K4", "K5", "K6", "K7", "K8"}

# Value and effort, lead-clusters.md section 6.
BASE_VALUE = {"K1": 1, "K2": 2, "K3": 3, "K4": 3, "K5": 4, "K6": 3, "K7": 3, "K8": 4, "": 1}
BASE_EFFORT = {"community": 1, "individual": 2, "startup": 2, "mid": 3, "enterprise": 4, "": 3}
WARMTH_EFFORT = {"replied": -2, "sent": -1}
VERIFY_ALIVE_EFFORT = 2  # status "verify-alive": first find out whether the company still exists


def cluster(f: dict[str, int], role: str) -> str:
    """The ordered rule from lead-clusters.md section 3. First match wins."""
    if f["fit_models"] == 2 and role == "sensor-market":
        return "K5"
    if f["fit_models"] == 2 and role == "sensor-premarket":
        return "K6"
    if f["fit_pivot"] == 2:
        return "K7"
    if f["fit_watch"] == 2 or (f["fit_models"] == 2 and role != "research"):
        return "K4"
    if role == "research" and (f["fit_study"] >= 1 or f["fit_models"] >= 1):
        return "K3"
    if role == "clinical" and f["fit_study"] >= 1:
        return "K2"
    if f["fit_study"] >= 1:
        return "K1"
    if f["fit_pivot"] >= 1:
        return "K7"
    if f["fit_money"] >= 1:
        return "K8"
    return ""


def tags(f: dict[str, int], primary: str) -> str:
    """Other clusters where the lead scores 2, plus `funds` when it funds."""
    out = []
    if f["fit_pivot"] == 2 and primary != "K7":
        out.append("K7")
    if f["fit_watch"] == 2 and primary != "K4":
        out.append("K4")
    if f["fit_study"] == 2 and primary not in {"K1", "K2", "K3"}:
        out.append("K1")
    if f["fit_money"] >= 1 and primary != "K8":
        out.append("funds")
    return ";".join(out)


def clamp(x: int) -> int:
    return max(1, min(5, x))


def value_score(primary: str, relevance: str, own_forecast: str, scale: str) -> int:
    v = BASE_VALUE[primary] + {"A": 1, "C": -1}.get(relevance, 0)
    if primary in {"K4", "K5", "K6", "K7"} and own_forecast == "yes":
        v -= 1
    if primary in {"K3", "K4", "K5", "K6", "K7"} and scale == "community":
        v -= 1  # an open-source or volunteer community brings users and code, not a budget
    return clamp(v)


def effort_score(scale: str, own_forecast: str, open_intake: str, warmth: str = "",
                 status: str = "") -> int:
    e = BASE_EFFORT.get(scale, 3)
    e += VERIFY_ALIVE_EFFORT if status == "verify-alive" else 0
    e += 1 if own_forecast == "yes" else 0
    e -= 1 if open_intake == "yes" else 0
    e += WARMTH_EFFORT.get(warmth, 0)
    return clamp(e)


# --- first-pass scores for the older catalogues -------------------------------
# (study, models, watch, pivot, money), role

CLINICAL_MEDIA = {
    "yt-sugarmd", "yt-olga-pavlova", "ig-drayshan", "pod-tcoyd",
    "ig-diabetes-nurse-kate", "ig-ro-nicoletalupascu", "ig-ro-nicoletalupascu-2",
    "ig-ro-andreeapetraflorea", "ig-ro-andrabalcangiu", "ig-ro-titulescu", "ig-ro-dedubianca",
    "yt-drvmohan", "ig-ua-zelinska",
}
CLINICAL_ORGS = {"ddg", "easd-efsd", "ada", "srdnbm-ro", "frdnbm-ro", "ispad", "tcoyd", "oedg"}
RESEARCH_ORGS = {"dri", "joslin", "daref"}
BIG_FOUR_IIS = {"abbott", "dexcom", "medtronic", "roche"}  # investigator-initiated study programmes

OVERRIDES: dict[str, tuple[tuple[int, int, int, int, int], str]] = {
    "orgs:tidepool": ((2, 2, 1, 0, 0), ""),
    "orgs:nightscout": ((2, 1, 2, 0, 1), ""),
    "orgs:openaps": ((2, 2, 1, 0, 0), ""),
    "orgs:danii": ((2, 0, 1, 0, 0), ""),
    # glucose makers with a ketone line: Libre Duo (FDA, Aug 2026); SiBionics KS1/KS3
    "cgm:abbott": ((1, 2, 1, 2, 1), "sensor-market"),
    "cgm:sibionics": ((1, 2, 1, 2, 0), "sensor-market"),
    "jp:jp-ltt": ((0, 2, 0, 1, 0), "sensor-premarket"),
    "jp:jp-cureapp": ((0, 2, 1, 0, 0), ""),
    "jp:jp-micin": ((0, 2, 1, 0, 0), ""),
    "jp:jp-arkray": ((1, 2, 1, 0, 0), ""),  # blood-glucose meters and a phone app, no CGM found
    "jp:jp-terumo": ((1, 2, 1, 0, 0), "sensor-market"),
    "jp:jp-dexcom-japan": ((1, 2, 1, 0, 0), "sensor-market"),
    "jp:jp-abbott-japan": ((1, 2, 1, 2, 0), "sensor-market"),
    "jp:jp-phc-ascensia": ((1, 1, 0, 0, 0), ""),  # its diabetes division sells BGM, not CGM
    "jp:jp-renascience": ((0, 1, 0, 1, 0), "research"),
    "jp:jp-aist": ((0, 1, 0, 1, 0), "research"),
    "jp:jp-riken": ((0, 1, 0, 1, 0), "research"),
    "jp:jp-jds": ((2, 0, 0, 0, 0), "clinical"),
    "jp:jp-efsd-jds-fellowship": ((0, 0, 0, 0, 2), "funder"),
    "li:glooko": ((1, 2, 1, 0, 0), ""),
    "li:bigfoot-biomedical-inc-": ((0, 2, 1, 0, 0), ""),
    "li:serpentineventures": ((0, 0, 0, 0, 2), "funder"),
    "li:flora-salim-6958986": ((1, 1, 0, 0, 0), "research"),
    "media:bl-t1dexchange": ((2, 1, 0, 0, 0), "research"),
}

ALIASES: list[list[str]] = [
    ["orgs:beyondtype1", "li:beyond-type1", "media:yt-beyond-type1", "media:ig-beyondtype1", "media:bl-beyondtype1"],
    ["orgs:diatribe", "li:diatribenews", "media:bl-diatribe"],
    ["orgs:diabetes-uk", "media:yt-diabetes-uk", "media:ig-diabetesuk"],
    ["orgs:bt1d-uk", "media:bl-breakthrough-t1d-uk"],
    ["orgs:tcoyd", "media:pod-tcoyd"],
    ["orgs:diabetes-strong", "media:yt-diabetes-strong", "media:bl-diabetes-strong"],
    ["orgs:t1international", "media:bl-t1international"],
    ["orgs:ascotid-ro", "media:web-ascotid", "venues:ws-ascotid-mures"],
    ["li:thediabeteslink", "media:bl-thediabeteslink"],
    ["orgs:retete-diabetici-ro", "media:web-retete-diabetici"],
    ["orgs:ada", "media:fb-ada"],
    ["cgm:abbott", "jp:jp-abbott-japan"],
    ["cgm:dexcom", "media:yt-dexcom", "jp:jp-dexcom-japan"],
    ["orgs:srdnbm-ro", "venues:ws-srdnbm-congres"],
    ["orgs:frdnbm-ro", "venues:ws-frdnbm"],
    ["media:ig-ro-nicoletalupascu", "media:ig-ro-nicoletalupascu-2"],
    ["media:yt-diabetech", "media:pod-diabetech"],
    ["orgs:bt1d-usa", "media:ig-breakthrought1d"],
    ["li:eucitsci", "adjacent-creators:s4-eu-citizen-science"],
    ["academic-cohorts:s5-zoe", "adjacent-creators:s4-zoe"],
    ["doctor-influencers:s1-us-attia", "adjacent-creators:s4-peter-attia"],
]
NOT_DUPLICATES = {frozenset({"orgs:drwf-uk", "orgs:drwf-usa"})}


def read(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def legacy_rows() -> list[dict]:
    """Rows from the older catalogues, with first-pass scores."""
    attrs = {r["source"]: r for r in read(REGISTRY / "lead-attributes.csv")}
    out = []

    def add(src, name, segment, country, url, ask, relevance, status, scores, role,
            side="study", scale="", own="unknown", intake="no", business_ask=""):
        if src in OVERRIDES:
            scores, role = OVERRIDES[src]
        a = attrs.get(src, {})
        out.append({
            "src": src, "name": name, "side": side, "segment": segment, "role": role,
            "country": country, "url": url, "study_ask": ask,
            "business_ask": business_ask or a.get("business_ask", ""),
            "relevance": relevance, "status": status, "what_they_get": "",
            "org_scale": a.get("org_scale") or scale, "own_forecast": a.get("own_forecast") or own,
            "open_intake": a.get("open_intake") or intake, **dict(zip(OFFERS, scores)),
        })

    for r in read(REGISTRY / "cgm-manufacturers-catalogue.csv"):
        tier = int(r["tier"] or 3)
        premarket = tier == 4
        money = 1 if r["mfr_id"] in BIG_FOUR_IIS else 0
        role = "sensor-premarket" if premarket else "sensor-market"
        if r.get("role") == "integrator":  # sells a CGM made by someone else
            role = ""
        elif r.get("role"):
            role = r["role"]
        add(f"cgm:{r['mfr_id']}", r["name"], "B3" if premarket else ("B1" if tier <= 2 else "B2"),
            r["country"], r["website"], r["suggested_ask"],
            r.get("relevance") or {1: "A", 2: "A", 3: "B"}.get(tier, "B"),
            r["status"], (0 if premarket else 1, 2, 0 if premarket else 1, 0, money),
            role, side="business",
            scale=r.get("org_scale") or ("enterprise" if tier <= 2 else "startup" if premarket else "mid"),
            own=r.get("own_forecast") or "unknown", intake=r.get("open_intake") or "no",
            business_ask=r.get("business_ask", ""))

    for r in read(REGISTRY / "diabetes-orgs-catalogue.csv"):
        oid = r["org_id"]
        funds = 1 if r["grants"].startswith(("Yes", "Small")) else 0
        role = "clinical" if oid in CLINICAL_ORGS else "research" if oid in RESEARCH_ORGS else ""
        add(f"orgs:{oid}", r["name"], "S3", r["country"], r["url"], "", "", r["status"],
            (2, 1 if role == "research" else 0, 0, 0, funds), role, scale="mid", own="no")

    for r in read(REGISTRY / "japan-contacts-catalogue.csv"):
        cat = r["category"]
        scores, role = {
            "research": ((2, 1, 0, 0, 0), "research"),
            "funding": ((0, 0, 0, 0, 2), "funder"),
            "professional": ((2, 0, 0, 0, 0), "clinical"),
            "industry": ((1, 2, 1, 0, 0), ""),
        }.get(cat, ((2, 0, 0, 0, 0), ""))
        seg = {"research": "S5", "funding": "F", "industry": "B5", "creator": "S4",
               "media": "S4", "advocacy": "S3", "professional": "S3"}.get(cat, "S3")
        add(f"jp:{r['jp_id']}", r["name"], seg, "JP", r["url"], r["suggested_ask"], r["relevance"],
            r["status"], scores, role, side="business" if cat == "industry" else "study",
            scale="individual" if r["type"] == "person" else "mid", own="no")

    for r in read(REGISTRY / "linkedin-people-catalogue.csv"):
        cat = r["category"]
        scores, role = {
            "research": ((2, 1, 0, 0, 0), "research"),
            "professional": ((2, 0, 0, 0, 0), "clinical"),
            "funding": ((0, 0, 0, 0, 2), "funder"),
        }.get(cat, ((2, 0, 0, 0, 0), ""))
        seg = {"research": "S5", "professional": "S3", "funding": "F", "industry": "B5"}.get(cat, "S3")
        add(f"li:{r['entity_id']}", r["name"], seg, r["country"], r["url"], r["suggested_ask"],
            r["relevance"], r["status"], scores, role,
            side="business" if cat == "industry" else "study", scale="mid", own="no")

    for r in read(REGISTRY / "media-catalogue.csv"):
        mid = r["media_id"]
        clinical = mid in CLINICAL_MEDIA
        add(f"media:{mid}", r["name"], "S1" if clinical else ("S3" if r["category"] == "advocacy" else "S4"),
            "", r["handle_or_url"], r["suggested_ask"], r["relevance"], r["status"],
            (2, 0, 0, 0, 0), "clinical" if clinical else "",
            scale="mid" if r["category"] in {"advocacy", "media", "industry"} else "individual", own="no")

    for r in read(REGISTRY / "workshop-venues-catalogue.csv"):
        role = "clinical" if r["type"] == "professional-society" else ""
        add(f"venues:{r['venue_id']}", r["name"], "S3", r["country"], r["url"], r["suggested_ask"],
            r["relevance"], r["status"], (2, 0, 0, 0, 0), role, scale="mid", own="no")
    return out


def derive_role(r: dict[str, str]) -> str:
    """Lead catalogues name a role when they have one; otherwise it follows the segment."""
    if r.get("role"):
        return r["role"].strip()
    seg, claimed = r["segment"], r.get("primary_cluster", "")
    if seg == "S1" or claimed == "K2":
        return "clinical"
    if seg == "S5":
        return "research"
    if seg == "F":
        return "funder"
    if seg in {"B2", "B3"}:
        return {"K5": "sensor-market", "K6": "sensor-premarket"}.get(claimed, "")
    return ""


def lead_catalogue_rows(problems: list[str]) -> list[dict]:
    out = []
    for name in LEAD_CATALOGUES:
        prefix = name.removesuffix("-catalogue.csv")
        for r in read(REGISTRY / name):
            try:
                scores = {k: int(r[k] or 0) for k in OFFERS}
            except ValueError:
                problems.append(f"{name}: {r['lead_id']} has a non-numeric fit score")
                continue
            role = derive_role(r)
            if role not in ROLES:
                problems.append(f"{name}: {r['lead_id']} role '{role}' is not one of {sorted(ROLES)}")
            scale = (r.get("org_scale") or "").strip()
            if scale and scale not in SCALES:
                problems.append(f"{name}: {r['lead_id']} org_scale '{scale}' is not one of {sorted(SCALES)}")
            out.append({
                "src": f"{prefix}:{r['lead_id']}", "name": r["name"], "segment": r["segment"],
                "side": "business" if r["segment"].startswith("B") or r["segment"] == "S2/B5" else "study",
                "role": role, "country": r["country"], "url": r["url"],
                "study_ask": "" , "business_ask": "", "our_ask": r["our_ask"],
                "what_they_get": r["what_they_get"], "relevance": r["relevance"],
                "status": r.get("status") or "uncontacted", "org_scale": scale,
                "own_forecast": (r.get("own_forecast") or "unknown").strip(),
                "open_intake": (r.get("open_intake") or "no").strip(), **scores,
            })
    return out


def norm(name: str) -> str:
    name = re.sub(r"\(.*?\)", "", name.lower())
    name = re.sub(r"\b(inc|ltd|gmbh|ag|co|corp|llc|the|foundation|association|society)\b\.?", "", name)
    return re.sub(r"[^a-z0-9]", "", name)


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 on problems")
    args = ap.parse_args()

    problems: list[str] = []
    rows = legacy_rows() + lead_catalogue_rows(problems)
    by_src = {r["src"]: r for r in rows}

    alias_of = {}
    for group in ALIASES:
        missing = [s for s in group if s not in by_src]
        if missing:
            problems.append(f"ALIASES names rows that do not exist: {', '.join(missing)}")
        for s in group:
            alias_of[s] = group[0]

    leads: dict[str, dict] = {}
    for r in rows:
        head = alias_of.get(r["src"], r["src"])
        if head in leads:
            lead = leads[head]
            lead["sources"].append(r["src"])
            for k in OFFERS:  # an alias can only raise a score
                lead[k] = max(lead[k], r[k])
            lead["role"] = lead["role"] or r["role"]
            continue
        leads[head] = {**r, "sources": [r["src"]]}

    seen: dict[str, str] = {}
    for head, lead in leads.items():
        key = norm(lead["name"])
        if key and key in seen and frozenset({seen[key], head}) not in NOT_DUPLICATES:
            problems.append(f"possible duplicate, not aliased: {seen[key]} and {head} ('{lead['name']}')")
        seen.setdefault(key, head)

    out = []
    for head, lead in leads.items():
        f = {k: lead[k] for k in OFFERS}
        primary = cluster(f, lead["role"])
        if not primary:
            problems.append(f"{head}: no rule matches its scores; review by hand")
        # A business-side lead is pitched the business ask; the study ask stays visible beside it.
        ask = lead.get("our_ask") or (
            lead["business_ask"] if primary in BUSINESS and lead["business_ask"] else lead["study_ask"])
        out.append({
            "lead_id": head.split(":", 1)[1], "name": lead["name"], "side": lead["side"],
            "segment": lead["segment"], "role": lead["role"], "country": lead["country"], **f,
            "primary_cluster": primary, "cluster_name": CLUSTER_NAME[primary],
            "cluster_tags": tags(f, primary),
            "org_scale": lead["org_scale"], "own_forecast": lead["own_forecast"],
            "open_intake": lead["open_intake"],
            "value": value_score(primary, lead["relevance"], lead["own_forecast"], lead["org_scale"]),
            "effort": effort_score(lead["org_scale"], lead["own_forecast"], lead["open_intake"],
                                   status=lead["status"]),
            "what_they_get": lead["what_they_get"] or CLUSTER_GET[primary],
            "our_ask": ask or CLUSTER_ASK[primary],
            "study_ask": lead["study_ask"] if primary in BUSINESS and lead["study_ask"] != ask else "",
            "relevance": lead["relevance"], "url": lead["url"],
            "sources": ";".join(lead["sources"]), "status": lead["status"],
        })

    for dup, n in Counter(r["lead_id"] for r in out).items():
        if n > 1:
            problems.append(f"lead_id '{dup}' appears {n} times; rename one in its catalogue")

    order = {f"K{i}": i for i in range(1, 9)}
    out.sort(key=lambda r: (order.get(r["primary_cluster"], 99), -r["value"] / r["effort"], r["name"].lower()))
    write(OUT, out)

    # Pareto view: warmth from the local contact history, K1 collapsed to one row.
    warm = {r["lead_id"]: r for r in read(LOCAL / "warm-leads.csv")}
    unknown_warm = sorted(set(warm) - {r["lead_id"] for r in out})
    pareto = []
    k1 = [r for r in out if r["primary_cluster"] == "K1"]
    for r in out:
        if r["primary_cluster"] == "K1":
            continue
        w = warm.get(r["lead_id"], {}).get("warmth", "")
        eff = effort_score(r["org_scale"], r["own_forecast"], r["open_intake"], w, r["status"])
        pareto.append({
            "lead_id": r["lead_id"], "name": r["name"], "cluster": f"{r['primary_cluster']} {r['cluster_name']}",
            "tags": r["cluster_tags"], "value": r["value"], "effort": eff, "warmth": w,
            "org_scale": r["org_scale"], "own_forecast": r["own_forecast"], "open_intake": r["open_intake"],
            "our_ask": r["our_ask"], "url": r["url"], "relevance": r["relevance"],
        })
    if k1:
        pareto.append({
            "lead_id": "k1-recruiters", "name": f"All {len(k1)} recruiters, worked as one campaign",
            "cluster": "K1 Recruiters", "tags": "", "value": 2, "effort": 2, "warmth": "",
            "org_scale": "community", "own_forecast": "no", "open_intake": "no",
            "our_ask": CLUSTER_ASK["K1"], "url": "", "relevance": "",
        })
    warm_first = {"replied": 0, "sent": 1, "": 2}
    pareto.sort(key=lambda r: (-r["value"] / r["effort"], -r["value"], warm_first[r["warmth"]],
                               r["effort"], r["name"].lower()))
    write(PARETO_OUT, pareto)
    # The Sheet is shared beyond this machine, so its copy carries no warmth: the
    # same ranking computed without the contact history.
    sheet = []
    for r in pareto:
        lead = next((x for x in out if x["lead_id"] == r["lead_id"]), None)
        eff = lead["effort"] if lead else r["effort"]
        sheet.append({k: v for k, v in {**r, "effort": eff}.items() if k != "warmth"})
    sheet.sort(key=lambda r: (-r["value"] / r["effort"], -r["value"], r["effort"], r["name"].lower()))
    write(PARETO_SHEET_OUT, sheet)

    counts = Counter(r["primary_cluster"] or "unclustered" for r in out)
    print(f"{OUT.relative_to(REPO)}: {len(out)} leads from {len(rows)} catalogue rows")
    print("  " + "  ".join(f"{k}={counts[k]}" for k in sorted(counts, key=lambda k: order.get(k, 99))))
    print(f"{PARETO_OUT.relative_to(REPO)}: {len(pareto)} rows, {len(warm)} warm leads applied")
    for lid in unknown_warm:
        problems.append(f"warm-leads.csv names '{lid}', which is not in the index")
    for p in problems:
        print(f"  ! {p}")
    return 1 if (args.check and problems) else 0


if __name__ == "__main__":
    sys.exit(main())
