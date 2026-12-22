# ECO346 Lab Exam, Section B (FA24-BED-066)

Run from this folder: `python code/lab_w2.py` and `python code/lab_d3.py`.

## W2: Robinson projection
| Result | Value |
|---|---|
| Africa's share, Robinson (Equal Earth) | 19.25% (22.18%) |
| Europe's share, Robinson (Equal Earth) | 20.69% (17.08%) |
| Pakistan area, Robinson / Equal Earth | 0.91 |

Pakistan is used because the Faroe Islands have no map unit.

![W2](figures/w2_robinson_vs_equal_earth.svg)

I predicted that Africa's share would fall and Pakistan would look smaller, and both happened. Africa fell from 22.18% to 19.25%, and Pakistan's area ratio was 0.91. Europe rose from 17.08% to 20.69%. The Chapter 7 idea is projection distortion: Robinson is a compromise projection, not equal-area, so it inflates high latitudes relative to low ones, though much less than Web Mercator.

## D3: unweighted district shares
| Sheikhupura | Weighted | Unweighted |
|---|---|---|
| Share | 5.70% | 6.65% |
| Fisher-Jenks class | 2 | 2 |

![D3](figures/d3_weighted_vs_unweighted.svg)

I predicted "about the same". Sheikhupura rose by 0.95 points, from 5.70% to 6.65%, but stayed in class 2. The direction shows that remittance-receiving households there carry lower weights, on average, than other households. Unweighted, each sampled household counts equally instead of by the households it represents. The Chapter 7 idea is that a mapped survey share is an estimate, so it needs survey weights.
