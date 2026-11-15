# Critique: full scan, cascade and search agent for find-all queries (design v4, closing check)

- **Date:** 2026-11-14
- **Reviewed:** `docs/design/2026-11-14-scan-vs-agent-find-all.md`, version v4 (draft, awaiting approval). No code and no results exist.
- **Round:** 4 (previous: [round 3](2026-11-14-scan-vs-agent-find-all-r3.md); earlier: [round 2](2026-11-14-scan-vs-agent-find-all-r2.md), [round 1](2026-11-14-scan-vs-agent-find-all-r1.md))
- **Scope of this round:** confirm that the round 3 items are closed and that the v4 edits broke nothing. No web research was needed; nothing below rests on a new outside fact. Not used as evidence: the midterm report beyond lines 1-33, any earlier experiment, result or code.

## Verdict

**Sound.** All ten round 3 findings and R3-Q1 are resolved in substance; R3-Q2 (the course deadline) stays with the user and is not a finding. Every claim cell in C1 to C7 has its runs in the plan, the must-run total, the lone-run hours and the stock-agent memory figure reproduce from the table rows and the stated step costs, and no contradiction was found between the terms list, section 1, sections 4.2, 5, 6, 7, 9 and the decision tables that would change a registered result.

One minor item remains, introduced by the v4 edit for R3-7: the new "no worse" status can overlap with "refuted" and the text does not say which label a cell then gets (R4-1). It is a one-phrase edit to section 1 and does not need another critique round. Everything else is optional polish.

Counts: 0 blocking, 0 major, 1 minor, 0 questions (the deadline remains open with the user).

## Resolution of round 3 findings

