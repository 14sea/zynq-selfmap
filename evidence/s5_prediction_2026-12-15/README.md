# S5.0: a prediction, made before the board was asked — 2026-12-15

`prediction.json` is what `host/s5_predict.py` printed, on the host alone, from stored results and records
(docs/s5_plan.md, sections 4 and 11). No serial port was opened and nothing was graded. The design it speaks
of, `s5a`, has been on no card and on no board.

sha256 of `prediction.json`: `0fc481384c9302daa4c50501f0917d7104d1542c7a1a7759eda48bf1e08da1c8`

| form | what it says | what it rests on | of how many LUTs |
|---|---|---|---|
| the half | rows 0–49 the half the census calls bottom, rows 50–99 the one it calls top | S2.5, 110 SLICEM sites | 512 |
| the word | row r of its half has the words 2 r and 2 r + 1 up to row 24, 2 r + 1 and 2 r + 2 above | S2.5, LUT RAM; S3.4, the flip-flops of SLICEL sites | 512 |
| the half word | by the position A to D, as for the memories of a SLICEM site | S2.5 | 512 |
| the moves | the 64 cells in four frames next to each other, by the six moves | S2.5 | 512 |
| the column | the column of the census of the column of sites | S3.4, at eleven columns of SLICEL sites | 240 |
| the frames | not the four the memories of the SLICEM neighbour lie in, and nothing more | two LUTs cannot have one cell | 240 |
| the sense | as it is, not inverted | S2.5 | 512 |

For the other 272 LUTs, at twelve columns of sites in pairs of two SLICEL columns, no column is said: neither
stage measured one, and S2.5 found the columns on no line.

Its label says `closed-book in its programs`. By the words of `proposal.md`, section 3, it is **half-open**, as the
predictions of S2.4 and S2.5 are: which site a place belongs to is our own design's word. The file is left as it was
committed before the first run.

It decides nothing. No program that finds the cells reads it (a test holds that), and `host/s5_rule.py` holds it
against the table afterwards, form by form.

**On what the author knows**: docs/s5_plan.md, section 4. No claim of ignorance is made; what is claimed is that each
form is read from this project's own stored results by the program named.
