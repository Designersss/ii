# V2-04 | Supervised temporal relations (#72)

## Data rights and scope
MATRES original source https://github.com/qiangning/MATRES at ccac302b546401a1e55f2bd6097913083b5cd8d6. The author's README specifies six fields and main-axis verb-event start-point relations; the public author and CogComp repositories do not state a data license. TimeBank/AQUAINT/Platinum annotations have 6336/6404/837 physical rows. The underlying TempEval3 text has separate rights (TimeBank catalog https://catalog.ldc.upenn.edu/LDC2006T08). No permission for reuse of MATRES plus source texts was established. No MATRES rows or text used for training or scoring; no data or weights redistributed. Four-way MATRES BEFORE/AFTER/EQUAL/VAGUE remains NOT RUN. See https://cogcomp.github.io/MATRES/ and Ning et al., ACL 2018.

Fallback: author repository https://github.com/allenai/tracie at 3dcf3a4d3ef35f43679a054dcb7fa745e395619c, root Apache-2.0 license, original crowdsourced TRACIE IID split only; exclude the separately derived MATRES files. Paper https://aclanthology.org/2021.naacl-main.107/ (Zhou et al., NAACL 2021). No raw text in Git. TRACIE is not a four-class MATRES replacement: compare the start or end of an implicit event to an anchor; paired positive/negative before/after hypotheses give one binary label. It cannot measure EQUAL or VAGUE or prove occurrence or causality. Refusal is a margin decision, not a learned VAGUE class.

## Protocol
Hypothesis: contextual alignment and order cues improve temporal classification beyond event words alone. Pin both IID files by SHA256 in run.py. Validate every contrast pair (one positive, one negative, same context, event, boundary and anchor). Train/calibration split by normalized story, deterministic SHA256 seed; fit 465 pairs/68 stories, calibration 122/17, untouched evaluation 2124 pairs/342 stories (4248 original binary statements), disjoint normalized stories. Data counts inspected prior to freeze, test labels not used to fit or choose thresholds. Existing native C++ trainer, six epochs, fixed hashed feature cap 128, 32768 x 2 float32 weights, no pretrained model. Three heads: boundary prior, event lexical, context (unique sentence overlap, bounded relative position, temporal-marker features). Compare train-majority. Calibrate using margins 0,.1,.2,.3,.5,.75,1,1.5,2; choose greatest coverage with >=75% precision and >=20 accepted, else reject all. Context shuffle is diagnostic, not new independent data. Contrasting claims decoded from one binary classification guarantee complementary outputs by construction, not independent proof. Score exact label, macro-F1 with refused counted as FN, story exact, starts-only, coverage, precision. Paired story bootstrap 1000 draws. No tuning on test. Published paper table 1 reports 80.6% SymTime, 78.4% RoBERTa-Large, 64.1% majority: reference only (pretraining and protocol differ), not locally executed comparisons.

## Results
| Mode | Correct /2124 | Accuracy | Story exact /342 | Starts /962 |
|---|---:|---:|---:|---:|
| Majority / learned boundary prior | 1362 | 64.12% | 62 | 551 |
| Event lexical | 1324 | 62.34% | 47 | 511 |
| Context | 1418 | 66.76% | 63 | 603 |
| Context shuffled | 1270 | 59.79% | 36 | 460 |

Context adds 94 correct vs lexical (4.43 pp; 95% story bootstrap 2.55–6.21 pp), 56 vs majority (2.64 pp; no confidence interval computed for this comparison). Macro-F1 .5800 (context) vs .5282 (lexical), .3907 (majority). Calibrated context margin >=1.0: 24/32 correct in calibration; test 432 correct, 92 wrong, 1600 refused, 82.44% accepted precision at 24.67% coverage. Start-only 44 correct out of 962 overall under gate. Prior/lexical reject-all. Context dependence supported, but not robust enough for promotion; 706 incorrect when ungated. No validated multi-hop natural reasoning or full event detection. No default integration. Further focus on learned contextual grounding and direct licensed four-way supervision, then integrated independent evaluation.

## Reproduction
```sh
set -eu
D=prototype/v2/temporal-relations
# DATA=.../tracie/data/iid at pinned commit; W and TRAINER absolute paths
g++ -std=c++20 -O3 -Wall -Wextra -Werror prototype/v2/semantics/fit.cpp -o "$TRAINER"
OPENBLAS_NUM_THREADS=1 python "$D/run.py" "$DATA" "$W" "$TRAINER"
cmp "$D/results.json" "$W/results.json"
```
VPS AMD EPYC-Rome, 3 visible CPUs, GCC 15.2, Python 3.14.4, NumPy 2.5.5, OPENBLAS_NUM_THREADS=1. Each weight array 262144 B (three total 786432 B; excludes runtime); first full experiment 1.16 s elapsed, 48560 KiB reported maximum process RSS by GNU time, not summed process-tree RSS or request latency. Six authored controls and three byte-identical native weight replays, see results.json and resources.txt. No external model calls. V2-07 NOT RUN; mass education NO-GO.
