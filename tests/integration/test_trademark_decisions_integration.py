"""
Integration tests for the USPTO Trademark Decisions and Proceedings API client.

This module contains integration tests that make real API calls to the USPTO
Trademark Decisions and Proceedings API. These tests are optional and are
skipped by default unless the ENABLE_INTEGRATION_TESTS environment variable is
set to 'true'.

The tests use serial number 86853515, which has 4 records, and one record of
each decision category. Record values were verified live on 2026-11-18.
"""

import csv
import os
from datetime import date
from typing import Any

import pytest

from pyUSPTO.clients import TrademarkDecisionsClient
from pyUSPTO.config import USPTOConfig
from pyUSPTO.exceptions import USPTOApiNotFoundError
from pyUSPTO.models.trademark_decisions import TrademarkDecisionResponse

# Import shared fixtures
from tests.integration.conftest import TEST_DOWNLOAD_DIR

# Skip all tests in this module unless ENABLE_INTEGRATION_TESTS is set to 'true'
pytestmark = pytest.mark.skipif(
    os.environ.get("ENABLE_INTEGRATION_TESTS", "").lower() != "true",
    reason="Integration tests are disabled. Set ENABLE_INTEGRATION_TESTS=true to enable.",
)

ER_ID = "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed"
PTD_ID = "2411372ced3ebb44a735642951e9e3b927ae127e156374cf19c4db957e8ba433"
ADMIN_ID = "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b"
SERIAL_NUMBER = 86853515

# The 4 records of serial 86853515, in SERIAL_SORT order.
SERIAL_IDS = [
    "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed",
    "849017ca8b54a20ee89a2748aa49ec98af4821419cb0dd15b3635990a0428dd2",
    "84fb0f4a2ccb648d275dbe12ce051f47fdd492065c0eba1462055897fa75acbc",
    "a9fc9ddd4d3a82dadf4289d505b71fcd84003ed24c87b062f065480bbeb28e35",
]
SERIAL_SORT = [
    "decisionActionDate asc",
    "fileSize asc",
    "petitionNumber asc",
    "serialNumber asc",
    "partyName asc",
    "documentTypeDescriptionText asc",
]

ER_OCR_PREFIX = (
    "PTO-2312\nApproved for use through 12/31/2024. OMB 0651-0086\n"
)

EXPECTED_RECORDS: dict[str, dict[str, Any]] = {
    ER_ID: {
        "decision_proceeding_category": "ExpungReexam",
        "serial_number": 86853515,
        "registration_number": 5367228,
        "petition_number": "2023-100276E",
        "mark_literal_text": "HUAWEI P15",
        "registrant_name": "Huawei Technologies Co., Ltd.",
        "registrant_citizenship_country_name": "CHINA",
        "petitioner_name": "Knobbe Martens Olson & Bear, LLP",
        "proceeding_type_category": "EXPUNGEMENT",
        "filing_basis": "44(e)",
        "document_type_description_text": "PETITION FOR EXPUNGEMENT RECEIVED\xa0",
        "decision_action_date": date(2023, 1, 2),
        "file_name": "TRR20230102154214036790.pdf",
        "file_size": 36483,
        "initiated_by_director_indicator": False,
        "precedential_indicator": False,
        "textract_status": "SUCCEEDED",
        "document_uri": (
            "https://tsdr.uspto.gov/#caseNumber=86853515&caseSearchType="
            "US_APPLICATION&caseType=DEFAULT&searchType=documentSearch"
        ),
        "file_download_uri": None,
    },
    PTD_ID: {
        "decision_proceeding_category": "PetitionsToDirector",
        "serial_number": 86694447,
        "registration_number": 4972110,
        "petition_number": "PDIR-2023-000004",
        "party_name": "James Phan Nancy D. Phan",
        "mark_literal_text": "RIDGES CHURRO BAR",
        "document_type_description_text": "PETITION TO DIRECTOR - GRANTED",
        "decision_action_date": date(2023, 7, 26),
        "file_name": "PDR20230725034523795113.pdf",
        "file_size": 1,
        "precedential_indicator": False,
        "textract_status": "FAILED",
        "ocr_search_text": None,
        "file_download_uri": None,
    },
    ADMIN_ID: {
        "decision_proceeding_category": "Administrative",
        "party_name": "In re Jerome Eady, Jr.",
        "document_type_description_text": "Show-cause",
        "decision_action_date": date(2023, 1, 17),
        "file_name": "tm-show-cause-order-jerome-eady-redacted.pdf",
        "file_size": 1700,
        "initiated_by_director_indicator": False,
        "precedential_indicator": False,
        "delete_indicator": False,
        "textract_status": "Complete",
        "file_download_uri": (
            "https://api.uspto.gov/api/v1/trademark/decision-proceeding/file/"
            "proceedings-decisions/"
            "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b.pdf"
        ),
    },
}


