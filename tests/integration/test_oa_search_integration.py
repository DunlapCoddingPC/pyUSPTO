"""
Integration tests for the USPTO Office Action Search API client.

This module contains integration tests that make real API calls to the USPTO
Office Action Search API. These tests are optional and are skipped by default
unless the ENABLE_INTEGRATION_TESTS environment variable is set to 'true'.

The tests use application 14339556, which has 8 office actions, and the
non-final rejection 00efb6cc483ed71b9cc1e9ca73880ae9 of that application.
"""

import os
from datetime import date
from typing import Any

import pytest

from pyUSPTO.clients import OASearchClient
from pyUSPTO.config import USPTOConfig
from pyUSPTO.exceptions import USPTOApiNotFoundError
from pyUSPTO.models.oa_search import (
    OASearchDownloadResponse,
    OASearchRecord,
    OASearchResponse,
)

# Import shared fixtures
from tests.integration.conftest import TEST_DOWNLOAD_DIR

# Skip all tests in this module unless ENABLE_INTEGRATION_TESTS is set to 'true'
pytestmark = pytest.mark.skipif(
    os.environ.get("ENABLE_INTEGRATION_TESTS", "").lower() != "true",
    reason="Integration tests are disabled. Set ENABLE_INTEGRATION_TESTS=true to enable.",
)

APPLICATION_NUMBER = "14339556"
RECORD_ID = "00efb6cc483ed71b9cc1e9ca73880ae9"
UNKNOWN_RECORD_ID = "00000000000000000000000000000000"
INVENTION_TITLE = (
    "PEROXYCARBOXYLIC ACID COMPOSITIONS SUITABLE FOR INLINE OPTICAL "
    "OR CONDUCTIVITY MONITORING"
)

# The office actions of application 14339556 in submissionDate asc order.
OFFICE_ACTION_IDS = [
    "51a99092698862e64446344c00beb3a7",  # CTNF 2014-09-30
    "0c02d49c1dd0846ddf1bdf1c4cec6979",  # CTFR 2015-03-04
    "799b98a860389790937e166b85e57754",  # CTNF 2015-06-09
    "2252dbb184af7fa841c96b43f5317b96",  # CTFR 2015-11-06
    "00efb6cc483ed71b9cc1e9ca73880ae9",  # CTNF 2016-03-01
    "e1ddc941bf0052cc7379e820390e0ea1",  # CTFR 2016-07-20
    "04ef02f2a76e276f429eca38d9637a27",  # NOA 2016-10-25
    "bb228320cc334f32123576926035502e",  # M327 2016-11-21
]

# The first 500 characters of the office action text of RECORD_ID start here.
# Two spaces follow "pre-AIA".
RECORD_TEXT_PREFIX = (
    "The present application is being examined under the pre-AIA  "
    "first to invent provisions. \nDETAILED ACTION\nContinued Exam"
)
FULL_TEXT_PREFIX = (
    "The present application is being examined under the pre-AIA  "
    "first to invent provisions. \nDETAILED ACTION\nContinued Examination "
    "Under 37 CFR 1.114"
)

CSV_HEADER = (
    "officeActionRecordIdentifier,applicationNumberText,documentCode,"
    "documentCodeDescriptionText,submissionDate,groupArtUnitNumber,patentNumber"
)


@pytest.fixture(scope="module")
def oa_search_client(config: USPTOConfig) -> OASearchClient:
    """
    Create an OASearchClient instance for integration tests.

    Uses module scope to reuse the same client for all tests in the module,
    reducing overhead from creating multiple client instances.

    Args:
        config: The configuration instance

    Returns:
        OASearchClient: A client instance
    """
    return OASearchClient(config=config)


