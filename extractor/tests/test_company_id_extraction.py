import unittest
from unittest.mock import ANY, AsyncMock, patch

from extractor.extractor.company_id_extraction import get_company_id_by_tax_no


class TestCompanyIdExtraction(unittest.TestCase):
    @patch("extractor.extractor.company_id_extraction.requests.post")
    def test_get_company_id_by_tax_no_success(self, mock_post: AsyncMock) -> None:
        """Should fail if a successful response does not contain a tax number.

        Args:
            mock_post: A mock override of the POST request

        Returns:
            None
        """
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"cid": "mock-cid"}

        actual = get_company_id_by_tax_no("123")

        self.assertEqual(actual, "mock-cid")

        # Check if the request was successful.
        mock_post.assert_called_once_with(
            ANY,  # independent from urls
            json={"tax_no": "123"},
            timeout=10,
        )

        # check API endpoint
        called_url = mock_post.call_args[0][0]
        self.assertTrue(called_url.endswith("/data/company/search/id_by_tax_no"))

    @patch("extractor.extractor.company_id_extraction.requests.post")
    def test_get_company_id_by_tax_no_failure(self, mock_post: AsyncMock) -> None:
        """Should fail if tax_no not none on server error.

        Args:
            mock_post: A mock override of the POST request.

        Returns:
            None
        """
        # mock_post.return_value.raise_for_status.side_effect = Exception("Server error")
        mock_post.side_effect = Exception("Server AAAAA")
        result = get_company_id_by_tax_no("123")
        self.assertIsNone(result)
