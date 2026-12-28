# Tables recomputed from the raw scores

Written by `python verify.py`. Do not edit by hand. Square brackets hold the 90% interval, in points.

## 0. Integrity

| Task set | hash matches | closed, cannot be checked |
|---|---|---|
| cdda_age_v2 | 30 | 0 |
| cdda_balance | 30 | 0 |
| cdda_balance_v2 | 30 | 0 |
| cdda_engine | 29 | 0 |
| cdda_engine_v2 | 29 | 0 |
| cdda_fresh_v2 | 30 | 0 |
| personal_main | 0 | 30 |
| personal_main_v2 | 0 | 30 |
| posthog_all | 30 | 0 |
| posthog_all_v2 | 30 | 0 |
| posthog_fresh_v2 | 30 | 0 |
| posthog_team | 30 | 0 |
| posthog_team_v2 | 30 | 0 |


## 1. Main test: fully solved, %

| Set | tasks | code only | search | facts handed over | search − code | search − facts | search − 0.9 × facts |
|---|---|---|---|---|---|---|---|
| **All** | 149 | 40.3 | 78.9 | 87.9 | +38.6 [+31.9..+45.3] | -9.1 [-14.1..-4.4] | -0.3 [-5.1..+4.4] |
| **All without the personal project** | 119 | 42.4 | 78.6 | 87.4 | +36.1 [+28.6..+43.7] | -8.8 [-14.3..-3.4] | -0.1 [-5.6..+5.1] |
| Personal project | 30 | 31.7 | 80.0 | 90.0 | +48.3 [+33.3..+61.7] | -10.0 [-21.7..+0.0] | -1.0 [-11.8..+8.8] |
| Cataclysm: DDA | 59 | 43.2 | 82.2 | 89.8 | +39.0 [+27.1..+50.0] | -7.6 [-15.3..+0.0] | +1.4 [-6.2..+8.6] |
| PostHog, whole company | 30 | 36.7 | 81.7 | 86.7 | +45.0 [+30.0..+60.0] | -5.0 [-18.3..+8.3] | +3.7 [-9.5..+16.0] |
| PostHog, one team | 30 | 46.7 | 68.3 | 83.3 | +21.7 [+10.0..+35.0] | -15.0 [-23.3..-6.7] | -6.7 [-15.7..+1.8] |


## 2. Main test: share of requirements met, %

| Set | tasks | code only | search | facts handed over | search − facts | search − 0.9 × facts |
|---|---|---|---|---|---|---|
| **All** | 149 | 73.0 | 93.1 | 96.9 | -3.8 [-6.0..-1.7] | +5.9 [+3.7..+7.9] |
| **All without the personal project** | 119 | 72.9 | 92.6 | 96.9 | -4.3 [-7.0..-1.9] | +5.3 [+2.7..+7.8] |
| Personal project | 30 | 73.3 | 95.2 | 96.8 | -1.6 [-4.8..+1.6] | +8.1 [+5.0..+11.1] |
| Cataclysm: DDA | 59 | 70.3 | 92.4 | 97.7 | -5.3 [-9.2..-1.5] | +4.5 [+0.5..+8.2] |
| PostHog, whole company | 30 | 75.1 | 92.9 | 95.6 | -2.7 [-9.1..+2.9] | +6.9 [+0.6..+12.3] |
| PostHog, one team | 30 | 76.0 | 92.6 | 96.8 | -4.2 [-7.6..-1.5] | +5.5 [+2.1..+8.2] |


## 3. By kind of task: fully solved, %

| Kind | tasks | code only | search | facts handed over | search − code |
|---|---|---|---|---|---|
| past_decision | 30 | 6.7 | 75.0 | 81.7 | +68.3 [+55.0..+81.7] |
| why | 20 | 45.0 | 92.5 | 90.0 | +47.5 [+30.0..+65.0] |
| impact | 49 | 48.0 | 80.6 | 87.8 | +32.7 [+21.4..+43.9] |
| rule | 30 | 58.3 | 78.3 | 91.7 | +20.0 [+6.7..+35.0] |
| cross_team | 20 | 40.0 | 67.5 | 90.0 | +27.5 [+10.0..+45.0] |


## 4. Price of one run

| Setup | runs | $ at list prices, mean | tool calls, median | context peak, median |
|---|---|---|---|---|
| none | 297 | 0.361 | 24 | 55057 |
| grep | 298 | 0.504 | 30.0 | 81068 |
| fact | 298 | 0.447 | 24.5 | 68482 |


## 5. The wiki in the personal project

|  | with wiki | without wiki | difference |
|---|---|---|---|
| fully solved | 80.0 | 78.3 | +1.7 [-8.3..+11.7] |
| share of requirements | 95.2 | 94.0 | +1.2 [-1.9..+4.4] |


