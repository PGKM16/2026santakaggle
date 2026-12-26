# New search methods: attempts and results

Session `claude/new-methods`, 26-28 Dec 2026. Examiner: `experiments/exam.py`, log `experiments/exam_log.jsonl`. "Over" = instructions above the bank
(0732 106, 0767 99). Reference, not an attempt: the public engine from a neutral start.

| # | method | idea | result (over the bank) | why it failed / next |
|---|---|---|---|---|
| ref | `ref_gcg` | public slow-cooling engine, 55 s | 0732 +1 +3, 0767 +1 +1 | - |
| 1 | `collapse` | anneal only shared values, private helpers computed exactly, open values allowed at a price | 40 s, 1 seed: +49 at best on 0767 | an open value gives no direction; two-step helpers are rare above 2^25; 10,000 moves per s |
