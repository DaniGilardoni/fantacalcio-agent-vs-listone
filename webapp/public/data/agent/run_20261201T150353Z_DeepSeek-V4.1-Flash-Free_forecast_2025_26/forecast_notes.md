# Forecast notes: season 2025_26

Forecast produced from `task.md` and `data/README.md` only. No data file was read, no web access was used, and no model was called.

## Choices made

- **coefficient_signs:** 16 entries, i.e. only the role × prior-term combinations the design defines. P: `fm_prev`, `pv_prev`, `gs_rate_prev`, `pen_saved_prev`. D/C/A: `fm_prev`, `pv_prev`, `openplay_rate_prev`, `pen_share_prev`. Undefined combinations (e.g. P with `openplay_rate_prev`) are omitted because no slope is estimated for them.
- **model field:** `opencode/deepseek-v4.1-flash-free`.
- **H1:** `r2_a = 0.50`, `r2_b = 0.57`, `r2_gain = 0.07`. Price is a strong pre-season proxy for expected minutes and quality, so A should explain about half the variance; prior-term detail adds only a modest amount beyond price. Exact out-of-sample values are uncertain, hence confidence 0.35.
- **Coefficient signs:** prior appearances and prior fantamedia are expected positive; open-play involvement positive; goals-conceded rate negative; penalty-saving and defender/midfielder penalty-share terms are expected not to differ from zero at 5% with player-clustered standard errors. Forward penalty duty is the one penalty term I expect positive, but with low confidence.
- **Cells:** `A_season` includes role, role × log-price and season fixed effects fitted on all six seasons. Within 2025_26 the season level is absorbed, so a cell's mean residual is mostly season-specific noise. I therefore forecast small magnitudes and use a weak regression-to-the-mean prior: low price tiers slightly positive, high price tiers slightly negative, with per-role magnitudes kept small (1-3 fantasy points) and confidence 0.30-0.35.
- **Validation:** JSON checked for required keys, 16 coefficient entries, 12 cell entries, valid enums, no additional properties, and `r2_gain == r2_b - r2_a`.

## Why the signs

- **pv_prev:** prior games played is the best available proxy for durability and manager trust, and total points scale with games played.
- **fm_prev:** prior per-game fantasy quality should carry over, although price already embeds much of it and the coefficient is noisy.
- **openplay_rate_prev:** open-play goal involvement is repeatable and directly rewarded; strongest for forwards and midfielders, weaker for defenders.
- **gs_rate_prev:** the scoring rules apply -1 per goal conceded, so a higher conceded rate lowers goalkeeper points.
- **pen_share_prev / pen_saved_prev:** rare events, collinear with prior fantamedia/price, and likely insignificant under player-clustered standard errors.
