# Results

F1 on the test pairs of the [DeepMatcher benchmark](https://github.com/megagonlabs/ditto), real catalogues of electronics, software and household shops. Higher is better; 100 is perfect.

| Catalogues | Test pairs | Shared words only | Huni Catalog | Huni Catalog, shop never seen | DM+ | Ditto |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Abt-Buy | 1,916 | 42.4 | **89.7** | 53.7 | 62.8 | 89.3 |
| Amazon-Google | 2,293 | 48.5 | **67.2** | 58.9 | 70.7 | 75.6 |
| Walmart-Amazon | 2,049 | 43.6 | **78.5** | 62.4 | 73.6 | 86.8 |

"Shop never seen" is a model trained on the other two pairs of catalogues only. Figures for DM+, the best earlier methods, and Ditto, a fine-tuned language model, are from table 5 of the [Ditto paper](https://arxiv.org/abs/2004.00584), where each was trained on the dataset it is tested on.

| Catalogues | Right when it says "same" | Share of the real matches it finds |
| --- | ---: | ---: |
| Abt-Buy | 98.3% | 82.5% |
| Amazon-Google | 67.8% | 66.7% |
| Walmart-Amazon | 73.6% | 83.9% |

## Does the search offer the right product at all?

Before scoring, the app looks up ten likely products. Share of real matches among those ten:

| Catalogues | Products searched | Right one among the ten |
| --- | ---: | ---: |
| Abt-Buy | 1,035 | 98.3% |
| Amazon-Google | 2,074 | 97.9% |
| Walmart-Amazon | 5,247 | 99.6% |

Comparing a pair takes 0.04 ms.
