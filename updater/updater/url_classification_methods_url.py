import re
from typing import Dict, Optional, List
from .preprocessing import cut_text_snippet, normalize_url
from updater.updater.classificationsmethods.train_svm_for_url import URLSSVMClassifier
import os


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

    # initialise trained model
    def __init__(
        self,
        model_path: str = os.path.join(
            BASE_DIR, "classificationsmethods", "svm_saved_model.joblib"
        ),
    ):
        """
        Use the regex and machine learning to classify urls.
        Args:
        model_path str: default: ´<component-dir>/svm_saved_model.joblib´

        Returns:
        URLClassifier: Instance with an SVM model loaded or only regex if not found
        """
        try:
            self.svm: Optional[URLSSVMClassifier] = URLSSVMClassifier(model_path)
        except Exception:
            self.svm = None

    @staticmethod
    def classify_url_rule_based(url: str) -> Optional[str]:
        """
        Use Regex to classify urls by searching for word matches.
        Args: url str: the URL to classify.

        Returns: str: one of the categories defined in CATEGORY_PATTERNS,
        or None.
        """
        for category, patterns in URLClassifier.CATEGORY_PATTERNS.items():
            for pattern in patterns:
                # search regex with defined patterns, upper and lower case
                if re.search(pattern, url, re.IGNORECASE):
                    return category

        return None

    def classify_url_all_methods(self, page: Dict) -> Optional[str] | None:
        """
        Apply the different classification methods to a page.
        1. regex
        2. svm
        Args:
            page dict: Dict with page content and url.

        Returns: str: predicted category label or None if no label is predicted.
        """
        url = normalize_url(page.get("url", ""))
        if url:
            label = self.classify_url_rule_based(url)
            # check if label is created for page
            if label:
                return label
            text = cut_text_snippet(page)
            # Fallback to a pretrained model
            if self.svm is not None:
                pred = self.svm.predict(text, url)
                margin = self.svm.decision_margin(text, url)
                # defined margin for decision is 0.5
                if margin >= 0.5:
                    return pred
        return None

    def classify_pages(self, pages: List[Dict]) -> List[Optional[str]]:
        """
        Classify every page dict in *pages*.
        Args: pages list: list of page dicts.
        Returns: list: list of predicted labels for each page.
        """
        return [self.classify_url_all_methods(p) for p in pages]
