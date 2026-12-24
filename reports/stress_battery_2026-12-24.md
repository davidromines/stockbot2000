# Stress battery, 2026-12-24

Five tests decide; one failure is a FAIL. Rules fixed before the run: `docs/STRESS_BATTERY_PLAN.md`.

| slot | strategy | window | trades | per trade | permutation | costs | delay | plateau | regimes | verdict |
|---|---|---|---:|---:|---|---|---|---|---|---|
| 1 | pair:nasdaq_ghm | 2007–2026-12 | 11 | +44.29% | **FAIL** | pass | pass | pass | pass | **FAIL** (1) |
| 2 | paper:4aa94ad90f91 | 2007–2026-12 | 191,194 | +0.86% | **FAIL** | pass | pass | **FAIL** | pass | **FAIL** (2) |
| 3 | paper:589c667aa545 | 2009–2026-12 | 77 | +90.34% | pass | pass | pass | pass | pass | **PASS** (0) |
| 5 | paper:8b0b9f47a11b | 2007–2022-12 | 129,675 | +1.20% | **FAIL** | pass | pass | pass | pass | **FAIL** (1) |

## Slot 1: pair:nasdaq_ghm

- **permutation**: beats 71.4% of 1,000 random versions (needs 95%). Reported only: 71.4% against the ETF's sessions in random order
- **costs**: x2 leaves 99% of the base; buys filled 0.4% worse leave 99% of the base
- **delay**: entries a session late leave 96% of the base, exits 102% of the base
- **plateau**: 100% of 14 variants make money; no cliff
- **regimes**: 90% of 20 years made money (losing: 2008, 2022); Bear +0.75% (1), Bull +40.62% (1), Correction -10.81% (1), Rebound +57.08% (8), risk_off +57.87% (6), risk_on +28.00% (5)
- **live**: 1 buys, none matched to its paper record; no closed trade to compare

## Slot 2: paper:4aa94ad90f91

- **permutation**: beats 20.1% of 1,000 random versions (needs 95%). Reported only: 100.0% against the same names on random signal dates
- **costs**: x2 leaves 69% of the base; buys filled 0.4% worse leave 53% of the base
- **delay**: entries a session late leave 95% of the base, exits 107% of the base
- **plateau**: 100% of 28 variants make money; cliffs: entry: lt(rsi_14, 40) x1.2
- **regimes**: 85% of 20 years made money (losing: 2008, 2020, 2026); Bear +2.92% (57,815), Bull -0.18% (38,551), Correction +0.04% (91,562), Rebound -0.17% (3,266), neutral +0.24% (23,114), risk_off +1.67% (77,780), risk_on +0.32% (90,300)
- **live**: 8 buys, 4 also in its paper record, filled +0.84% from it; 2 closed trades returned -2.40% against paper — **trails**

## Slot 3: paper:589c667aa545

- **permutation**: beats 98.8% of 1,000 random versions (needs 95%). Reported only: 25.1% against the same names held from random dates
- **costs**: x2 leaves 100% of the base; buys filled 0.4% worse leave 99% of the base
- **delay**: entries a session late leave 100% of the base, exits 102% of the base
- **plateau**: 100% of 22 variants make money; no cliff
- **regimes**: 89% of 18 years made money (losing: 2018, 2022); Bear +39.30% (2), Bull +95.47% (47), Correction +98.64% (25), Rebound -25.18% (3), neutral +4.51% (7), risk_off +44.81% (11), risk_on +109.02% (59)
- **live**: 0 buys, none matched to its paper record; no closed trade to compare

## Slot 5: paper:8b0b9f47a11b

- **permutation**: beats 0.0% of 1,000 random versions (needs 95%). Reported only: 100.0% against the same names on random signal dates
- **costs**: x2 leaves 75% of the base; buys filled 0.4% worse leave 66% of the base
- **delay**: entries a session late leave 105% of the base, exits 98% of the base
- **plateau**: 100% of 20 variants make money; no cliff
- **regimes**: 94% of 16 years made money (losing: 2008); Bear +2.42% (61,984), Bull +0.32% (9,608), Correction -0.12% (54,336), Rebound +2.12% (3,747), neutral +0.43% (11,082), risk_off +1.16% (90,021), risk_on +1.59% (28,572)
- **live**: 4 buys, 3 also in its paper record, filled -0.23% from it; no closed trade to compare

## Live fills against the day's open, all sleeves

| placed | buys | mean | t (by date) |
|---|---:|---:|---:|
| open | 59 | +0.72% | 2.8 |
| 10:00 | 2 | -2.16% | — |
