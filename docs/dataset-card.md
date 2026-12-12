# HireShield dataset card and provenance

The final AutoScientist run used the original 1,200 curated prompt–completion records, with the raw dataset ID displayed as `HireShield_Final_v1_raw_215d208ab70154a2`. The separate Adaptive Data experiment was not used for this model.

The handover records 600 examples from the cleaned EMSCAD training split and 600 synthetic or curated examples informed by Indian recruitment-scam research and official advisories. It identifies the Kaggle EMSCAD copy as CC0 and reports removing 24 training duplicates overlapping validation or test. Labels in the final training set were LOW 410, MEDIUM 276, HIGH 234, CRITICAL 175, and INSUFFICIENT_INFORMATION 105.

Completions use five fields: risk level, assessment summary, red flags, supporting evidence, and recommended actions. Evidence is grounded in the submitted text or metadata. The handover reports automated QA on all rows, individual human review of 59 rows, and archetype-level review of 250; this was not exhaustive individual human review.

The frozen 60-record challenge set was held out. The handover reports no exact overlap with the training records, pilot records, or historical EMSCAD splits. A reserved 100-record EMSCAD test sample was not evaluated. Historical English-language postings and synthetic scenarios cannot represent all real-world recruitment abuse. Raw records and review artifacts are excluded from this public repository.
