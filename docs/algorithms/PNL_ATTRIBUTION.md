# PnL attribution: did the result come from our quotes or from the price?

A market maker's wealth changes for two reasons that look identical in a
single PnL number: its own fills (buying a little below the market, selling a
little above it, paying fees) and the market moving while it holds inventory.
This note derives the exact split used by the dashboard's **PnL attribution**
tab (`market_maker/dashboard.py`, helpers `pnl_attribution` and
`attribution_totals`) and shows a worked round. The same split applies to the
demo tracks and the live tracks of both pairs.

## 1. What is recorded every round

For one pair and one session, after round <i>t</i> the engine writes:

| Symbol | Meaning | Column |
|---|---|---|
| <i>m<sub>t</sub></i> | mid price, IRT per unit of the asset | `Mid Price`, else <i>½(Best Bid + Best Ask)</i> |
| <i>q<sub>t</sub></i> | inventory held after the round (USDT or BTC) | `inv_current` |
| <i>c<sub>t</sub></i> | cash held after the round (IRT) | `cash_current` |
| <i>f<sub>t</sub></i> | fees paid during the round (IRT) | `Round Fee` (demo rows); already inside <i>c<sub>t</sub></i> for live rows |

## 2. Wealth

<!-- equation pnl-wealth
W_t = c_t + q_t\, m_t
-->
![Wealth](../../figures/equations/pnl-wealth.svg)

The quantity to explain is the change of wealth over a session, <i>W<sub>T</sub> − W<sub>0</sub></i>.

## 3. Bookkeeping of one round

Suppose in round <i>t</i> we bought <i>b<sub>t</sub></i> units at price <i>p<sup>b</sup><sub>t</sub></i> and sold <i>s<sub>t</sub></i>
units at price <i>p<sup>s</sup><sub>t</sub></i>. Cash and inventory move only through those fills
and the fee:

<!-- equation pnl-cash-inventory
c_t = c_{t-1} - b_t\,p^{\,b}_t + s_t\,p^{\,s}_t - f_t ,
\qquad
q_t = q_{t-1} + b_t - s_t .
-->
![Cash inventory](../../figures/equations/pnl-cash-inventory.svg)

## 4. The split

Write <i>W<sub>t</sub> − W<sub>t−1</sub></i> with the two lines above and regroup:

<!-- equation pnl-pnl-decomposition
W_t - W_{t-1}
= \underbrace{q_{t-1}\,(m_t - m_{t-1})}_{P_t\ \text{price PnL}}
\;+\;
\underbrace{b_t\,(m_t - p^{\,b}_t) + s_t\,(p^{\,s}_t - m_t) - f_t}_{T_t\ \text{trading PnL}} .
-->
![Pnl decomposition](../../figures/equations/pnl-pnl-decomposition.svg)

* **Price PnL <i>P<sub>t</sub></i>**: the inventory we were already holding, times how much
  the mid moved. We did nothing in this term; a passive holder of the same
  inventory would have earned exactly this.
* **Trading PnL <i>T<sub>t</sub></i>**: how far below the mid we bought, how far above the
  mid we sold, minus the fee. It is what our quotes earned *if the price had
  not moved at all*, equivalently the result of a market maker that hedged
  every fill at the mid immediately.

The identity is exact. There is no third term and nothing left over.

## 5. The same split from the ledger alone

Substituting the bookkeeping lines of section 3 into <i>T<sub>t</sub></i> removes the fill
prices and amounts:

<!-- equation pnl-price-and-trade
T_t = (c_t - c_{t-1}) + (q_t - q_{t-1})\, m_t ,
\qquad
P_t = q_{t-1}\,(m_t - m_{t-1}) .
-->
![Price and trade](../../figures/equations/pnl-price-and-trade.svg)

So each round needs only <i>c<sub>t</sub></i>, <i>q<sub>t</sub></i> and <i>m<sub>t</sub></i>, which every demo and live
row already carries. No engine change is needed, and the split can be
computed for any session ever recorded.

Fees are inside <i>T<sub>t</sub></i>. Demo rows record <i>f<sub>t</sub></i> separately, so the gross edge
<i>T<sub>t</sub> + f<sub>t</sub></i> can be shown next to the net number; live rows do not, so the
live tab shows trading PnL net of fees only.

## 6. Over a session

<!-- equation pnl-cumulative-pnl
W_T - W_0 = \sum_{t=1}^{T} P_t + \sum_{t=1}^{T} T_t .
-->
![Cumulative pnl](../../figures/equations/pnl-cumulative-pnl.svg)

The first round of a session is the baseline (<i>P<sub>1</sub> = T<sub>1</sub> = 0</i>). In the
dashboard's "All sessions (compare)" view the sums restart at every session
and the tiles add the per-session sums.

