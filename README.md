# Huni Catalog

Pair up the same products in two catalogues, even when each shop words them its own way. A 75 KB model does the work in the browser, so price lists are never uploaded.

![Price tags from two catalogues joined by strings](docs/demo.png)

## What it does

- Compares two CSV or JSON catalogues and pairs products by name, model number, size and price
- Sorts pairs into almost certain, worth a look and possible, and shows the price difference
- Lets you accept, reject or pick another product, then saves one table with pairs and leftovers
- Uses every product at most once

## Results

F1 on labelled pairs from real shops, the [DeepMatcher benchmark](https://github.com/megagonlabs/ditto). 100 is perfect.

| Catalogues | Shared words only | DM+ | **Huni Catalog** | Ditto |
| --- | ---: | ---: | ---: | ---: |
| Abt and Buy | 42.4 | 62.8 | **89.7** | 89.3 |
| Walmart and Amazon | 43.6 | 73.6 | **78.5** | 86.8 |
| Amazon and Google | 48.5 | 70.7 | **67.2** | 75.6 |

- **On Abt and Buy, a set of small decision trees matches Ditto**, a fine-tuned language model. On the other two, Ditto is clearly better.
- **For shops it has never seen, expect 54 to 62.** That is the score when the model is trained on the other catalogues only. Review matters.
- The test pairs were scored twice. After the first round I made word rarity independent of catalogue size, because small catalogues scored too low. Scores moved by 1.4 points at most.
- Figures for DM+ and Ditto come from table 5 of the [Ditto paper](https://arxiv.org/abs/2004.00584).

[Full report](reports/benchmark.md)

## How it works

```mermaid
flowchart LR
    A[Two catalogues] --> B[Words, model numbers, sizes, price]
    B --> C[Look up ten likely products]
    C --> D[17 comparisons a pair]
    D --> E[200 small decision trees]
    E --> F[Surest pairs first, each product once]
    F --> G[You decide]
```

- **The lookup offers the right product among its ten in 98% to 99.6% of cases**, so a list of thousands needs no full comparison.
- **Rarity counts.** "Washer" says little among washers; "wfw9200swh" says almost everything.
- Training runs in Python with scikit-learn (`tools/train.py`); the trees are exported as JSON.

## Limits

- It learned from English catalogues of electronics, software and household goods. On the Vietnamese sample all pairs above 70% are right, but that sample is small and made up by me.
- Names without a model number, such as clothes and food, are harder and were not measured.
- Pictures are not compared.

## Run it

Needs Node 22:

```bash
npm install
npm run dev
```

Checks: `npm test`, `npm run bench` (downloads the benchmark, about 230 MB), and `npm run build && npm run e2e`. To train again: `npx tsx tools/features.ts /tmp/features.json && python tools/train.py /tmp/features.json`.

The site is static. To publish it on GitHub Pages, open Settings > Pages and set Source to GitHub Actions.

## The earlier version

[`python/`](python) holds the Streamlit prototype for enriching a catalogue with human review.
