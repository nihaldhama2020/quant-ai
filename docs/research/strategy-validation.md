# Strategy Validation Rules (`risk_analyst.py`)

Every strategy receives exactly one status:

| Status | Transparent Rule |
|---|---|
| `INSUFFICIENT DATA` | Total candles `< 200` **or** OOS trades `< 15`. |
| `VALIDATED FOR PAPER TRADING` | OOS PF `>= 1.05` after costs, OOS expectancy `> 0`, OOS net profit `> 0`, OOS max DD `<= 15%`, OOS trades `>= 20`, `>= 2` valid WF windows (`>= 5` trades each), WF profitable windows `>= 60%`, IS/OOS PF ratio `<= 2.5`. |
| `RESEARCH CANDIDATE` | OOS PF `> 1.00`, OOS expectancy `> 0`, OOS trades `>= 15`, OOS max DD `<= 20%`, but fails at least one stricter validation requirement. |
| `REJECTED` | Fails candidate thresholds or exhibits severe IS→OOS overfitting. |

High Profit Factor on tiny trade counts (e.g., `2.94` on `7` trades) is deliberately classified **`INSUFFICIENT DATA`**, never validated.
