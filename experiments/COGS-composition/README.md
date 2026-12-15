# COGS-composition — primitive acquisition and nominal PP composition (R09/R10)

Base 6113cb33cd85e24f8180edc9741f913ce3ffd438, #44/#49. Hypothesis: isolated lexical primitives and bounded recursive nominal modification improve generalization beyond whole-sentence templates. Published references: [COGS](https://aclanthology.org/2020.emnlp-main.731/), [Compositional generalization with a broad-coverage semantic parser](https://aclanthology.org/2022.starsem-1.4/), [SLOG](https://aclanthology.org/2023.emnlp-main.194/), [ReCOGS](https://aclanthology.org/2023.tacl-1.96/). Not reproductions of these parsers or their official evaluations.

## Method and limits
Pinned COGS commit 165a7b669eade971fa47bf568a2e51925360fed8; all four file blobs verified. Reuse unchanged COGS-pilot/pilot.py (frozen SHA256). Training and induction only on train, 24155 rows. Previous public dev/test/gen results known before this follow-up, so repeat evaluation is comparative, not untouched independent validation. Train LF alignment and full templates reused, and 143 isolated primitive rows yield 63 new bindings (731 total surface-role keys). Primitive extraction uses hand-coded LF grammar for nouns, names and verb lemmas; no learned morphology or learned verb-valence disambiguation. 1416 patterns/1431 LF variants. Nominal modification induction observes right-branching adjacent head/preposition/determiner/noun in train LF; learned preposition types beside/on/in (1861/1795/1839 observations), determiner flags a/the. Hand-designed algorithm for nested chains: strip nominal modifiers, parse reduced sentence with expanded template mechanism, remap variable positions, reconstruct LF atoms in stable index order. Fallback only for uncovered templates; ambiguous templates still refused. This is a restricted grammar and attachment prior, not fully learned syntax. No CP recursion, no knowledge-store grounding. State includes base and expanded lexicon (duplicate bindings), templates and rules; runtime tries rebuilt. Input limit 128 tokens on composition fallback. Unknown and ambiguity refusal is not a guarantee of correct semantics.

## Evaluation
Strict string LF match by unchanged local scorer; refusal counts against exact/total. Predictor process receives text only; scorer receives LF and category separately. All splits evaluated, no tuning after the run. Deterministic, no seed. Baseline figures from COGS-pilot recorded results, not rerun without reason; primitive-only ablation and composition are newly measured. Four controls: primitive transfer, subject PP, recursive PP, unknown noun. py_compile PASS.

| Mode | Dev exact/wrong/refused | Test exact/wrong/refused | Gen exact/wrong/refused |
|---|---|---|---|
| Prior templates |2599/2/399|2603/2/395|8958/57/11985|
| Primitive expanded |2599/2/399|2603/2/395|13211/58/7731|
| Nominal composition |2654/2/344|2659/2/339|15383/58/5559|

Totals dev/test 3000 each, gen 21000; gen exact 73.2524% vs 42.6571%, +6425 exact. 15441 answered, 99.6244% exact among answered, not general reliability. Primitive expansion adds 4253 exact and one error; composition adds 2172 exact with no additional errors in this measured run. Structural categories: subject PP 756/1000; PP recursion 968/1000; CP recursion 0/1000. All 21 breakdowns recorded. Three verb-role shift categories still 24/6/6 exact and 13/21/21 wrong, 55 of 58 total wrong. Public benchmark follow-up, no independent natural corpus, official scorer/strong parsers/LLMs NOT RUN. SLOG/ReCOGS not evaluated.

## Resources
VPS Python 3.14.4, x86_64 AMD EPYC-Rome. State 456533 B vs previous 437917 B (+18616 B, ~4.25%); serialized model only, not full II or RSS. Fit including prior model and memo construction 1000304801 ns, 49676 KiB peak RSS. Test composition batch 49523317 ns/3000, 21952 KiB peak RSS; gen 498472404 ns/21000, 32144 KiB peak RSS. Batch timing excludes loading/writing, no service latency, cold/concurrent or energy measurement. Prior and new timings are separate single runs, not controlled latency comparison.

## Reproduction
From II root: bash experiments/COGS-composition/run.sh /path/to/COGS (pinned commit, no checkout required). Python 3, GNU time and git. Source SHA256 checked; no corpus redistribution. Temporary state and predictions removed. Compare counts, not times.

## Decision
GO bounded follow-up: CP recursion and verb-role disambiguation, fresh controlled tests and truly independent evaluation before broader claims. Current output remains formal LF, not verified world knowledge. Integration with temporal memory/reasoning still open, mass education NO-GO. No change of architectural direction or new roadmap stage number.
