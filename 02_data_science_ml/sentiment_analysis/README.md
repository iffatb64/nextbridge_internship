# Sentiment Analysis of Reddit Comments (Week 3)

Classifies Reddit comments as **negative**, **neutral** or **positive** and compares a
classical baseline (TF-IDF + Logistic Regression) with a fine-tuned transformer (BERT).
The work was done in Google Colab on a T4 GPU.

| File | Contents |
|---|---|
| `Sentimental_Analysis.ipynb` | Notebook with code and saved outputs |
| `Reddit_Data.csv` | Dataset: 37,249 comments, columns `clean_comment` and `category` (-1, 0, 1) |

## Method

1. Remove the 100 empty comments, which leaves 37,149 (8,277 negative, 13,042 neutral, 15,830 positive).
2. Make a stratified 80/20 split: 29,719 training and 7,430 test comments (`random_state=42`).
3. Train the baseline: `TfidfVectorizer` (single words and word pairs, 30,000 features, sublinear TF) and
   `LogisticRegression` with balanced class weights.
4. Fine-tune BERT: `bert-base-uncased` with Hugging Face Transformers, 3 epochs, learning rate 2e-5,
   batch size 8, at most 128 tokens per comment.

## Results (same 7,430 test comments)

| Model | Accuracy | Macro F1 | Weighted F1 | F1 negative | F1 neutral | F1 positive |
|---|---|---|---|---|---|---|
| TF-IDF + Logistic Regression | 86.11% | 0.85 | 0.86 | 0.79 | 0.89 | 0.87 |
| BERT (fine-tuned) | 94.17% | 0.94 | 0.94 | 0.89 | 0.97 | 0.94 |

Notes:

- The BERT run picked its best epoch using the test comments (`eval_dataset=test_dataset`), so its
  score is slightly optimistic.
- The last cell of the notebook is a revised version: it removes duplicate and conflicting
  comments, then uses a 70/15/15 split with a separate validation set for choosing the epoch. That
  cell has **not** been run to completion. Its saved output, a `FileNotFoundError` for
  `reddit_Data.csv`, comes from an earlier version of the cell, before the file name was corrected.
- The baseline labels mixed comments such as "i like this product but it not that good" as positive.

## Running

Open the notebook in Google Colab or Jupyter, with `Reddit_Data.csv` in the same folder.
A GPU is recommended for BERT.

```bash
pip install pandas numpy scikit-learn matplotlib torch transformers datasets accelerate joblib
```

The Logistic Regression and BERT cells read `reddit_Data.csv`, the name the file had in Colab. On
case-sensitive systems (Linux, Colab), change that to `Reddit_Data.csv` or rename the file. Trained models and checkpoints are written to local folders
that are excluded from Git (see `.gitignore`).

## Dataset source and licence

`Reddit_Data.csv` is the Reddit file of the
[Twitter and Reddit Sentimental analysis Dataset](https://www.kaggle.com/datasets/cosmos98/twitter-and-reddit-sentimental-analysis-dataset)
by Chaithanya Kumar A, published on Kaggle in 2019. It is licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) and is included here unchanged,
for non-commercial educational use, under the same licence.

Per the dataset description, the comments were collected through the Reddit API (PRAW), concern
Indian politics around the 2019 general election, and were cleaned with regular expressions and NLP
methods before labelling. A scan of the file before adding it here found no usernames, @handles,
email addresses or links: the file holds only the cleaned comment text and its label.

To download it yourself, sign in to Kaggle, open the link above and download the dataset. Then
place the Reddit CSV beside the notebook as `Reddit_Data.csv`. With the Kaggle CLI:

```bash
kaggle datasets download -d cosmos98/twitter-and-reddit-sentimental-analysis-dataset --unzip
```
