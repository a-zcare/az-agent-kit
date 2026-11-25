"""Compare OCR document classification baselines on synthetic data."""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.pipeline import make_pipeline


KEYWORDS = {"invoice": "invoice", "receipt": "receipt", "other": "memo"}
TRAIN = {
    "invoice": ["Invoice payment due VAT", "Invoice billing due date", "VAT payment due"],
    "receipt": ["Receipt card paid", "Receipt cash change", "Card paid change"],
    "other": ["Memo internal notice", "Memo office announcement", "Internal notice announcement"],
}
TEST = [
    ("Cedar", "Invoice VAT due date", "invoice"),
    ("Cedar", "Billing payment due VAT", "invoice"),
    ("Juniper", "Receipt card paid", "receipt"),
    ("Juniper", "Cash paid change", "receipt"),
    ("Maple", "Memo internal notice", "other"),
    ("Maple", "Office announcement", "other"),
]


def keyword_rule(text):
    words = set(re.findall(r"[a-z]+", text.lower()))
    return next((label for label, word in KEYWORDS.items() if word in words), "other")


def main():
    train = [
        (vendor, f"{vendor} {text}", label)
        for vendor in ("Birch", "Alder")
        for label, examples in TRAIN.items()
        for text in examples
    ]
    assert not ({row[0] for row in train} & {row[0] for row in TEST})
    model = make_pipeline(TfidfVectorizer(), LogisticRegression(random_state=0))
    model.fit([row[1] for row in train], [row[2] for row in train])
    samples = [f"{vendor} {text}" for vendor, text, _ in TEST]
    expected = [row[2] for row in TEST]
    for name, predictions in (
        ("Keyword rule", [keyword_rule(text) for text in samples]),
        ("TF-IDF + logistic regression", model.predict(samples)),
    ):
        print(f"{name}: macro-F1 = {f1_score(expected, predictions, average='macro'):.3f}")
        print(classification_report(expected, predictions, zero_division=0))
    confidence = model.predict_proba(samples).max(axis=1)
    print(f"For manual review at illustrative threshold 0.60: {sum(confidence < 0.60)}/{len(samples)}")


if __name__ == "__main__":
    main()
