import logging
import os
import re
from typing import Dict, Optional

from updater.updater.classificationsmethods.train_svm_for_url import URLSSVMClassifier
from updater.updater.preprocessing import cut_text_snippet, normalize_url

from .preprocessing import cut_text_snippet, normalize_url


class URLClassifier:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    # first fast classification with regex
    MAIN_URL_ENDINGS = [
        r"index",
        r"home",
        r"start",
    ]

    SUFFIX_URL = "|".join(MAIN_URL_ENDINGS)

    CATEGORY_PATTERNS = {
        "career": [
            r"/karriere",
            r"/jobs?",
            r"/stellenangebote",
            r"/bewerbung",
            r"/job",
            r"/team",
            r"/internship",
            r"/praktikum",
            r"arbeiten-?bei",
            r"/career",
        ],
        "news": [
            r"news",
            r"/blog",
            r"presse",
            r"aktuelles",
            r"press(?:-release)?",
            r"events?",
            r"veranstaltungen?",
            r"updates?",
            r"media",
        ],
        "main": [rf"^(?:https?://[^/]+(?:/[A-Za-z]{{2}})?/?|{SUFFIX_URL})$"],
    }

    # defined margin for decision is 0.5
    DECISION_MARGIN = 0.5

    # initialise trained model
    def __init__(
        self,
        model_path: str = os.path.join(
            BASE_DIR, "classificationsmethods", "svm_saved_model.joblib"
        ),
    ) -> None:
        """
        Use the regex and machine learning to classify urls.
        Args:
        model_path str: default: <component-dir>/svm_saved_model.joblib

        Returns URLClassifier: Instance with an SVM model loaded or only regex if not found
        """
        logging.info("Initializing URLClassifier...")
        try:
            self.svm: Optional[URLSSVMClassifier] = URLSSVMClassifier(model_path)
            logging.info(f"Loaded SVM model successfully from {model_path}")
        except Exception as e:
            logging.warning(f"Could not load SVM model from {model_path}: {e}")
            self.svm = None

    @staticmethod
    def classify_url_rule_based(url: str) -> Optional[str]:
        """Classifies a URL based on predefined regex patterns.

        Args:
          url: The URL to classify.

        Returns:
          A string representing the detected category (e.g., 'career', 'news', 'main'),
          or None if no category matches.
        """
        for category, patterns in URLClassifier.CATEGORY_PATTERNS.items():
            for pattern in patterns:
                # search regex with defined patterns, upper and lower case
                if re.search(pattern, url, re.IGNORECASE):
                    logging.info(
                        f"Regex match: category={category}, pattern={pattern}, url={url}"
                    )
                    return category
        logging.info("No URL category matches")
        return None

    def classify_url_all_methods(self, page: Dict) -> Optional[str] | None:
        """Classifies a page using rule-based and SVM-based methods.

        This method applies:
          1. Regex-based classification.
          2. SVM-based classification (if available).

        Args:
          page: A dictionary containing the page data, including the 'url' and optionally text content.

        Returns: str: predicted category label or None if no label is predicted.
        """
        url = normalize_url(page.get("url", ""))
        if url:
            label = self.classify_url_rule_based(url)
            # check if a label is created for the page
            if label:
                logging.info(f"URL: {url} classified using regex as '{label}'")
                return label
            text = cut_text_snippet(page)
            # fallback to a pretrained model
            logging.info("Falling back to the pretrained rule-based method")
            if self.svm is not None:
                pred = self.svm.predict(text, url)
                margin = self.svm.decision_margin(text, url)
                # the defined margin for decision is 0.5
                if margin >= self.DECISION_MARGIN:
                    logging.info(f"Classified with SVM as '{pred}' margin={margin:.2f}")
                    return pred
        logging.info("No URL was found to classify")
        return None
