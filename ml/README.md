# What Visioora learns from your posters

1. Put posters that look **modern and attractive** in `data/human`.
2. Put posters with the look to **avoid** (crowded, generic AI style) in `data/ai`.
3. Run `.venv\Scripts\python ml/train_style.py`, then restart Visioora.

It remembers the posters it has read, so only new or changed ones take time.
The script prints how many posters it judges correctly without having seen them, and marks the ones on the wrong side.
It saves averages in `app/style_model.json`, not the posters. At least 10 posters are needed in each folder.

It compares the amount of text, empty space, small details and mix of colours. It does not detect AI and does not see beauty.

## Later: detecting AI itself
The notes below are for a separate model, which needs posters whose origin is certain.

### Labels
| Label | Meaning |
|---|---|
| `human` | No generative AI at any step, confirmed by the designer or published before 2021 |
| `ai` | The full poster came out of an image generator |

Our own portfolio is **not** automatically `human`, because our designer uses AI.
Sort each poster with them. There are only two folders, `data/human` and `data/ai`: leave out posters
that mix both, and posters whose origin nobody can confirm.

### First target: 600 images
| Source | Label | Count | Who |
|---|---|---|---|
| Our portfolio, sorted poster by poster | both | what we have | Ghassen and the designer |
| Other designers, with written permission | human | 150+ | Ghassen |
| Openly licensed collections, each licence checked | human | 150 | Ghassen approves each download |
| `prompts.csv`, across at least 4 generators | ai | 240 | Ghassen |
| More AI posters, with new prompts | ai | 60 | Ghassen |

These counts are a starting point. The learning curve will show whether more is needed.

### Rules that keep the result honest
1. Do not scrape Facebook or Pinterest: no permission, and no reliable label.
2. Fill one line of `manifest.csv` per image. `group` is the designer, campaign or generator.
3. Split train and test **by group**, never at random, or near-identical posters leak into the test.
4. Keep one whole generator out of training and test on it.
5. Match both classes on size, file format, language and business type. Re-save all images
   the same way, or the model may only learn "PNG means AI".
6. Old posters look old. Include recent human posters, or the model learns the year.
7. Client posters need the client's permission before they are used for training.

### Steps
1. `python ml/make_prompts.py` writes the prompts (already done once).
2. Put images in `ml/data/` (kept out of Git) and list them in `manifest.csv`.
3. `python ml/check_data.py` finds missing files, bad labels and exact duplicates.
4. Baseline: logistic regression on embeddings from a pretrained image model.
5. Fine-tune, then compare with the baseline on the held-out groups and generator.
