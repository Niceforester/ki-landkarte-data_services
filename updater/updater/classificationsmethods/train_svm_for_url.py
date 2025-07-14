import os
import re
import pandas as pd
from urllib.parse import urlparse
from sklearn.pipeline import Pipeline  # type: ignore
from sklearn.compose import ColumnTransformer  # type: ignore
from sklearn.preprocessing import StandardScaler  # type: ignore
from sklearn.feature_extraction.text import TfidfVectorizer  # type: ignore
from sklearn.svm import LinearSVC  # type: ignore
from sklearn.model_selection import train_test_split, cross_val_score  # type: ignore
from sklearn.metrics import balanced_accuracy_score  # type: ignore
import joblib  # type: ignore
from typing import Optional, List

pipeline: Optional[Pipeline]
classes: List[str]


class URLSSVMClassifier:
    """
    A svm classifier that uses features: url depth, special character, snippet of page content.
    """

    def __init__(self, model_path=None):
        """
        Initializes a new classifier.
        Args: model_path (str | None): Path to a .joblib file
            Returns: None
        """
        self.pipeline = None
        self.svm = None
        self.classes: List[str] = []
        if model_path and os.path.isfile(model_path):
            self.load_model(model_path)

    @staticmethod
    def extract_url_features(url: str):
        """
        Extract path depth, special characters and url length from url
        Args: url (str): The URL string to analyze.

        Returns:  tuple: path_depth, special_chars, url_length
        """
        parsed_url = urlparse(url.lower())
        tokens = [t for t in re.split(r"[\/\-_.]", parsed_url.path.strip("/")) if t]
        # token length is measured by url separators / and dots
        path_depth = len(tokens)
        # everything not [a-z] or number counts as a special character
        special_chars = len(re.findall(r"[^a-zA-Z0-9]", url))
        # url length max 150 chars
        url_length = min(len(url), 150)
        return path_depth, special_chars, url_length

    def train(self, df: pd.DataFrame):
        """
        Train the SVM using numeric URL features and text features.
        Args: df Dataframe : columns ['url','content','label'].

        Returns: None
        """
        # initialise dataframe copy
        df = df.copy()
        # get numeric features from URL
        url_features = []
        for url in df["url"]:
            path_depth, special_chars, url_length = self.extract_url_features(url)
            # add url features
            url_features.append(
                {
                    "path_depth": path_depth,
                    "special_chars": special_chars,
                    "url_length": url_length,
                }
            )

        feats = pd.DataFrame(url_features)
        # add features columns
        df = pd.concat([df, feats], axis=1)

        # content snippet creation length 100 char for performance
        snippets = []
        for content in df["content"]:
            words = str(content).split()
            snippet_length = 100
            snippets.append(" ".join(words[:snippet_length]))

        df["snippet"] = snippets

        df["text"] = df["url"] + " " + df["snippet"]
        # assign axis X = feature Y = labels
        X = df[["path_depth", "special_chars", "url_length", "text"]]
        y = df["label"]

        # split training and validation data
        X_train, X_val, y_train, y_val = train_test_split(
            X,
            y,
            # manually initialised
            test_size=0.2,  # 20 percent of the dataset is used for validation
            random_state=42,  # ensures that the split is reproducible and the same training and validation sets are used every time.
            # label distribution remains preserved during the split.
            stratify=y,
        )
        # preprocessing via transformer  -> useful for heterogeneous or column data
        preprocessor = ColumnTransformer(
            [
                (
                    "num",  # allow numbers as tokens
                    StandardScaler(),
                    [
                        "path_depth",
                        "special_chars",
                        "url_length",
                    ],  # features to be scaled
                ),
                (
                    # use term frequency and inverse document frequency for text data
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),  # unigrams and bigrams
                        max_features=5000,  # limit on 5000 features
                        min_df=3,  # document frequency threshold of 3 or more occurrences.
                        max_df=0.9,  # maximum relative document frequency of 90% or more.
                        token_pattern=r"\b\w{2,}\b",
                    ),
                    "text",
                ),
            ]
        )
        # actual model pipeline
        self.pipeline = Pipeline(
            [
                ("pre", preprocessor),
                (
                    "classify",
                    LinearSVC(
                        C=10.0, class_weight="balanced", max_iter=5000, random_state=42
                    ),
                ),
            ]
        )
        # cross-Validation
        cv_scores = cross_val_score(
            self.pipeline,
            X_train,
            y_train,
            # 5 entries per categorie minimum
            cv=5,
            scoring="balanced_accuracy",
            n_jobs=-1,
        )
        print(f"mean accuracy: {cv_scores.mean():.3f} ± {cv_scores.std():.3f}")
        # training
        if self.pipeline is None:
            raise ValueError("pipeline failed")
        assert self.pipeline is not None
        self.pipeline.fit(X_train, y_train)
        # Validation
        y_pred = self.pipeline.predict(X_val)
        # implemented to deal with a imbalanced dataset
        bal_acc = balanced_accuracy_score(y_val, y_pred)
        print(f"run value : {bal_acc:.3f}")
        assert self.pipeline is not None
        self.classes = self.pipeline.named_steps["classify"].classes_

    def save_model_deploy(self, model_path: str):
        """
        Save the trained pipeline in storage.

        Args: model_path str: path for the .joblib file
        Returns:
            None
        """
        # save model directly in a path
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        assert self.pipeline is not None
        joblib.dump({"pipeline": self.pipeline}, model_path)
        print(f"unter {model_path}")

    def load_model(self, model_path: str):
        """
        Load a previously saved pipeline
        Args:
            model_path str: path to the .joblib file

        Returns:
            None
        """
        data = joblib.load(model_path)
        self.pipeline = data["pipeline"]
        self.classes = self.pipeline.named_steps["classify"].classes_

    def predict(self, text: str, url: Optional[str] = None):
        """
        Predict label using pretrained pipeline
        Args: text str: content
        Returns: str: predicted label
        """
        if url:
            path_depth, special_chars, url_length = self.extract_url_features(url)
            df = pd.DataFrame(
                [
                    {
                        "path_depth": path_depth,
                        "special_chars": special_chars,
                        "url_length": url_length,
                        "text": text,
                    }
                ]
            )
        else:
            df = pd.DataFrame(
                [{"path_depth": 0, "special_chars": 0, "url_length": 0, "text": text}]
            )
        assert self.pipeline is not None
        return self.pipeline.predict(df)[0]

    def decision_margin(self, text: str, url: Optional[str] = None):
        """
        Return the distance of sampled data and the decision boundaries.
        Args:
            text str: page snippet for performance.
            url str | None: page Url

        Returns:
            float: max score of decision function
        """
        # basic datapoint separation
        if url:
            path_depth, special_chars, url_length = self.extract_url_features(url)
            df = pd.DataFrame(
                [
                    {
                        "path_depth": path_depth,
                        "special_chars": special_chars,
                        "url_length": url_length,
                        "text": text,
                    }
                ]
            )
        else:
            df = pd.DataFrame(
                [{"path_depth": 0, "special_chars": 0, "url_length": 0, "text": text}]
            )
        assert self.pipeline is not None
        decision = self.pipeline.decision_function(df)[0]
        return float(max(abs(score) for score in decision))


if __name__ == "__main__":
    # run to train a new model
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(
        os.path.dirname(BASE_DIR),
        "updater",
        "classificationsmethods",
        "training",
        "pages_with_labels.csv",
    )
    binarymodel_path = os.path.join(BASE_DIR, "svm_saved_model.joblib")
    df = pd.read_csv(csv_path)
    classifier = URLSSVMClassifier()
    classifier.train(df)
    classifier.save_model_deploy(str(binarymodel_path))
