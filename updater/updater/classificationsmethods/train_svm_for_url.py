import logging
import os
import re
from typing import List, Optional
from urllib.parse import urlparse

import joblib  # type: ignore
import pandas as pd
from sklearn.compose import ColumnTransformer  # type: ignore
from sklearn.feature_extraction.text import TfidfVectorizer  # type: ignore
from sklearn.metrics import balanced_accuracy_score  # type: ignore
from sklearn.model_selection import cross_val_score, train_test_split  # type: ignore
from sklearn.pipeline import Pipeline  # type: ignore
from sklearn.preprocessing import StandardScaler  # type: ignore
from sklearn.svm import LinearSVC  # type: ignore

pipeline: Optional[Pipeline]
classes: List[str]


class URLSSVMClassifier:
    """A Support Vector Machine (SVM) classifier for URL categorization.

    This classifier uses numerical URL features (e.g., depth, length, special characters)
    and textual features (page content snippets) to predict a label.
    """

    def __init__(self, model_path: str | None = None) -> None:
        """Initializes the classifier and optionally loads a saved model.

        Args:
            model_path: Optional path to a saved `.joblib` model file.

        Returns:
            None
        """
        logging.info("Initializing new classifier")
        self.pipeline = None
        self.svm = None
        self.classes: List[str] = []
        if model_path and os.path.isfile(model_path):
            self.load_model(model_path)

    @staticmethod
    def extract_url_features(url: str) -> tuple[int, int, int]:
        """Extracts numerical features from a URL.

        Args:
          url: The URL string to analyze.

        Returns:
          A tuple of (path_depth, special_chars, url_length).
        """
        parsed_url = urlparse(url.lower())
        tokens = [t for t in re.split(r"[\/\-_.]", parsed_url.path.strip("/")) if t]
        # token length is measured by url separators / and dots
        path_depth = len(tokens)
        # everything not [a-z] or number counts as a special character
        special_chars = len(re.findall(r"[^a-zA-Z0-9]", url))
        # url length max 150 chars
        url_length = min(len(url), 150)
        logging.info(
            f"Extracted features from parsed URL with length {url_length}: {parsed_url}"
        )
        return path_depth, special_chars, url_length

    def train(self, df: pd.DataFrame) -> None:
        """Trains the SVM model using URL and text features.

        Args:
          df: A DataFrame containing columns ['url', 'content', 'label'].

        Returns:
          None

        Raises:
          ValueError: If the model pipeline cannot be initialized.
        """
        logging.info("Starting training process with %d samples", len(df))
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
        logging.info("Extracted URL features: path_depth, special_chars, url_length")
        feats = pd.DataFrame(url_features)
        # add features columns
        df = pd.concat([df, feats], axis=1)

        # content snippet creation length 100 char for performance
        snippets = []
        for content in df["content"]:
            words = str(content).split()
            snippet_length = 100
            snippets.append(" ".join(words[:snippet_length]))
        logging.info("Generated text snippets")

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
        logging.info(
            "Split data into %d training and %d validation samples",
            len(X_train),
            len(X_val),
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
        logging.info("Starting 5-fold cross-validation")
        cv_scores = cross_val_score(
            self.pipeline,
            X_train,
            y_train,
            # 5 entries per categorie minimum
            cv=5,
            scoring="balanced_accuracy",
            n_jobs=-1,
        )
        logging.info(
            "Cross-validation mean balanced accuracy: %.3f ± %.3f",
            cv_scores.mean(),
            cv_scores.std(),
        )
        # training
        if self.pipeline is None:
            logging.error("Pipeline initialization failed - unable to train model")
            raise ValueError("pipeline failed")
        assert self.pipeline is not None
        self.pipeline.fit(X_train, y_train)
        logging.info("Model training completed successfully")
        # Validation
        y_pred = self.pipeline.predict(X_val)
        # implemented to deal with an imbalanced dataset
        bal_acc = balanced_accuracy_score(y_val, y_pred)
        logging.info("Validation balanced accuracy: %.3f", bal_acc)
        assert self.pipeline is not None
        self.classes = self.pipeline.named_steps["classify"].classes_

    def save_model_deploy(self, model_path: str) -> None:
        """Saves the trained model pipeline to disk.

        Args:
          model_path: Destination path for the `.joblib` model file.

        Returns:
          None
        """
        logging.info("Starting to save model")
        # save model directly in a path
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        assert self.pipeline is not None
        joblib.dump({"pipeline": self.pipeline}, model_path)
        logging.info(f"Saving model at Path: '{model_path}'")

    def load_model(self, model_path: str) -> None:
        """Loads a previously saved model pipeline from disk.

        Args:
          model_path: Path to the `.joblib` model file.

        Returns:
          None
        """
        logging.info("Loading model from disk")
        data = joblib.load(model_path)
        self.pipeline = data["pipeline"]
        assert self.pipeline is not None
        self.classes = self.pipeline.named_steps["classify"].classes_

    def predict(self, text: str, url: Optional[str] = None) -> str:
        """Predicts the label for a given text and optional URL.

        Args:
          text: The content snippet or page text.
          url: Optional page URL for feature extraction.

        Returns:
          The predicted label as a string.
        """
        logging.info(f"Starting to predict label for URL: {url}")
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

    def decision_margin(self, text: str, url: Optional[str] = None) -> float:
        """Computes the SVM decision margin for a given text and URL.

        Args:
          text: Page snippet for prediction.
          url: Optional page URL for feature extraction.

        Returns:
          The maximum absolute distance from the decision boundary.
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
