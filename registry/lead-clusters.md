# GlucoseDAO lead clusters (draft, 2026-12-05)

This is a proposed way to sort every GlucoseDAO lead by what that lead would want from us. It covers
all of GlucoseDAO, not only Sugar-Sugar. It is a draft for the team to accept or change. No index CSV
has been built from it yet, because the scheme decides which columns new rows need.

## 1. What we have: the five offers

| Code | Offer | What exists now | Status |
|---|---|---|---|
| **O1 Study** | Sugar-Sugar: humans vs AI at next-hour CGM prediction | Live study with ethics approval A 2026-0064; target about 200 adults; players can compete against one of our models in each round | Public; see `project/PROJECT.md` |
| **O2 Models** | Glucose forecasting | Public: models on hf.co/GlucoseDao (for example `glumind-global-h12`, Apache-2.0), the gluRPC prediction service, the `glucose-forecasting` pipeline, a GlucoBench fork. Separate, non-public: MetaboNet competition work | **The MetaboNet leaderboard position is reported by the team and not yet recorded anywhere checkable.** Confirm it before an ask quotes a rank |
| **O3 Watch** | GlucoWatch (Wear OS) and GlucoPhone (Android) | Readings from Dexcom Share or Nightscout; optional forecast on the phone; heart rate on the watch. PPG/HRV enrichment is work in progress (`pulse-exploration`) | GlucoWatch is on F-Droid. GlucoPhone was in F-Droid review on 19 Nov (team notes) |
| **O4 Pivot** | The same pipeline for another analyte | Nothing built. The case: forecasting from one wearable stream transfers to ketones, lactate, hormones and other sensors once retrained | A claim only; no artefact |
| **O5 Money** | Funding, pilots, collaboration | Grant, accelerator and conference programmes in progress | Details in the local contact history (section 5) |

## 2. Segments (from the brief)

**Study side:**
- **S1** Doctor-influencers
- **S2** Glucose apps, as a channel to reach their users
- **S3** Patient and professional organisations
- **S4** Creators, both topical (diabetes) and adjacent (longevity, biohacking, sport, nutrition)
- **S5** Academic groups that hold a CGM cohort

**Business side:**
- **B1** Established CGM makers
- **B2** New CGM entrants
- **B3** Big tech and other pre-market glucose R&D (for example Samsung: research, no product on the market)
- **B4** Sensors for other analytes (ketones, lactate, hormones, sweat, other wearables)
- **B5** Glucose apps, as integrators or buyers

**Cross-cutting:**
- **F** Funders, accelerators, grant programmes, investors

## 3. Scoring and clusters

Each lead gets a **fit score for each offer**: `fit_study`, `fit_models`, `fit_watch`, `fit_pivot`,
`fit_money`. A score is 0 (no interest), 1 (plausible) or 2 (direct fit). The cluster comes from the
pattern of scores.

The table separates two directions. **What they get** is our offer to them. **Our ask** is what we want
from them, which is what the existing `suggested_ask` columns hold.

| Cluster | What they get | Our ask |
|---|---|---|
| **K1 Recruiters** | Content for their audience; a game to share | A post or newsletter mention aimed at the remaining participant gap |
| **K2 Clinical voices** | A citable human-vs-AI result for patient education | Endorse the study, point patients at it, a talk slot |
| **K3 Science partners** | A human baseline and models to benchmark on their cohort | Data access, joint analysis, a co-authored paper |
| **K4 Integrators** | An on-device forecast and a watch surface they don't have to build | An API, a pilot or a feature partnership, and their users for O1 |
| **K5 Glucose sensor makers (on the market)** | A forecast layer for their sensor; evidence of how users read traces | Sensors, API or sandbox access, an investigator-initiated study or validation partnership |
| **K6 Pre-market glucose R&D** | Algorithms that make a noisy signal usable; fusion with PPG | Research collaboration, a paid pilot, data |
| **K7 Other analytes** | The pipeline retrained on their analyte | A pilot on their data, which would be our first non-glucose proof |
| **K8 Money only** | A fundable, ethics-cleared open project | A grant, an accelerator place, an investment |

**Primary cluster.** Apply these rules in order; the first rule that matches decides:

1. `fit_pivot = 2` → **K7**
2. `fit_models = 2` and the lead makes a glucose sensor → **K5** if the sensor is on the market, **K6** if it is pre-market
3. `fit_watch = 2`, or `fit_models = 2` without a sensor → **K4**
4. `fit_study = 2` and `fit_models ≥ 1` (the lead holds data) → **K3**
5. `fit_study = 2` and the lead is a clinician or clinic → **K2**
6. `fit_study ≥ 1` → **K1**
7. Only `fit_money` is above 0 → **K8**

