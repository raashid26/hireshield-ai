# Final adapter evaluation

This is a public summary of the final evaluation handover. The earlier live run used the final private Qwen3.5-4B LoRA adapter through the existing authenticated Gradio endpoint. This integration did not rerun live inference.

The frozen, independent 60-record challenge set contained 14 LOW, 12 MEDIUM, 14 HIGH, 10 CRITICAL, and 10 INSUFFICIENT_INFORMATION examples. Five-class scoring compares the returned risk label to the reference label. Valid abstentions count as INSUFFICIENT_INFORMATION. Schema failures are excluded from valid-response metrics and included as incorrect in the all-record accuracy.

- Strict JSON and schema validity: 59/60 (98.33%), with zero repaired outputs. There were 49 assessed results, 10 model abstentions, and one technical failure.
- Five-class exact match: 55/59 (93.22%) on valid responses, or 55/60 (91.67%) across all requests. Macro F1: 0.9302 on valid responses.
- Primary binary evaluation (HIGH or CRITICAL): 49/50 eligible cases evaluated, with 24 TP, 1 FP, 24 TN, and 0 FN. Accuracy 97.96%, precision 96.00%, recall 100.00%, F1 0.9796. Recall is conditional on the 49 evaluated cases.
- Secondary MEDIUM-or-higher prediction threshold: 24 TP, 11 FP, 14 TN, and 0 FN, with F1 0.8136.
- The report records 81/81 grounded supporting statements. Latency was 20.661 s mean, 21.102 s median, and 48.825 s maximum.

The [five-class confusion matrix](figures/challenge-set-confusion-matrix.png) covers the 59 valid responses. One MEDIUM case was rated HIGH, three CRITICAL cases were rated HIGH, and one MEDIUM case failed schema validation because it omitted `supporting_evidence`.

These results cover one small challenge set and do not establish production accuracy or broad generalization. The reserved EMSCAD benchmark was not run. The reported AutoScientist figure of 26.8% has no confirmed metric definition in the handover; the exported win-rate chart shows 73% base and 27% adapted. It is not a demonstrated improvement over the base or a classification accuracy measure.