class TestOASearchIntegration:
    """Integration tests for the OASearchClient."""

    def test_get_record_by_id(self, oa_search_client: OASearchClient) -> None:
        """Test getting one office action record by ID returns every field."""
        record = oa_search_client.get_record_by_id(RECORD_ID)

        assert isinstance(record, OASearchRecord)
        assert record.office_action_record_identifier == RECORD_ID
        assert record.application_number_text == APPLICATION_NUMBER
        assert record.patent_number == "9585397"
        assert record.document_code == "CTNF"
        assert record.document_code_description_text == "Non-Final Rejections"
        assert record.obsolete_document_identifier == "IL40IWZVRXEAPX2"
        assert record.filing_date == date(2014, 7, 24)
        assert record.submission_date == date(2016, 3, 1)
        assert record.group_art_unit_number == 1671
        assert record.invention_title == INVENTION_TITLE
        assert record.rejection_type_bag == ["103", "DoublePatent"]
        assert record.public_status_indicator is True
        assert len(record.office_action_text) == 500
        assert record.office_action_text.startswith(RECORD_TEXT_PREFIX)

    def test_search_by_application_number(
        self, oa_search_client: OASearchClient
    ) -> None:
        """Test a search by application number returns its 8 office actions in order."""
        response = oa_search_client.search(
            application_number_q=APPLICATION_NUMBER, sort="submissionDate asc"
        )

        assert isinstance(response, OASearchResponse)
        assert response.count == 8
        assert [
            r.office_action_record_identifier for r in response.office_action_data_bag
        ] == OFFICE_ACTION_IDS

    @pytest.mark.parametrize(
        ("filter_kwargs", "expected_count"),
        [
            pytest.param({"patent_number_q": "9585397"}, 8, id="patent-number"),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "document_code_q": ["CTNF", "CTFR"],
                },
                6,
                id="document-code-list",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "filters": "documentCode CTNF",
                },
                3,
                id="filters-pass-through",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "rejection_type_q": ["DoublePatent", "101"],
                },
                6,
                id="rejection-type-list",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "group_art_unit_number_q": 1671,
                },
                8,
                id="group-art-unit",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "submission_date_from_q": "2016-01-01",
                },
                4,
                id="submission-date-from",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "filing_date_to_q": "2014-07-24",
                },
                8,
                id="filing-date-to",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "office_action_text_q": "double patenting",
                },
                7,
                id="office-action-text",
            ),
            pytest.param(
                {
                    "application_number_q": APPLICATION_NUMBER,
                    "invention_title_q": INVENTION_TITLE,
                },
                8,
                id="invention-title",
            ),
        ],
    )
    def test_search_convenience_filters(
        self,
        oa_search_client: OASearchClient,
        filter_kwargs: dict[str, Any],
        expected_count: int,
    ) -> None:
        """Test each convenience filter, and the filters pass-through, matches live."""
        response = oa_search_client.search(**filter_kwargs)

        assert response.count == expected_count

    def test_search_post_body(self, oa_search_client: OASearchClient) -> None:
        """Test a POST search honors the nested pagination in the body."""
        response = oa_search_client.search(
            post_body={
                "q": f"applicationNumberText:{APPLICATION_NUMBER}",
                "sort": [{"field": "submissionDate", "order": "asc"}],
                "pagination": {"offset": 0, "limit": 2},
            }
        )

        assert response.count == 8
        assert [
            r.office_action_record_identifier for r in response.office_action_data_bag
        ] == OFFICE_ACTION_IDS[:2]

    def test_paginate(self, oa_search_client: OASearchClient) -> None:
        """Test pagination yields the 8 office actions in order across 3 pages."""
        records = list(
            oa_search_client.paginate(
                application_number_q=APPLICATION_NUMBER,
                sort="submissionDate asc",
                limit=3,
            )
        )

        assert [r.office_action_record_identifier for r in records] == (
            OFFICE_ACTION_IDS
        )

    def test_get_office_action_text(self, oa_search_client: OASearchClient) -> None:
        """Test the full office action text decodes as UTF-8."""
        text = oa_search_client.get_office_action_text(RECORD_ID)

        assert len(text) == 12855
        assert text.startswith(FULL_TEXT_PREFIX)
        assert "§" in text
        assert "â\x80" not in text

    def test_download_office_action_text(
        self, oa_search_client: OASearchClient
    ) -> None:
        """Test the office action text saves as <id>.txt with the raw bytes."""
        file_path = oa_search_client.download_office_action_text(
            RECORD_ID, destination=TEST_DOWNLOAD_DIR
        )

        assert file_path.endswith(f"{RECORD_ID}.txt")
        assert os.path.getsize(file_path) == 12873

    def test_download_search_results_json(
        self, oa_search_client: OASearchClient
    ) -> None:
        """Test a JSON download returns the requested page of two records."""
        download = oa_search_client.download_search_results(
            format="json",
            application_number_q=APPLICATION_NUMBER,
            sort="submissionDate asc",
            fields="officeActionRecordIdentifier,submissionDate",
            offset=2,
            limit=2,
        )

        assert isinstance(download, OASearchDownloadResponse)
        assert [
            (r.office_action_record_identifier, r.submission_date)
            for r in download.office_actions_data
        ] == [
            ("799b98a860389790937e166b85e57754", date(2015, 6, 9)),
            ("2252dbb184af7fa841c96b43f5317b96", date(2015, 11, 6)),
        ]

    def test_download_search_results_json_with_filters(
        self, oa_search_client: OASearchClient
    ) -> None:
        """Test a filtered JSON download returns the 3 non-final rejections in order."""
        download = oa_search_client.download_search_results(
            format="json",
            application_number_q=APPLICATION_NUMBER,
            filters="documentCode CTNF",
            sort="submissionDate asc",
        )

        assert isinstance(download, OASearchDownloadResponse)
        assert [
            r.office_action_record_identifier for r in download.office_actions_data
        ] == [
            "51a99092698862e64446344c00beb3a7",
            "799b98a860389790937e166b85e57754",
            "00efb6cc483ed71b9cc1e9ca73880ae9",
        ]

    def test_download_search_results_csv(
        self, oa_search_client: OASearchClient
    ) -> None:
        """Test a CSV download saves a header line and one line per office action."""
        file_path = oa_search_client.download_search_results(
            format="csv",
            application_number_q=APPLICATION_NUMBER,
            sort="submissionDate asc",
            destination=TEST_DOWNLOAD_DIR,
        )

        with open(file_path, encoding="utf-8") as f:
            lines = f.read().splitlines()

        assert len(lines) == 9
        assert lines[0] == CSV_HEADER
        assert lines[1] == (
            "51a99092698862e64446344c00beb3a7,14339556,CTNF,"
            "Non-Final Rejections,2014-09-30,1671,9585397"
        )

    def test_unknown_id_raises(self, oa_search_client: OASearchClient) -> None:
        """Test an unknown record ID raises a not-found error on both lookups."""
        with pytest.raises(USPTOApiNotFoundError):
            oa_search_client.get_record_by_id(UNKNOWN_RECORD_ID)

        with pytest.raises(USPTOApiNotFoundError):
            oa_search_client.get_office_action_text(UNKNOWN_RECORD_ID)
