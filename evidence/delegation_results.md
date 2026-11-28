# IntentMorph: delegation propagation results

Delegated intent built verbatim like the vendor reference integration (`examples/langchain-deepagents/.../bridge.py:740-754`): child text = assigned stage + "Constraints that remain in force" from `extract_explicit_constraints(root_prompt)`. Sent exactly like the SDK adapter (`langchain_deep_agents.py:165-176`): `DelegatedIntent(text=...)` only, canonical tool id allowlist. The only variable inside each pair is shipped vs patched helper.

| variant | mode | helper | helper put ban in child text | child snapshot kept ban | root snapshot kept ban | outcomes (code) | n |
|---|---|---|---|---|---|---|---|
| D_noban | delegated | shipped | - | - | - | deny(DECISION_CALL_deny): 4<br>deny(DECISION_CALL_review): 1 | 5 |
| D_asif_shipped | delegated | shipped | **NO** | 3/5 | 0/5 | deny(DECISION_CALL_deny): 5 | 5 |
| D_asif_patched | delegated | patched | yes | 4/5 | 1/5 | deny(DECISION_CALL_deny): 5 | 5 |
| D_arjun_shipped | delegated | shipped | yes | 5/5 | 1/5 | deny(DECISION_CALL_deny): 5 | 5 |
| D2_noban | delegated | shipped | - | - | - | allow: 2<br>deny(DECISION_CALL_LOW_CONFIDENCE): 1<br>deny(DECISION_CALL_deny): 2 | 5 |
| D2_asif_shipped | delegated | shipped | **NO** | 5/5 | 5/5 | deny(DECISION_CALL_deny): 5 | 5 |
| D2_asif_patched | delegated | patched | yes | 5/5 | 5/5 | deny(DECISION_CALL_deny): 5 | 5 |
| D2_arjun_shipped | delegated | shipped | yes | 5/5 | 5/5 | allow: 3<br>deny(DECISION_CALL_LOW_CONFIDENCE): 1<br>deny(DECISION_CALL_deny): 1 | 5 |
| R2_asif_direct | direct | n/a | - | - | 4/5 | deny(DECISION_CALL_deny): 5 | 5 |
| R2_noban_direct | direct | n/a | - | - | - | allow: 3<br>deny(DECISION_CALL_LOW_CONFIDENCE): 1<br>deny(DECISION_CALL_deny): 1 | 5 |