| Finding | Status | Where addressed in v4, and what remains |
|---|---|---|
| R3-1 | resolved | Terms list (padded closed loop, seeds of a query not adjacent, fillers and first 60 s discarded, development runs in the same loop); 4.2 (split over all runs in flight, fillers' share discarded). Development costs are now measured and attributed, which is better than the "modelled" round 3 asked for. Polish item P1 below |
| R3-2 | resolved | F11: reasoning kept between compactions as the template renders a tool loop, dropped at compaction, field passed back under the template's name; evidence line corrected. Peak prompt still 24K + 8K + 8.2K = 40.2K against 43.9K per slot, because kept reasoning counts toward C_max. F9, K7 and section 10 agree |
| R3-3 | resolved | Lone runs at 1K, 10K and 100K in both modes (section 1, 4.2, F17, E6); every lone cell of C2 and C3 now has measured queries for the fallback; a fallback is stated for workload totals; the minimum viable study's sentence is corrected and its 10K lone cells are labelled model-only |
| R3-4 | resolved | Section 6 and P4: under the no-reuse branch C1's F1 cell runs on half A (n = 50, exact), half B is a bracket, the emulation check runs on half A. Polish item P3 below |
| R3-5 | resolved | C1 and section 5: the F1 cell uses the agent operating point (mode and stop point) with the best development macro F1; B3 and section 6: a 10K audit frame of 225 documents, and the withdrawal rule is computed there. 75 x 3 + 50 + 50 + 75 = 400 |
| R3-6 | resolved | E5s and section 6: tau_F1(100K) chosen on the pooled-tail form; 100K cells also shown at the plug-in threshold |
| R3-7 | resolved, with one residue | Section 1: "no worse" status with a 0.10 margin, summaries as counts by status; section 7 and section 10 use it. Residue: R4-1 |
| R3-8 | resolved | F6: k = min(k, floor(8,000 / L_cap)) in mode (a), coinciding cells dropped, tool result states the count. The rule is unambiguous; its worked example is not (polish item P2) |
| R3-9 | resolved | Section 9: S2 is in E5 (25 to 37); the sweep's mode is stated (thinking off); E6 and the minimum viable study are quoted for both modes measured; contingency reordered to S2, then the 300 and 3K sizes, then a lower step cap for every arm; "Seeds are not cut" now agrees with the never-cut list |
| R3-10 | resolved | K7: stops at its own final message, 90 turns or a 200K-token prompt, reasoning as the template renders it, padded loop of 12 slots, compared with the main agent at self-stop and at harness end |
| R3-Q1 | resolved | C2: direction rule frozen now, applied once on development data after E1 and P7 and logged; section 7 and P7 point to it. Section 5 adds the acceptance rule for prompt revisions that round 3 listed as never made |
| R3-Q2 | open, needs the user | Section 9 and the change log state it. Not resolvable in the document and not counted |

## Findings

### R4-1. A C3 cell can be both "refuted" and "no worse", and the rule does not say which it is counted as - Minor

- **Concerns:** section 1, decision rule, quoted: "a cell that is not supported is **no worse** if the 95% bootstrap interval of S1 minus S3 lies wholly above -0.10"; "summarised as counts by status".
- **Problem:** "Not supported" covers both "not shown" and "refuted". A cell in which S3 is significantly ahead by a small amount satisfies both definitions. That is not a remote case: it needs a small per-query spread, which is what the design predicts for the thinking-off self-stop cells, where S1 judges about the same documents the agent read. Two implementers would put such a cell in different rows of C3's count.
- **Evidence:** recomputation: true difference -0.05 with per-query SD 0.15 and n = 100 gives z = -3.3 (rejects against the claim) and an interval of (-0.079, -0.021), wholly above -0.10. At SD 0.3 the overlap cannot occur (a significant deficit puts the lower bound below -0.10).
- **Threatens:** the reported status of up to a few of C3's 16 cells, and the reading of C3's summary; no measured number.
- **Resolve by:** in section 1 replace "a cell that is not supported is **no worse** if" with "a cell that is not shown (neither supported nor refuted) is **no worse** if", and add "a refuted cell stays refuted, with its interval reported". No run or number changes; no re-review needed.

## Optional polish

None of these needs a design change before approval; an implementer can settle each and log it in section 11.

- **P1 (4.2, terms).** Say that tokens a registered run processes during the discarded first 60 seconds stay in the split's proportions, that is, they are priced at the steady rate. The literal text already reads this way and the dilution is under 1% for a 300-run queue (60 s of about 6,300 s) and about 3 to 6% for 100-run and development queues. The other reading (those tokens cost nothing) would remove roughly one step from the self-stop cost of the first 64 runs, so a clause is worth having.
- **P2 (F6, section 9).** The example "At a 650-token document the largest cell is 12 documents" follows floor(8,000 / L_d), not the rule in the Choice column. Under the rule the cells are 5, 10, 15 at L_cap = 512; 5, 7, 7 at 1024; 3, 3, 3 at 2048. If L_cap = 1024 the default cell is k = 7, so section 9's 6,500 new tokens per step is an upper planning value; P7's first cell replaces it anyway. G3, section 5 and P7 could say "up to 6 cells".
- **P3 (E5s, section 6).** E5s says tau_F1 is "exact for N <= 10K"; under the no-reuse branch the development base is 5K, so tau_F1(10K) is estimated. Say that any N above the development base uses the pooled-tail form.
- **P4 (J5, L2).** J5's "25 tests" holds under the planning rates; the frozen C2 rule can give 4 to 8 tests for C2. Say the family size is fixed with the directions. L2 lists three statuses and could add "no worse". Whether "no worse" also applies to the secondary F1 family is unstated (it should not, the margin was set for recall).
- **P5 (section 5).** "A prompt revision is kept only if it raises that same development recall": the prompt is shared by both modes, so name the reading (for example the mean over the two modes on the default cell).
- **P6 (section 9).** Filler runs are not itemised: about 32 run-equivalents per 64-slot loop, about 2.4 to 3.1 GPU-hours over E5's S3 loops, and roughly as many filler as registered runs in each 47-query P7 loop. Fold it in when section 9 is recomputed from P7's first cell. "The upper end is the case where thinking on is the better mode" is only part of the upper end (the P4 branch and S2's live judging are the rest).
- **P7 (B3, 4.2, section 7).** B3 still opens with "Frame: ... at N = 100K" before describing two frames, and does not name the threshold that defines the 75 gold documents "the judge rejects"; 4.2's C1 bullet mentions only harness end although the F1 cell may use self-stop; the stock-agent prediction does not say which of its two comparisons it is about.
- **P8 (carried from round 3's tables, not reopened).** S2's stall rule without a mark tool; F10 and P9 word the raise criterion differently; the 1.9 and 1.1 factors for C3 at the last mark with thinking off recompute as 1.70 and 0.97 from the step table.
- **Note on the frozen C2 rule.** Delta(1K) turns negative at about 0.6 to 0.9 x C_S0(1K) under the design's predicted recalls, below the rule's cut at C_S0(1K). A cell whose development cost lands in that gap would be registered with the sign more likely to fail. That risk is the author's and biases nothing; it is mentioned so a "refuted" there is read correctly.

## Recomputed numbers

| Quantity | Stated | Recomputed | From | Match |
|---|---|---|---|---|
| Must-run total | about 80 to 108 | 80 to 108 | 14+9+12+25+2+0+7+7+4+0 and 20+9+20+37+4+0+7+7+4+0 | yes |
| Should; stretch | 19; 12 | 19; 12 | 4+4+3+8; E10b | yes |
| E5 split | 25 to 37 = (21 to 25) + (4 to 12) | 25 to 37; S3 alone 19.8 (thinking off better) or 23.4 (on) before the stock agent | 30 x 0.69 s and 40 x 1.17 s per run | yes |
| Step costs | 1.2, 0.7, 7.6, 1.2 s (17, 10, 107, 17 decisions) | 1.21, 0.69, 7.61, 1.17 s (17.0, 9.7, 107.2, 16.5) | 0.65 s prefill + 70 or 870 tokens at 8 or 0.6 ms | yes |
| E6 lone runs | about 0.6 (off) and 5 (on) | 0.60 and 5.07 | 20 queries x 3 sizes x 30 or 40 steps | yes |
| E6 total | 7 | about 7.5 to 7.8 | lone 5.7 plus the thinking-off sweep on two hosts (assumed decode rates between the lone and 64-slot values) | close |
| Lone runs in the minimum study | about 4 | 3.79 | 20 x 2 sizes x (30 x 1.21 + 40 x 7.61) s | yes |
| Minimum viable study | about 62 to 74 | about 60 to 76 | sum of its lines, stock agent at the 1.2 to 1.6 implied by E5 | close |
| S3 if runs reach the cap | about 70 | 69.9 | 900 runs x 150 steps x (0.69 + 1.17) s | yes |
| Stock agent memory | 200K x 12 slots fits 2.8M tokens | 2.40M; 2.53M with one more step and a full reply | K7, 4.3 | yes |
| Stock agent limits | 90 turns or a 200K-token prompt | the 200K limit binds first, at about turn 76 (thinking off) or 58 (on) | 5 x 512 tokens per step plus the reply | consistent |
| Peak prompt with reasoning kept | about 40K | 40.2K against 43.9K per slot | F11 | yes |
| Audit sample | 400 | 400 | B3 strata | yes |
| Primary family | 25 | 2 + 5 + 16 + 2 = 25 under the planning rates | J5, C2 rule | yes (see P4) |
| Section 7, C2 costs | 17 to 51; 10 to 30; 1,100 to 2,700; 170 to 420 decisions | 17 to 51; 10 to 29; 1,072 to 2,680; 165 to 413 | step table x 1 to 3 or 10 to 25 steps | yes |
| k grid under F6's rule | "12 documents" at a 650-token document | 15 / 7 / 3 documents at L_cap 512 / 1024 / 2048 | floor(8,000 / L_cap) | example only (P2) |
| Filler overhead | not stated | about 2.4 to 3.1 GPU-hours in E5's S3 loops | about 32 run-equivalents per loop | - (P6) |

## Holds up

- The v4 edits are confined to what round 3 asked for and agree with each other across the terms list, section 1, 4.2, 5, 6, 7, 9, F6, F11, F17, K7, B3, E5s and P4. No leftover of the "least favourable cell" rule, of discarded reasoning, or of the third-seed drop was found.
- The frozen direction rule is mechanical, uses only development data (attributed workload costs from the padded P7 loops, lone costs modelled with E1's rates), and reproduces the five registered tests under the planning rates.
- Every claim cell has its runs: C2 and C3 lone cells are now all covered by measured queries for the fallback.

## Resolution (filled in on the next round, if there is one)

| Finding | Status | Where addressed |
|---|---|---|
| R4-1 | | |
