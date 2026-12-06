# Data: Serie A Fantacalcio player-seasons

`clean.csv`: one row per **player in a season**. Made by `common/scripts/01_clean.py` from the official fantacalcio.it exports (Statistiche and Quotazioni, Classic game). Seasons 2020_21 to 2025_26.

## How the rows were chosen

- The player is in the fantacalcio.it price list (Quotazioni) of season *t*, including players who left Serie A during *t* (`left_serie_a = True`).
- The player played in Serie A in the previous season (*t−1*) and got a vote in at least **5** games there (`pv_prev >= 5`).
- Players new to Serie A are therefore **not** in the data.
- Players are anonymous: `player_key` is a random code, the same for a player in every season. Names and clubs are not included.

## Point-in-time availability

Players and roles come from each season's export (sheets `Tutti` and `Ceduti`), with `Qt.I` as the initial price. This is not a list dated at the August auction, so it may include a few players who were not available then. It does not put any outcome of the predicted season into the inputs.

## Fantacalcio scoring, briefly

Each match a player gets a vote (voto) from 1 to 10, usually 5 to 7, if he plays enough. The fantavoto adds bonuses and maluses to it: +3 per goal (penalty goals included), +1 per assist, −0.5 per yellow card, −1 per red card, −3 per missed penalty, −2 per own goal; goalkeepers −1 per goal conceded and +3 per penalty saved. The fantamedia (`fm`) is the average fantavoto over the games with a vote.

## Columns

| Column | Meaning | Units / values |
|---|---|---|
| `player_key` | anonymous player code | text, e.g. `P0412` |
| `season` | season *t* | `2020_21` … `2025_26` |
| `role` | Classic role in season *t* | `P` goalkeeper, `D` defender, `C` midfielder, `A` forward |
| `left_serie_a` | player left Serie A during season *t* (listed as "ceduto") | True / False |
| `qt_i` | initial price at the start of season *t* (quotazione iniziale), set by fantacalcio.it before the season | credits, integer ≥ 1 |
| `log_qt_i` | natural log of `qt_i` | |
| `price_tier` | tertile of `qt_i` within role and season (ties broken by row order) | `low`, `mid`, `high` |
| `pv_prev` | games with a vote in season *t−1* | count |
| `fm_prev` | fantamedia in season *t−1* | points per game |
| `gf_prev` | goals scored in *t−1*, penalties included | count |
| `pen_goals_prev` | penalty goals in *t−1* | count |
| `pen_taken_prev` | penalties taken in *t−1* (scored + missed) | count |
| `ass_prev` | assists in *t−1* | count |
| `gs_prev` | goals conceded in *t−1* (goalkeepers only meaningful) | count |
| `pen_saved_prev` | penalties saved in *t−1*; goalkeepers only, empty otherwise | count |
| `openplay_rate_prev` | (`gf_prev` − `pen_goals_prev` + `ass_prev`) / `pv_prev`; outfield players only, empty for goalkeepers | per game |
| `pen_share_prev` | `pen_taken_prev` / `pv_prev`; outfield players only | per game |
| `gs_rate_prev` | `gs_prev` / `pv_prev`; goalkeepers only | per game |
| `pv` | games with a vote in season *t* | count, 0 if never voted |
| `fm` | fantamedia in season *t*; empty when `pv = 0` | points per game |
| `fp_total` | season fantasy points in *t* = `fm × pv`; 0 when `pv = 0` | points |

## Size

2,164 rows, 888 distinct players; about 350–380 rows per season. Goalkeepers are few (23–29 per season).
