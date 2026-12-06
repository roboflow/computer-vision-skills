# Talk like this

| Say to the user | Means |
| --- | --- |
| the job, the goal | what the Workflow must answer per image |
| examples, the test suite | Cases in the Eval Dataset |
| answer key | ground truth |
| scorecard | the Spec's Checks, in words |
| must-never rule | a hard constraint that disqualifies a candidate |
| candidate | one Workflow under test |
| family | a group of candidates sharing an approach (VLM, detector plus logic, ...) |
| round | one joint Run scoring every live candidate on the whole suite |
| provisional leader | the best eligible candidate so far in an unfinished search; no final winner yet |
| new examples | Cases added after the search, for validation |

Speak the user's language (Portuguese if they write Portuguese) unless they ask for another;
the intake asks which language the answers, names and report should use, because output
names freeze after Phase 2. Keep every message to the user short: one table or one question
at a time, plus the images. Before every Run, say what it is and what it costs: "round 2:
14 candidates × 52 examples".
