"""Explainable failure classifier: TF-IDF and logistic regression.

Trained on a small set of hand-written, labelled example error messages (four per cause).
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

TRAINING = {
    "timing": ["TimeoutException waiting for element", "element not clickable yet timed out",
               "StaleElementReferenceException element is stale", "ReadTimeout request timed out"],
    "data": ["KeyError missing field in payload", "assert user not found duplicate record",
             "ValueError invalid test data row", "fixture data file empty record missing"],
    "environment": ["ConnectionError connection refused host",
                    "WebDriverException session not created",
                    "503 service unavailable gateway", "DNS name resolution failed network"],
    "real_bug": ["AssertionError assert total price wrong",
                 "AssertionError expected 200 got 500",
                 "assert title mismatch incorrect value shown",
                 "AssertionError discount calculated wrong"],
}


class FailureClassifier:
    def __init__(self) -> None:
        texts = [t for items in TRAINING.values() for t in items]
        labels = [label for label, items in TRAINING.items() for _ in items]
        self.vectorizer = TfidfVectorizer()
        self.model = LogisticRegression(alpha=0.1, max_iter=1000)
        self.model.fit(self.vectorizer.fit_transform(texts), labels)

    def classify(self, error: str) -> dict:
        x = self.vectorizer.transform([error])
        probs = self.model.predict_proba(x)[0]
        best = int(probs.argmax())
        weights = x.toarray()[0] * self.model.coef_[best]
        words = self.vectorizer.get_feature_names_out()
        top = [str(words[i]) for i in weights.argsort()[::-1][:3] if weights[i] > 0]
        return {"cause": str(self.model.classes_[best]),
                "confidence": round(float(probs[best]), 2), "because": top}