@pytest.fixture(scope="module")
def trademark_decisions_client(config: USPTOConfig) -> TrademarkDecisionsClient:
    """
    Create a TrademarkDecisionsClient instance for integration tests.

    Uses module scope to reuse the same client for all tests in the module.

    Args:
        config: The configuration instance

    Returns:
        TrademarkDecisionsClient: A client instance
    """
    return TrademarkDecisionsClient(config=config)


class TestTrademarkDecisionsIntegration:
    """Integration tests for the TrademarkDecisionsClient."""

    @pytest.mark.parametrize("document_identifier", [ER_ID, PTD_ID, ADMIN_ID])
    def test_get_decision_by_id(
        self,
        trademark_decisions_client: TrademarkDecisionsClient,
        document_identifier: str,
    ) -> None:
        """Test each category's record returns every verified field exactly."""
        decision = trademark_decisions_client.get_decision_by_id(document_identifier)

        assert decision.document_identifier == document_identifier
        actual = {
            name: getattr(decision, name)
            for name in EXPECTED_RECORDS[document_identifier]
        }
        assert actual == EXPECTED_RECORDS[document_identifier]

    def test_get_decision_by_id_ocr_text(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test the ExpungReexam record's OCR text is cut to 503 characters."""
        decision = trademark_decisions_client.get_decision_by_id(ER_ID)

        assert len(decision.ocr_search_text) == 503
        assert decision.ocr_search_text.startswith(ER_OCR_PREFIX)

    def test_search_by_serial_number(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test a serial number search returns its 4 records in sort order."""
        response = trademark_decisions_client.search_decisions(
            serial_number_q=SERIAL_NUMBER, sort=SERIAL_SORT
        )

        assert isinstance(response, TrademarkDecisionResponse)
        assert response.count == 4
        assert [
            d.document_identifier for d in response.trademark_decisions_data_bag
        ] == SERIAL_IDS

    @pytest.mark.parametrize(
        ("kwargs", "expected_count"),
        [
            ({"serial_number_q": [86853515, 86694447]}, 5),
            ({"serial_number_q": SERIAL_NUMBER, "registration_number_q": 5367228}, 4),
            (
                {"serial_number_q": SERIAL_NUMBER, "petition_number_q": "2023-100276E"},
                4,
            ),
            ({"petition_number_q": "PDIR-2023-000004"}, 1),
            (
                {
                    "serial_number_q": SERIAL_NUMBER,
                    "decision_proceeding_category_q": "ExpungReexam",
                },
                4,
            ),
            (
                {
                    "serial_number_q": SERIAL_NUMBER,
                    "proceeding_type_category_q": "EXPUNGEMENT",
                },
                4,
            ),
            ({"serial_number_q": SERIAL_NUMBER, "filing_basis_q": "44(e)"}, 4),
            (
                {
                    "serial_number_q": SERIAL_NUMBER,
                    "document_type_q": "NOTICE OF TERMINATION ISSUED - EXPUNGEMENT",
                },
                1,
            ),
            ({"serial_number_q": SERIAL_NUMBER, "mark_q": "HUAWEI P15"}, 4),
            (
                {
                    "serial_number_q": SERIAL_NUMBER,
                    "registrant_name_q": "Huawei Technologies Co., Ltd.",
                },
                4,
            ),
            (
                {
                    "serial_number_q": SERIAL_NUMBER,
                    "petitioner_name_q": "Knobbe Martens Olson & Bear, LLP",
                },
                4,
            ),
            ({"serial_number_q": SERIAL_NUMBER, "registrant_country_q": "CHINA"}, 4),
            ({"serial_number_q": SERIAL_NUMBER, "ocr_text_q": "Huawei"}, 4),
            (
                {
                    "party_name_q": "In re Jerome Eady, Jr.",
                    "decision_proceeding_category_q": "Administrative",
                },
                2,
            ),
            (
                {
                    "serial_number_q": SERIAL_NUMBER,
                    "decision_date_from_q": "2023-09-01",
                    "decision_date_to_q": "2023-09-30",
                },
                2,
            ),
            (
                {"serial_number_q": SERIAL_NUMBER, "decision_date_from_q": "2023-05-01"},
                3,
            ),
            (
                {"serial_number_q": SERIAL_NUMBER, "decision_date_to_q": "2023-01-02"},
                1,
            ),
            ({"serial_number_q": SERIAL_NUMBER, "precedential_q": False}, 4),
            ({"serial_number_q": SERIAL_NUMBER, "initiated_by_director_q": False}, 4),
        ],
    )
    def test_convenience_filters(
        self,
        trademark_decisions_client: TrademarkDecisionsClient,
        kwargs: dict[str, Any],
        expected_count: int,
    ) -> None:
        """Test each convenience filter returns the verified number of records."""
        response = trademark_decisions_client.search_decisions(**kwargs)

        assert response.count == expected_count

    def test_search_post_body(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test a POST search returns the first page of two records."""
        response = trademark_decisions_client.search_decisions(
            post_body={
                "q": "serialNumber:86853515",
                "sort": [
                    {"field": "decisionActionDate", "order": "asc"},
                    {"field": "fileSize", "order": "asc"},
                    {"field": "documentTypeDescriptionText", "order": "asc"},
                ],
                "pagination": {"offset": 0, "limit": 2},
            }
        )

        assert response.count == 4
        assert [
            d.document_identifier for d in response.trademark_decisions_data_bag
        ] == SERIAL_IDS[:2]

    def test_paginate_decisions(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test paging one record at a time yields the 4 records in order."""
        decisions = list(
            trademark_decisions_client.paginate_decisions(
                serial_number_q=SERIAL_NUMBER, sort="decisionActionDate asc", limit=1
            )
        )

        assert [d.document_identifier for d in decisions] == SERIAL_IDS

    def test_download_decisions_json(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test a JSON download returns the requested page of two records."""
        download = trademark_decisions_client.download_decisions(
            format="json",
            serial_number_q=SERIAL_NUMBER,
            sort=SERIAL_SORT,
            offset=1,
            limit=2,
        )

        assert isinstance(download, TrademarkDecisionResponse)
        assert download.count == 2
        assert [
            d.document_identifier for d in download.trademark_decisions_data_bag
        ] == SERIAL_IDS[1:3]

    def test_download_decisions_csv(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test a CSV download saves one row per record of the serial number."""
        file_path = trademark_decisions_client.download_decisions(
            format="csv",
            serial_number_q=SERIAL_NUMBER,
            sort=SERIAL_SORT,
            destination=TEST_DOWNLOAD_DIR,
        )

        assert isinstance(file_path, str)
        with open(file_path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        assert len(rows) == 4
        assert {row["documentIdentifier"] for row in rows} == set(SERIAL_IDS)

    def test_download_decision_document(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test the Administrative PDF saves under the identifier name."""
        decision = trademark_decisions_client.get_decision_by_id(ADMIN_ID)

        file_path = trademark_decisions_client.download_decision_document(
            decision, destination=TEST_DOWNLOAD_DIR
        )

        assert os.path.basename(file_path) == f"{ADMIN_ID}.pdf"
        assert os.path.getsize(file_path) == 1740872

    def test_download_decision_document_without_file_raises(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test an ExpungReexam record has no PDF to download."""
        decision = trademark_decisions_client.get_decision_by_id(ER_ID)

        with pytest.raises(ValueError, match="no file_download_uri"):
            trademark_decisions_client.download_decision_document(decision)

    def test_unknown_id_raises(
        self, trademark_decisions_client: TrademarkDecisionsClient
    ) -> None:
        """Test an unknown document identifier raises a not-found error."""
        with pytest.raises(USPTOApiNotFoundError):
            trademark_decisions_client.get_decision_by_id("0" * 64)