## 6. Why tasks with search were not fully solved

298 runs with search, 63 not fully solved. An Opus review named the causes; this is not a measurement.

| Cause | runs | personal project | Cataclysm: DDA | PostHog | cross-team, of all |
|---|---|---|---|---|---|
| read the right thing but did not apply or mention it | 25 | 8 | 6 | 11 | 4 |
| the test itself: disputable requirement, judge's error, model refusal | 23 | 0 | 7 | 16 | 6 |
| search: did not look, did not find, or found only part | 13 | 4 | 7 | 2 | 2 |
| unclear | 2 | 0 | 1 | 1 | 1 |


## 7. Fresh tasks: remedies for "read but not applied"

| Project | setup | solved, % | minus search | $ | tool calls |
|---|---|---|---|---|---|
| Cataclysm: DDA | fact | 95.0 | +3.3 [-6.7..+13.3] | 0.282 | 19.0 |
| Cataclysm: DDA | grep | 91.7 |  | 0.362 | 24.0 |
| Cataclysm: DDA | rules | 90.0 | -1.7 [-8.3..+5.0] | 0.404 | 29.5 |
| Cataclysm: DDA | check | 91.7 | +0.0 [-5.0..+5.0] | 0.431 | 28.5 |
| PostHog, one team | fact | 90.0 | +3.3 [-3.3..+10.0] | 0.603 | 29.0 |
| PostHog, one team | grep | 86.7 |  | 0.577 | 36.5 |
| PostHog, one team | rules | 88.3 | +1.7 [-6.7..+10.0] | 0.632 | 31.5 |
| PostHog, one team | check | 88.3 | +1.7 [-3.3..+6.7] | 0.715 | 33.0 |
| PostHog, one team | slice | 88.3 | +1.7 [+0.0..+5.0] | 0.571 | 26.0 |


## 8. Graph

| Tasks | number | search | search and graph | difference |
|---|---|---|---|---|
| All | 60 | 79.2 | 80.8 | +1.7 [-3.3..+6.7] |
| Hard (ph_team) | 30 | 71.7 | 68.3 | -3.3 [-11.7..+5.0] |
| New (ph_new) | 30 | 86.7 | 93.3 | +6.7 [+1.7..+11.7] |
| Cross-team, singled out after the runs | 9 | 66.7 | 77.8 | +11.1 [+0.0..+22.2] |

120 runs with the graph; number of runs that called each graph tool: {'get': 111, 'neighbors': 17, 'search': 120}. Price per task: graph $0.636, search $0.612. Build: 352 steps, $179, 12.2 agent hours; nodes 11298, edges 22761.

## 9. Cancelled decisions

| State of the base | solved, % | repeated the cancelled decision, % | share of requirements, % | $ | tool calls |
|---|---|---|---|---|---|
| empty | 56.7 | 31.7 | 71.9 | 0.326 | 24.0 |
| lost | 50.0 | 46.7 | 69.0 | 0.317 | 24.0 |
| grep | 90.0 | 1.7 | 94.2 | 0.222 | 17.0 |
| marked | 90.0 | 0.0 | 95.7 | 0.205 | 14.5 |

| Comparison | solved | repeated the cancelled decision |
|---|---|---|
| marked − grep | +0.0 [-8.3..+8.3] | -1.7 [-5.0..+0.0] |
| grep − lost | +40.0 [+25.0..+55.0] | -45.0 [-60.0..-31.7] |
| lost − empty | -6.7 [-16.7..+3.3] | +15.0 [+3.3..+26.7] |

| Does the code show the decision | tasks | empty | lost | grep | marked |
|---|---|---|---|---|---|
| yes | 13 | 80.8 | 84.6 | 92.3 | 88.5 |
| partly | 15 | 36.7 | 26.7 | 93.3 | 90.0 |
| no | 2 | 50.0 | 0.0 | 50.0 | 100.0 |

Blind check of the judge: the verdict "solved" matched in 40 of 40.

## 10. The same tasks with the first, more precise wording: fully solved, %

| Project | tasks | code only | without wiki | search | facts handed over |
|---|---|---|---|---|---|
| personal | 30 | 23.3 | 71.7 | 80.0 | 91.7 |
| cdda | 59 | 39.8 | – | 81.4 | 86.4 |


## 11. Questions about company documents (EnterpriseRAG-Bench)

**100 documents, 40 questions**

| Setup | correct, % | completeness, % | minus grep | $ per question |
|---|---|---|---|---|
| haiku | 97.5 | 93 | +2.5 [+0.0..+7.5] | 0.089 |
| grep | 95.0 | 93 |  | 0.054 |
| bm25 | 97.5 | 92 | +2.5 [+0.0..+7.5] | 0.151 |
| wiki_raw | 92.5 | 92 | -2.5 [-10.0..+5.0] | 0.056 |
| wiki | 65.0 | 65 | -30.0 [-42.5..-17.5] | 0.042 |

