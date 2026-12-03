# Architecture decision records

One record for each decision that changed the architecture or moved the build away from the model.

| Record | Decision | Version | Stale model entities (short) |
|---|---|---|---|
| [0001](0001-acquisition-mode.md) | A2 asks the SEC and the market sources side by side (trade study D.1) | v0.24.0 | SC.1 as the as built scenario; the model was updated in Chapter 11 |
| [0002](0002-page-calls-the-service-in-process.md) | The page calls the service in the same process, and the REST API is a second way in | v0.1.0 | IF.1.1, IF.1.2 |
| [0003](0003-one-path-and-plain-words.md) | One path in everyday words is the way in, and the console pages are the evidence behind it | v0.16.0 to v0.26.0 | C.1.2, C.6.2, SS.1.2, SR.1.1.4, SS.6.2, OA.4, OA.15 |
| [0004](0004-weighted-index-as-the-main-number.md) | The main number is a weighted index of the methods, and the range is shown beside it as the spread | v0.17.0 to v0.18.1 | StR8.1, StR8.2, SR.1.4.1, SR.1.4.3, SR.1.4.5, SS.4.1, SS.4.2, IO.32, C.4.2, C.4.4 |
| [0005](0005-scored-events-move-the-main-number.md) | Events scored by the language model move the main number, within a fixed limit | v0.20.0, v0.21.0 | IF.4.2, SS.2.3, C.4.3, UC.1 action diagram |
| [0006](0006-three-outcomes-and-three-questions.md) | The answer says what the number means as three outcomes, and three questions hold the reasons | v0.23.0 | A4 decomposition, A2.1, IO.37 |
| [0007](0007-foreign-issuers.md) | Companies that file the annual report 20-F or 40-F get an answer, and figures in another currency are not converted | v0.27.0 | C.2.1, SS.2.1, IO.37 |
| [0008](0008-smaller-differences.md) | Smaller differences between the model and the build, found by the consolidated traceability | v0.14.0 and later | C.2.5, C.3.1, SS.6.1, SR.1.6.5, NFR.8, SR.1.6.3, CR.2.3.2, CR.2.4.4 |

The fallback for the market source (v0.25.0) is not a divergence: the risk assessment of Chapter 12 asked for it and the model was updated with it (R.2, CR.2.4.4).