**Verdict rule.** Compare the two sums: if <i>∣Σ T<sub>t</sub>∣ ≥ ∣Σ P<sub>t</sub>∣</i> the result is mainly our own trading, otherwise it is
mainly the price moving while we held inventory.

## 7. A worked example (pinned by `tests/test_dashboard_v2.py`)

Start with <i>q<sub>0</sub> = 10</i> units and <i>c<sub>0</sub> = 1,000</i> at mid <i>m<sub>0</sub> = 100</i>, so
<i>W<sub>0</sub> = 2,000</i>.

| Round | Event | <i>m<sub>t</sub></i> | <i>q<sub>t</sub></i> | <i>c<sub>t</sub></i> | <i>W<sub>t</sub></i> | <i>P<sub>t</sub></i> | <i>T<sub>t</sub></i> | <i>W<sub>t</sub> − W<sub>t−1</sub></i> |
|---|---|---|---|---|---|---|---|---|
| 1 | baseline | 100 | 10 | 1,000.0 | 2,000.0 | 0 | 0 | 0 |
| 2 | bought 2 at 98; mid slips to 99 | 99 | 12 | 804.0 | 1,992.0 | <i>10·(99−100) = −10</i> | <i>−196 + 2· 99 = +2</i> | <i>−8</i> |
| 3 | sold 1 at 102, fee 0.5; mid back to 100 | 100 | 11 | 905.5 | 2,005.5 | <i>12·(100−99) = +12</i> | <i>+101.5 − 1· 100 = +1.5</i> | <i>+13.5</i> |

Round 2: we bought 1 below the mid on 2 units (<i>+2</i>), but the market took
<i>10</i> off the inventory we were carrying. Round 3: we sold 2 above the mid on
1 unit minus the 0.5 fee (<i>+1.5</i>), and the market gave <i>12</i> back. Session:
<i>Σ P<sub>t</sub> = +2</i>, <i>Σ T<sub>t</sub> = +3.5</i>, <i>W<sub>3</sub> − W<sub>0</sub> = +5.5</i>; verdict "mainly
trading".

A realistic round in IRT: mid <i>2,662,000</i>, we buy 10 USDT at
<i>2,660,000</i> with a 0.25 % fee. Edge <i>10 × 2,000 = +20,000</i>, fee
<i>0.0025 × 26,600,000 = 66,500</i>, so <i>T<sub>t</sub> = −46,500</i>: the edge was
smaller than the fee. If the mid then falls by <i>5,000</i> while we hold the 10
USDT, <i>P<sub>t+1</sub> = −50,000</i>.

## 8. What the tab shows

![PnL attribution of the demo session of 2026-10-15](figures/pnl_attribution_demo_2026-10-15.png)

Four tiles (Total PnL, Trading PnL net of fees with the gross edge and fees,
Price PnL, Verdict) and one chart: time on the x axis and three running sums,
**orange** <i>Σ<sub>s≤ t</sub> P<sub>s</sub></i>, **blue** <i>Σ<sub>s≤ t</sub> T<sub>s</sub></i> and **black**
<i>W<sub>t</sub> − W<sub>0</sub></i>, which is always orange plus blue. Where the black line hugs the
orange one the market made the result; where it hugs the blue one, we did.
Deep link: `?tab=attribution&track=<track>&session=<session>`.

The demo session of 2026-10-15 (both pairs started with 1,000,000,000 IRT):

| | USDT/IRT | BTC/IRT |
|---|---|---|
| <i>Σ P<sub>t</sub></i> price | −1,188,567 | +3,531,539 |
| <i>Σ T<sub>t</sub></i> trading, net of fees | −422,761 | −1,325,475 |
| of which fees <i>Σ f<sub>t</sub></i> | −338,076 | −442,346 |
| <i>W<sub>T</sub> − W<sub>0</sub></i> total | **−1,611,328** | **+2,206,064** |

Both pairs: the result was mainly price movement on the inventory we had
accumulated; the quoting itself lost after fees.

## 9. Caveats

* Fills are marked at the mid of the round in which they were processed, not
  at the instant of the fill, so a few seconds of price drift inside a round
  leaks into <i>T<sub>t</sub></i>. Logging the mid at fill time would remove it.
* The mid is the book midpoint, while the engine values wealth at its own
  valuation price for the `Portfolio Wealth` column; the two can differ by a
  fraction of a spread, which shifts a little between <i>P<sub>t</sub></i> and <i>T<sub>t</sub></i> but not
  their sum.
* A round whose row lacks a mid, inventory or cash value carries the previous
  round's values forward; rows before the first complete one are skipped.
