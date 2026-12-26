# Delivery plan and verification gates

1. Research and scope → source register and requirements. Reviewed 26 Dec 2026.
2. Generate fixed-seed stock, linked events and monthly accounts → verify volume, keys, 36 months and reproducibility.
3. Stage raw Parquet in DuckDB → reconcile accepted, corrected and quarantined rows. Stop on critical failures.
4. Calculate monthly ratios and snapshots → check weighted totals, direction, time windows and linked cohorts.
5. Evaluate rolling forecasts, risk weights and capacity assumptions → compare baseline errors and scenario conservation.
6. Export Excel and Power BI sources → check workbook formulas, model keys and visual specifications.
7. Link exceptions to actions and board decisions → reconcile narrative to scorecard.
8. Test, lint, run both scales, review previews and record gaps. Local Git only.

## 26 December 2026

Phases 1–5 and 7 ran at both scales. Phase 6 delivered Excel and manual Power BI assets. Phase 8 passed 10 local tests and lint. Excel opened with activation failure. Two-page PDF text verified. Full run processed 1,103,407 rows. See docs/acceptance.md for pending Desktop tests and release approval. Keep dated workbook copies before rebuilding. No remote configured.