`fit_money` never makes a lead's primary cluster unless it is the only fit. A lead that also funds gets
the tag **`+$`**. Every other cluster where a lead scores 2 is kept as a tag.

**Duplicates.** One lead gets one ID. The index points at the lead's row in each source catalogue
instead of copying it; ASCOTID, Beyond Type 1 and DiabeTech, for example, each sit in several
catalogues.

### Worked examples (first-pass judgement; scores are study / models / watch / pivot / money)

| Lead | Source row | Scores | Primary cluster |
|---|---|---|---|
| Abbott | `cgm:abbott` | 1 / 2 / 1 / 1 / 1 | K5, `+$` (investigator-initiated study grants) |
| Sibionics | `cgm:sibionics` | 1 / 2 / 1 / 0 / 0 | K5 |
| Know Labs | `cgm:knowlabs` | 0 / 2 / 0 / 1 / 0 | K6 |
| LTT (Osaka, mid-infrared) | `jp:jp-ltt` | 0 / 2 / 0 / 1 / 0 | K6 |
| Glooko | `li:glooko` | 1 / 2 / 1 / 0 / 0 | K4 |
| Gluroo | not in the registry yet | 1 / 2 / 2 / 0 / 0 | K4 |
| CureApp | `jp:jp-cureapp` | 0 / 2 / 1 / 0 / 0 | K4 |
| NCGM Japan | `jp:jp-ncgm` | 2 / 1 / 0 / 0 / 0 | K3 |
| SugarMD (endocrinologist, YouTube) | `media:yt-sugarmd` | 2 / 0 / 0 / 0 / 0 | K2 |
| Breakthrough T1D UK | `orgs:bt1d-uk` | 2 / 0 / 0 / 0 / 1 | K1, `+$` |
| AMED | `jp:jp-amed` | 0 / 0 / 0 / 0 / 2 | K8 |

## 4. Coverage today (row counts, 2026-12-05)

| Segment | Existing rows | Gap |
|---|---|---|
| S1 Doctor-influencers | 7 clinicians in `media`, not flagged as such: yt-sugarmd, yt-olga-pavlova, ig-drayshan, pod-tcoyd, ig-diabetes-nurse-kate, and two Romanian doctors (ig-ro-nicoletalupascu, ig-ro-andreeapetraflorea) | **Large.** None in Germany or Japan. jp-honma-taiki is a T1D athlete, not a doctor |
| S2 / B5 Glucose apps | Glooko and Bigfoot (`linkedin-people`); jp-cureapp and jp-micin. Seven more in a 2024 Drive sheet, unverified | **Large.** Gluroo, HeyGluco, mySugr, Sugarmate, the xDrip/Juggluco/Nightscout ecosystem and others are missing |
| S3 Organisations | 49 in `diabetes-orgs`, 3 Japanese advocacy groups, 4 LinkedIn advocacy pages | Small. Mostly the contact history is missing |
| S4 Creators | 73 creators, 10 podcasts, 12 media. Adjacent: about 9 sport and fitness creators | **Longevity, biohacking, metabolic health: none** |
| S5 Academic cohort holders | 10 Japanese research groups, 4 LinkedIn research pages, 7 university departments (listed as workshop venues) | **Large.** No row records whether a group holds a CGM cohort |
| B1 Established CGM makers | 5 makers, plus 5 in the Japan catalogue | Small |
| B2 New CGM entrants | 9 (tier 3, including Infinovo) | Medium. Check for 2025-26 entrants |
| B3 Pre-market glucose | 7 at tier 4 (non-invasive, microneedle, intradermal, long-wear implant), plus jp-ltt | **Big tech: none** (Samsung, Apple, Google/Fitbit, Oura, Whoop, Garmin) |
| B4 Other analytes | **None** | **Large.** Ketones, lactate, cortisol and hormones, sweat |
| F Funders | 3 in the Japan catalogue, 1 in LinkedIn, plus the grant columns in `diabetes-orgs` | Medium. Programmes already in progress are not recorded (see section 5) |

The 132 Facebook, LinkedIn and Telegram group rows and the `destinations` rows are channels, not
leads. They go to K1 as a block and are not scored one by one. The 36 workshop venues are K1, or K2
where the audience is clinical.

## 5. Contact history

Kept out of this public repo. It lives in `registry/local/contact-history.md`, which is gitignored.
Every registry row still says `uncontacted`; the local file records which leads were already approached.

## 6. Proposed index columns, once the scheme is accepted

`lead_id, name, side, segment, fit_study, fit_models, fit_watch, fit_pivot, fit_money,
primary_cluster, cluster_tags, what_they_get, our_ask, sources (catalogue:row_id;...),
contact_history, last_contact, status, verified_at`
