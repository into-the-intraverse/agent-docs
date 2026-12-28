# Excerpts from the working log

Verbatim, as written during the work. […] marks a cut. The full log is private. It has no independent timestamp.

The bar for the graph (+10 points, interval above zero) is not in the log before the runs. It was named in a private conversation on 24 December, before the graph runs. This cannot be checked.

**Questions about 400 documents, before the answers**

> Primary comparison fixed BEFORE any large answer: wiki_raw - haiku, share correct, 120 questions, the spec's rule (95% one-sided bound vs -10 points). Current-plugin wiki, bm25 and grep are reported next to it.

**Main test, before the runs on the personal project**

> […] 2 repeats, sonnet. Score: mean share of must items per task ('share'), and 'solved' = all must and no mistake. Threshold for 'enough': grep share >= 0.9 x fact share.

**Main test, before the runs of the second version of the tasks**

> Ruling: v2 judge marks conditional items 'na'; share counts only applicable items (boundary_judge_v2.txt). Why: auto-met items would inflate every arm. v1 judge unchanged.

**Graph, before the graph runs**

> Ruling graph test: graph arm (files + graph tool) on ph_team + ph_new x2 = 120 runs; grep rerun on ph_team x2 = 60 (picked post hoc); on ph_new use the grep runs of tonight. Log name 'graph'.

**Cancelled decisions, before the runs**

> […] Design FIXED BEFORE RUNS: CDDA, 30 tasks (cd_age_*; sets cdda/age_data 01-15, cdda/age_engine 16-30), brief data/boundary/age-brief.md, 4 states x2 = 240 runs, log name 'age', same prompt as grep: empty (neither decision written), lost (only the cancelled one written), grep (as it is: both, no mark), marked (old one marked "outdated, replaced by"). Main questions: (1) marked-grep solved >= +10 and 90% interval above 0 -> marking old decisions is proven useful; (2) lost-empty solved interval below 0 -> an outdated record is worse than none; also report wrong[0] = "followed the cancelled decision". grep-lost = value of writing the replacement down. If an interval crosses the border: say undecided or add tasks. Code: src/race/boundary_states.py.

**Cancelled decisions, freezing**

> […] ALL 30 FROZEN -> frozen/cdda_age_v2.txt BEFORE any run. […]
