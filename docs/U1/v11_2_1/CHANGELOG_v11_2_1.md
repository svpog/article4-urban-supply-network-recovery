# U1 v11.2.1 Changelog

## 2026-12-13 — v11.2.1 (statistical and documentation patch)

### Що виправлено
- **Критичний напрям інтерпретації CVaR**: вище J = КРАЩЕ. Відкликано всі «L3 best-in-tail» твердження.
- **Первинна процедура бутстрепу**: використано `src/analysis/u1_analysis.py::cell_seed` з суфіксом `bootstrap_v1_1`.
- **Γ₅ N=80 T=100 CI** під первинним seed: [−4.33e-5, +0.002] — НЕ значиме (v11.2 помилково показувала significant).
- **tau_95/L_T медіани C1/C3-greedy**: оновлено; відкликано твердження «підтвердження v11.1 correction note».
- 11 документальних виправлень (TZ §7).

### Що НЕ змінено
- Raw дані 3200 рядків (`raw_results.csv` SHA сталий).
- Q-траєкторії 1600 коригувальних (jsonl+parquet+csv.gz SHA сталі).
- Числові CVaR, Δ, Γ точкові оцінки (лише їх ІНТЕРПРЕТАЦІЯ була неправильною; значення самі коректні).
- Scenario Identity Audit 15/15 (переноситься з v11.2).
- Код frozen core modules.
- Primary U1 CSV у results/raw/article4/U1/.

### Нові файли v11.2.1
- 11 оновлених таблиць у `U1_correction_v11_2_1/aggregated/`.
- 24 оновлені рисунки у `U1_correction_v11_2_1/figures/`.
- `scripts/run_statistical_analysis_v11_2_1.py` — standalone runner.
- `scripts/verify_reproduction.sh` — автоматичний verifier.
- `scripts/generate_figures_v11_2_1.py`.
- `reports/U1_Corrected_Production_Report_v11_2_1_UA.md`.
- `reports/U1_Statistical_Consistency_Audit_v11_2_1.json`.
- `docs/Math_Spec_Article_4_Patch_v4_11_2_1.md`.
- `docs/Manuscript_Integration_Notes_v11_2_1_UA.md`.
- `docs/CHANGELOG_v11_2_1.md` (цей файл).
