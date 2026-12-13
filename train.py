"""Train the ML text classifier. Usage: python train.py [--data data/train_demo.csv]
Replace the demo CSV with a real labelled dataset (columns: text,label; 1 = scam) for real accuracy."""
import argparse, csv, joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline

def main(data="data/train_demo.csv", out="model.joblib"):
  a = argparse.Namespace(data=data, out=out)
  rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
  X, y = [r["text"] for r in rows], [int(r["label"]) for r in rows]
  pipe = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True), LogisticRegression(max_iter=1000, class_weight="balanced"))
  if len(set(y)) > 1 and min(y.count(0), y.count(1)) >= 5:
      print("5-fold CV accuracy: %.2f" % cross_val_score(pipe, X, y, cv=5).mean())
  pipe.fit(X, y); joblib.dump(pipe, a.out); print(f"Trained on {len(X)} rows -> {a.out}")

if __name__ == "__main__":
  ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/train_demo.csv"); ap.add_argument("--out", default="model.joblib")
  x = ap.parse_args(); main(x.data, x.out)
