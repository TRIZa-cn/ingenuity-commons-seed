# 150-Edge Blind Gold Validation: Aggregate Results & Anti-Leak Seal Policy

- **Publicly released now (zero answer-key leakage)**:
  - `p1_gold_150_blind.csv` (150 blinded items with extracted passages, no scores or labels)
  - `prereg_manifest_150.json` (pre-registration specification)
  - `FULL150_DUAL_BLIND_GOLD_RESULTS_20261226.json` (aggregate cohort metrics, confusion matrices, ROC-AUC, Cohen's kappa, Gwet's AC1, and SHA-256 commitments)
  - `../analyze_full150_dual_blind_gold.py` & `../score_p1_blind_gold.py` (deterministic scoring scripts)
- **Temporarily sealed by SHA-256 until external non-author blind rating completes**:
  - `sealed_parser_key_DO_NOT_OPEN.json`: SHA-256 `c7b62f9df5424291d9ec75db3cdd3829b5329a724af151dc48b720e2d8183041`
  - `p1_gold_150_annotator_A_FINAL_20261226.json`: SHA-256 `8ca5515431d01423f3d13139aec2c6a9b40537aafd39db483597ace9dbf1815b`
  - `p1_gold_150_annotator_B.json`: SHA-256 `8fb4160e8c897184cb35cb5ab724e38aa54383007e43887cfbd9bcaf26311591`

Why sealed? Independent external non-author scholars are actively annotating this 150-edge benchmark via the unlinked anonymous workbench (`docs/cish-gold150-external-blind.html`). Publishing item-level parser keys or co-author answers before external rating finishes would risk answer-key leakage. Upon completion of the external panel, all item-level files and anonymized `Ext_Annotator_1..N` responses will be unsealed verbatim and verified against the SHA-256 commitments above.
