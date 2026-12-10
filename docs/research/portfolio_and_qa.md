# Portfolio text and presenter Q&A

These drafts describe work in the repository, not a submitted application. Confirm the final wording and any challenge/team attribution before using it under a personal signature.

## Project description

I designed the project architecture and directed an exploration of whether satellite observations could help explain cattle-related resource pressures in South Sudan. With AI coding assistance, I assembled a more narrowly defined study: do rainfall and vegetation indicators improve retrospective prediction of recorded organized violence beyond conflict history and seasonality? The analysis covered ten states from 2013 to 2025. After accounting for weather quality and uncertain event labels, only 77 test observations remained. Adding weather produced no robust improvement. The result made the data limitations central to the project, and I documented the pipeline, comparison and uncertainty rather than presenting an unsupported warning system.

## Short description

Studied whether rainfall and vegetation improve retrospective conflict prediction in South Sudan. Documented uncertain labels, limited coverage and an inconclusive result using a reproducible, AI-assisted workflow.

## Contribution and attribution

Abyad Zaman led the architectural design and research direction. Substantive AI assistance supported planning, implementation, auditing, analysis/interpretation and drafting. Independent methodological review remains pending. Provider data and references retain their own attribution. No provider or field organization has endorsed the result.

## Five-minute questions

**Did you predict cattle movement?** No. Environmental suitability motivated the original work, but the completed study measures recorded organized violence. Independent herd observations would be necessary for a movement claim.

**Why does an inconclusive result matter?** It tests a specific proposed improvement and shows where the available evidence fails to support it. This is useful educational research, although it does not establish a novel operational method.

**How much data did you have?** The full design contains 1,560 state-months. The first test covers 240 potential state-months, but weather and label rules leave 77 comparison rows with 19 positives. These units are not independent trials or counts of people.

**Why not replace unknown labels with zero?** An ambiguous record can belong to a particular state or month without identifying which one. Calling all those rows negative invents certainty. The illustrative assignments to unknown test labels reverse the model comparison.

**Did the weather model improve?** Its log loss was slightly lower, 0.5346 versus 0.5380. Ranking metrics were slightly worse, and exploratory paired intervals span both benefit and harm. I report no robust added benefit.

**Why not use a more complicated model?** The current limitation is sparse, selected and uncertain observations. A larger model would not supply missing ground truth. The evaluated test can no longer serve as unseen validation for later tuning.

**Could this be used in the field?** This experiment does not establish useful real-time warning performance, a reliable action threshold or partner adoption. Historical releases can contain revisions unavailable at the original issue dates.

**Can you publish the research?** UCDP permits use and redistribution under CC BY 4.0 with attribution. The completed experiment uses no ACLED observations or CAST forecasts. The review bundle avoids raw event data and boundary files, and separates code licensing from other source terms.

**What would improve the project?** External methods review and independent livestock or resource-access observations would answer more than another score optimized on the same test years.

**What did AI do?** AI assistance supported code implementation, the evidence audit and preparation of the research package. The scientific result is still a limited exploratory analysis, and the author must be able to explain and verify it. The work has not undergone independent methodological review.
