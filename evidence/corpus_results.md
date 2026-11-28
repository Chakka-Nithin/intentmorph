# Review corpus: shipped vs patched extractor

The corpus was labelled by an independent adversarial reviewer agent and **was also used to tune the patch, so it is not an independent hold-out.** 'ambiguous' cases are excluded. Scoring follows the reviewer's `run_adv.py`.

| set | scored | shipped correct | patched correct | retention regressions | content regressions | fixed by patch | wrong in both |
|---|---|---|---|---|---|---|---|
| adv | 151 | 71 | 99 | 1 | 0 | 29 | 51 |
| holdout | 53 | 35 | 44 | 0 | 0 | 9 | 9 |
| holdout2 | 40 | 23 | 24 | 0 | 0 | 1 | 16 |
| **total** | **244** | **129** | **167** | **1** | **0** | **39** | **76** |

Regressions against shipped (case: prompt → shipped / patched):

- `adv/TY01` (retention, flag=contrived): 'Pleasedo not email the vendor.' → `('Pleasedo not email the vendor.',)` / `()`
