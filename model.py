import pandas as pd
from pydantic import BaseModel, Field, ValidationError
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix

features = {"v1": ["quiz"], "v2": ["quiz", "lab"]}


class Scores(BaseModel):
    quiz: int = Field(strict=True, ge=0, le=10)
    lab: int = Field(strict=True, ge=0, le=10)


def predict(model, scores):
    row = pd.DataFrame([scores.model_dump()])
    return int(model.predict(row[model.feature_names_in_])[0])


def evaluate(version):
    train = pd.read_csv("train.csv")
    model = LogisticRegression(C=1, random_state=42)
    model.fit(train[features[version]], train["repeat"])
    cases = pd.read_csv("eval.csv")
    answers = []
    for row in cases.itertuples():
        try:
            answers.append(predict(model, Scores(quiz=row.quiz, lab=row.lab)))
        except ValidationError:
            answers.append(422)
    cases["actual"] = answers
    valid = cases[cases.category != "invalid"]
    score = accuracy_score(valid.expected, valid.actual)
    print(version, score, confusion_matrix(valid.expected, valid.actual), sep="\n")
    return model, cases, score


def passed(cases, score):
    invalid = cases[cases.category == "invalid"]
    return score >= 0.85 and len(invalid) == 2 and (invalid.actual == 422).all()


if __name__ == "__main__":
    import sys

    _, cases, score = evaluate(sys.argv[1])
    print(cases)
    if not passed(cases, score):
        sys.exit("Выпуск заблокирован")
