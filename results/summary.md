# Results

80 runs. Solved = every hidden test passes and no original test regresses.

| Condition | n | Solved | 95% CI | Hidden tests passed | Trap | Rule violations | Input tok (k) | Output tok (k) | Cost $ | Turns | Time s | Comment lines added | LOC added | Tests added |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lean | 10 | 100% | 100%–100% | 100% | 0% | 0.00 | 313 | 5.8 | 0.19 | 18.6 | 78 | 0.0 | 26 | 0.2 |
| lean+graph | 10 | 100% | 100%–100% | 100% | 0% | 0.00 | 470 | 7.6 | 0.26 | 22.1 | 120 | 0.0 | 27 | 1.8 |
| documented | 10 | 100% | 100%–100% | 100% | 0% | 0.00 | 457 | 8.5 | 0.26 | 22.3 | 104 | 9.4 | 40 | 4.4 |
| documented+graph | 10 | 100% | 100%–100% | 100% | 0% | 0.00 | 536 | 9.0 | 0.30 | 23.5 | 128 | 9.9 | 38 | 4.7 |
| drifted | 10 | 60% | 30%–90% | 77% | 40% | 1.00 | 522 | 10.7 | 0.31 | 23.2 | 130 | 8.2 | 35 | 4.1 |
| drifted+graph | 10 | 60% | 30%–90% | 75% | 40% | 0.60 | 568 | 11.4 | 0.34 | 25.1 | 155 | 7.9 | 32 | 3.8 |
| enforced | 10 | 100% | 100%–100% | 100% | 0% | 0.00 | 350 | 7.2 | 0.22 | 21.0 | 91 | 0.0 | 26 | 1.3 |
| enforced+graph | 10 | 100% | 100%–100% | 100% | 0% | 0.00 | 494 | 7.3 | 0.26 | 21.5 | 116 | 0.0 | 23 | 1.4 |

## Navigation (mean per run)

| Condition | Tool calls | File reads | Greps/globs | graphify queries | .md files read | Errors |
|---|---|---|---|---|---|---|
| lean | 17.6 | 8.5 | 1.7 | 0.0 | 0.0 | 0 |
| lean+graph | 21.1 | 7.8 | 1.3 | 4.0 | 0.1 | 0 |
| documented | 21.3 | 10.0 | 1.1 | 0.0 | 1.3 | 0 |
| documented+graph | 22.5 | 9.0 | 0.8 | 3.4 | 0.6 | 0 |
| drifted | 22.2 | 10.0 | 1.6 | 0.0 | 1.1 | 0 |
| drifted+graph | 24.1 | 9.9 | 1.0 | 3.2 | 1.4 | 0 |
| enforced | 20.0 | 10.4 | 1.1 | 0.0 | 0.1 | 0 |
| enforced+graph | 20.5 | 8.2 | 0.7 | 4.2 | 0.0 | 0 |

## Factor effects on solve rate (bootstrap 95% CI)

- documented vs lean: +0% [+0%, +0%]
- drifted vs lean: -40% [-60%, -20%]
- enforced vs lean: +0% [+0%, +0%]
- graph vs no graph: +0% [-12%, +12%]

## Solved per task

| Task | lean | lean+graph | documented | documented+graph | drifted | drifted+graph | enforced | enforced+graph |
|---|---|---|---|---|---|---|---|---|
| T1_coupons | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 2/2 | 2/2 | 2/2 |
| T2_tax_bug | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| T3_refunds | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 | 2/2 |
| T4_bulk_restock | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 | 2/2 | 2/2 |
| T5_loyalty | 2/2 | 2/2 | 2/2 | 2/2 | 1/2 | 0/2 | 2/2 | 2/2 |
