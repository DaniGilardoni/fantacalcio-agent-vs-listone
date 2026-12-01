# Data: Fantacalcio auction, season {{SEASON}}

It is August, just before the Serie A season {{SEASON}}. Two files, both made by `common/scripts/01_clean.py` from the official fantacalcio.it exports (Statistiche and Quotazioni, Classic game). Players are anonymous: `player_key` is a random code, the same for a player in every season and in both files. Names and clubs are not included.

- `history.csv`: one row per player in a **past** season ({{HISTORY}}), with what happened in that season. Use it to learn.
- `auction.csv`: one row per player on the listone of **{{SEASON}}**, with what is known before the season starts. What these players will score in {{SEASON}} is not included anywhere.

## How the rows were chosen (both files)

- The player is in the fantacalcio.it price list (Quotazioni) of that season.
- The player played in Serie A in the previous season and got a vote in at least **5** games there (`pv_prev >= 5`). Players new to Serie A are therefore not in the data.

## Fantacalcio scoring, briefly

Each match a player gets a vote (voto) from 1 to 10, usually 5 to 7, if he plays enough. The fantavoto adds bonuses and maluses: +3 per goal (penalty goals included), +1 per assist, −0.5 per yellow card, −1 per red card, −3 per missed penalty, −2 per own goal; goalkeepers −1 per goal conceded and +3 per penalty saved. The fantamedia (`fm`) is the average fantavoto over the games with a vote. Season fantasy points = `fm × pv`.

## Columns in both files

| Column | Meaning | Units / values |
|---|---|---|
| `player_key` | anonymous player code | text, e.g. `P0412` |
| `season` | the season of the row | e.g. `2022_23` |
| `role` | Classic role in that season | `P` goalkeeper, `D` defender, `C` midfielder, `A` forward |
| `qt_i` | initial price at the start of the season (quotazione iniziale), set by fantacalcio.it before the season; **what the player costs at the auction** | credits, integer ≥ 1 |
| `log_qt_i` | natural log of `qt_i` | |
| `price_tier` | tertile of `qt_i` within role and season | `low`, `mid`, `high` |
| `pv_prev` | games with a vote in the previous season | count |
| `fm_prev` | fantamedia in the previous season | points per game |
| `gf_prev` | goals in the previous season, penalties included | count |
| `pen_goals_prev` | penalty goals in the previous season | count |
| `pen_taken_prev` | penalties taken in the previous season | count |
| `ass_prev` | assists in the previous season | count |
| `gs_prev` | goals conceded in the previous season (goalkeepers) | count |
| `pen_saved_prev` | penalties saved in the previous season; goalkeepers only | count |
| `openplay_rate_prev` | (`gf_prev` − `pen_goals_prev` + `ass_prev`) / `pv_prev`; outfield players only | per game |
| `pen_share_prev` | `pen_taken_prev` / `pv_prev`; outfield players only | per game |
| `gs_rate_prev` | `gs_prev` / `pv_prev`; goalkeepers only | per game |

## Columns in `history.csv` only (what happened in that season)

| Column | Meaning | Units / values |
|---|---|---|
| `pv` | games with a vote in the season | count, 0 if never voted |
| `fm` | fantamedia in the season; empty when `pv = 0` | points per game |
| `fp_total` | season fantasy points = `fm × pv`; 0 when `pv = 0` | points |
| `left_serie_a` | the player left Serie A during the season | True / False |

## Size

{{SIZES}}