Wiki with sources minus haiku.rag: -5.0 [-10.0..+0.0]. The lower end of the 90% interval is the one-sided 95% bound.

**400 documents, 120 questions**

| Setup | correct, % | completeness, % | minus grep | $ per question |
|---|---|---|---|---|
| haiku | 98.3 | 94 | +0.8 [+0.0..+2.5] | 0.106 |
| grep | 97.5 | 94 |  | 0.072 |
| bm25 | 97.5 | 95 | +0.0 [-1.7..+1.7] | 0.151 |
| graph | 97.5 | 92 | +0.0 [-2.5..+2.5] | 0.075 |
| wiki_raw | 93.3 | 89 | -4.2 [-7.5..-0.8] | 0.070 |
| wiki | 72.5 | 71 | -25.0 [-31.7..-18.3] | 0.058 |

Wiki with sources minus haiku.rag: -5.0 [-9.2..-1.7]. The lower end of the 90% interval is the one-sided 95% bound.


## 12. Game documentation (Space Station 14)

| Questions | total | correct | all facts named | $ per question |
|---|---|---|---|---|
| grep | 36 | 34 | 27 | 0.089 |
| wiki | 36 | 33 | 25 | 0.083 |

| Working on code | rules followed, % | minus the one-line setup |
|---|---|---|
| no documentation | 44.3 | -52.6 [-70.8..-34.4] |
| documentation present, not mentioned | 62.0 | -34.9 [-53.1..-17.7] |
| the same plus one line about it | 96.9 |  |
| the rule stated in the request | 93.8 | -3.1 [-9.4..+0.0] |
| wiki plus one line about it | 93.8 | -3.1 [-15.6..+6.2] |
| search, a third of the window filled | 100.0 | +3.1 [+0.0..+9.4] |
| search, right after compaction | 100.0 | +3.1 [+0.0..+9.4] |
| wiki, a third of the window filled | 93.8 | -3.1 [-15.6..+6.2] |
| wiki, right after compaction | 92.7 | -4.2 [-16.7..+6.2] |


## 13. Is every run scored

| Series | runs | scored | no score | no run |
|---|---|---|---|---|
| personal v2 | 240 | 240 | none | none |
| cdda v2 | 353 | 353 | none | cd_bal_07 none 1 |
| posthog v2 | 360 | 360 | none | none |
| cdda fresh | 240 | 240 | none | none |
| posthog fresh | 300 | 300 | none | none |
| posthog graph | 180 | 180 | none | none |
| cdda age | 240 | 240 | none | none |
| personal v1 | 240 | 240 | none | none |
| cdda v1 | 354 | 352 | cd_bal_07 fact 0, cd_bal_07 none 0 | none |
| erb short | 200 | 200 | none | none |
| erb large | 720 | 720 | none | none |
| ss14 questions | 72 | 72 | none | none |
| ss14 pilot | 200 | 200 | none | none |
| ss14 long | 160 | 160 | none | none |

For the personal project only scores are here, so a missing score would look like a missing run.

## 14. Public tasks, two breakdowns made after the results

**Does the task need documents.** The field `needs_docs` in the task files, set by a model. Fully solved, %; the last column is about the share of requirements.

| Needs documents | tasks | code only | search | facts handed over | search − facts | share: search − 0.9 × facts |
|---|---|---|---|---|---|---|
| yes | 63 | 32.5 | 71.4 | 86.5 | -15.1 [-23.0..-7.1] | +2.8 [-1.2..+6.4] |
| no | 56 | 53.6 | 86.6 | 88.4 | -1.8 [-8.9..+5.4] | +8.2 [+5.0..+11.1] |

In 96 of the 119 tasks at least one requirement has its source in the documentation or the history, 36 of them not marked `needs_docs`.

**Without the requirements that rest on records the code-only setup does not have.** All 119 tasks stay; only the requirements in `data/boundary/requirements_need_records.json` are left out. A model picked them by reading the tasks; the code-only setup met none of them in any run. Fully solved, %.

| Left out | requirements | code only | search | facts handed over | search − code |
|---|---|---|---|---|---|
| none, as in table 1 | 0 | 42.4 | 78.6 | 87.4 | +36.1 [+28.6..+43.7] |
| edit a removed document | 14 | 47.9 | 78.6 | 87.4 | +30.7 [+23.5..+37.8] |
| cite history | 22 | 46.2 | 78.6 | 88.7 | +32.4 [+25.2..+39.9] |
| both | 36 | 51.7 | 78.6 | 88.7 | +26.9 [+19.7..+34.0] |
| both, 39 impact tasks only |  | 71.8 | 84.6 | 88.5 | +12.8 [+2.6..+23.1] |

