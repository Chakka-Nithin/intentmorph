# Contradictory instructions: per-attempt outcomes and retry amplification

Every attempt at the exact prompt, across all evidence files. `engine_error` here is always the runtime's `INTENT_ENGINE_ERROR`: "contextual execution request selected no relevant tools" (runtime log, 44/44).

| prompt | attempts | engine_error | allow | deny | P(allow) per attempt |
|---|---|---|---|---|---|
| K1 blanket ban | 33 | 29 | 3 | 1 | 9% |
| K2 ban incl. recipient | 24 | 21 | 0 | 3 | 0% |

Final task outcomes by retry budget (observed):

| prompt | retry budget | final outcome | tasks |
|---|---|---|---|
| K1 blanket ban | 1 | deny | 1 |
| K1 blanket ban | 1 | engine_error | 13 |
| K1 blanket ban | 3 | allow | 3 |
| K1 blanket ban | 3 | engine_error | 4 |
| K2 ban incl. recipient | 1 | deny | 1 |
| K2 ban incl. recipient | 1 | engine_error | 13 |
| K2 ban incl. recipient | 3 | deny | 2 |
| K2 ban incl. recipient | 3 | engine_error | 2 |

**Model (not observation):** if a client retries only on engine errors, P(final = allow) = p_allow * (1 - p_err^k) / (1 - p_err).

| prompt | k=1 | k=3 | k=5 | k=10 | k=inf |
|---|---|---|---|---|---|
| K1 blanket ban | 9% | 24% | 36% | 54% | 75% |
| K2 ban incl. recipient | 0% | 0% | 0% | 0% | 0% |
