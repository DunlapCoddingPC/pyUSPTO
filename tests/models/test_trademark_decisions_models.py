"""Tests for the trademark_decisions models.

This module contains tests for all classes in pyUSPTO.models.trademark_decisions.
The fixtures are live API records saved on 2026-11-18.
"""

import json
import warnings
from datetime import UTC, date, datetime
from typing import Any

import pytest

from pyUSPTO.models.trademark_decisions import (
    TrademarkDecision,
    TrademarkDecisionResponse,
)
from pyUSPTO.warnings import USPTODateParseWarning

ER_OCR_SEARCH_TEXT = (
    "PTO-2312\n"
    "Approved for use through 12/31/2024. OMB 0651-0086\n"
    "U.S. Patent and Trademark Office; U.S. DEPARTMENT OF COMMERCE\n"
    "Under the Paperwork Reduction Act of 1995, no persons are required to "
    "respond to a collection of information unless it contains a valid OMB "
    "control number\n"
    "Petition for Expungement or Reexamination form\n"
    "The table below presents the data as entered.\n"
    "Input Field\n"
    "Entered\n"
    "REGISTRATION NUMBER\n"
    "5367228\n"
    "PETITION NUMBER\n"
    "2023-100276\n"
    "Expungement: The mark is registered under sections 1, ..."
)

ADMIN_OCR_SEARCH_TEXT = (
    "ANDCanUnited States Patent and Trademark OfficeOffice of the Commissioner "
    "for TrademarksHOMEMANDCONSUMEROFTo: Jerome Eady, Jr.January 17, 2023Via "
    "Email:In re Jerome Eady, Jr.SHOW CAUSE ORDERDear Mr. Eady:The United "
    'States Patent and Trademark Office (USPTO) has evidence that you("Respondent")'
    " filed, or otherwise authorized the filing of, trademark applications "
    "withfalse, fictitious, or fraudulent information.The Director has "
    "authority to sanction those filing trademark submissions in violation o..."
)


@pytest.fixture
def er_record_dict() -> dict[str, Any]:
    """Provide the get-by-ID record for ExpungReexam 31f495511bad..."""
    return {
        "ocrSearchText": ER_OCR_SEARCH_TEXT,
        "fileName": "TRR20230102154214036790.pdf",
        "initiatedByDirectorIndicator": False,
        "serialNumber": 86853515,
        "lastModifiedDateTime": "2026-11-14T08:45:51",
        "petitionerName": "Knobbe Martens Olson & Bear, LLP",
        "petitionNumber": "2023-100276E",
        "proceedingTypeCategory": "EXPUNGEMENT",
        "textractStatus": "SUCCEEDED",
        "decisionProceedingCategory": "ExpungReexam",
        "registrantName": "Huawei Technologies Co., Ltd.",
        "registrantCitizenshipCountryName": "CHINA",
        "fileSize": 36483,
        "registrationNumber": 5367228,
        "precedentialIndicator": False,
        "documentTypeDescriptionText": "PETITION FOR EXPUNGEMENT RECEIVED\xa0",
        "filingBasis": "44(e)",
        "markLiteralText": "HUAWEI P15",
        "decisionActionDate": "2023-01-02",
        "documentURI": "https://tsdr.uspto.gov/#caseNumber=86853515&caseSearchType=US_APPLICATION&caseType=DEFAULT&searchType=documentSearch",
        "markImageURI": "https://tsdr.uspto.gov/img/86853515/tiny?6766972127",
        "documentIdentifier": "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed",
    }


@pytest.fixture
def ptd_record_dict() -> dict[str, Any]:
    """Provide the get-by-ID record for PetitionsToDirector 2411372ced3e..."""
    return {
        "fileName": "PDR20230725034523795113.pdf",
        "serialNumber": 86694447,
        "lastModifiedDateTime": "2026-11-14T06:32:44",
        "petitionNumber": "PDIR-2023-000004",
        "textractStatus": "FAILED",
        "decisionProceedingCategory": "PetitionsToDirector",
        "fileSize": 1,
        "registrationNumber": 4972110,
        "partyName": "James Phan Nancy D. Phan",
        "precedentialIndicator": False,
        "documentTypeDescriptionText": "PETITION TO DIRECTOR - GRANTED",
        "markLiteralText": "RIDGES CHURRO BAR",
        "decisionActionDate": "2023-07-26",
        "documentURI": "https://tsdr.uspto.gov/#caseNumber=86694447&caseSearchType=US_APPLICATION&caseType=DEFAULT&searchType=documentSearch",
        "markImageURI": "https://tsdr.uspto.gov/img/86694447/tiny?9282173213",
        "documentIdentifier": "2411372ced3ebb44a735642951e9e3b927ae127e156374cf19c4db957e8ba433",
    }


@pytest.fixture
def admin_record_dict() -> dict[str, Any]:
    """Provide the get-by-ID record for Administrative 643277abad9b..."""
    return {
        "ocrSearchText": ADMIN_OCR_SEARCH_TEXT,
        "fileName": "tm-show-cause-order-jerome-eady-redacted.pdf",
        "initiatedByDirectorIndicator": False,
        "lastModifiedDateTime": "2026-11-13T17:12:30",
        "deleteIndicator": False,
        "textractStatus": "Complete",
        "decisionProceedingCategory": "Administrative",
        "fileSize": 1700,
        "partyName": "In re Jerome Eady, Jr.",
        "precedentialIndicator": False,
        "documentTypeDescriptionText": "Show-cause",
        "decisionActionDate": "2023-01-17",
        "documentIdentifier": "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b",
        "fileDownloadURI": "https://api.uspto.gov/api/v1/trademark/decision-proceeding/file/proceedings-decisions/643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b.pdf",
    }


@pytest.fixture
def by_id_envelope(er_record_dict: dict[str, Any]) -> dict[str, Any]:
    """Provide the get-by-ID response for 31f495511bad... (bag as one object)."""
    return {
        "count": 1,
        "requestIdentifier": "ec1e9dbd-7e3e-4a34-91e1-64b3a4b47a36",
        "trademarkDecisionsDataBag": er_record_dict,
    }


@pytest.fixture
def search_envelope() -> dict[str, Any]:
    """Provide the first two records of the serial 86853515 search (bag as a list)."""
    return {
        "count": 4,
        "requestIdentifier": "e8d7d9c7-69ea-43aa-9530-3e73a0b37862",
        "trademarkDecisionsDataBag": [
            {
                "ocrSearchText": ER_OCR_SEARCH_TEXT,
                "fileName": "TRR20230102154214036790.pdf",
                "initiatedByDirectorIndicator": False,
                "serialNumber": 86853515,
                "lastModifiedDateTime": "2026-11-14T08:45:51",
                "petitionerName": "Knobbe Martens Olson & Bear, LLP",
                "petitionNumber": "2023-100276E",
                "proceedingTypeCategory": "EXPUNGEMENT",
                "decisionProceedingCategory": "ExpungReexam",
                "registrantName": "Huawei Technologies Co., Ltd.",
                "registrantCitizenshipCountryName": "CHINA",
                "fileSize": 36483,
                "registrationNumber": 5367228,
                "precedentialIndicator": False,
                "documentTypeDescriptionText": "PETITION FOR EXPUNGEMENT RECEIVED\xa0",
                "filingBasis": "44(e)",
                "markLiteralText": "HUAWEI P15",
                "decisionActionDate": "2023-01-02",
                "documentURI": "https://tsdr.uspto.gov/#caseNumber=86853515&caseSearchType=US_APPLICATION&caseType=DEFAULT&searchType=documentSearch",
                "markImageURI": "https://tsdr.uspto.gov/img/86853515/tiny?3564936278",
                "documentIdentifier": "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed",
            },
            {
                "ocrSearchText": ER_OCR_SEARCH_TEXT,
                "fileName": "TRR20230102154214036790.pdf",
                "initiatedByDirectorIndicator": False,
                "serialNumber": 86853515,
                "lastModifiedDateTime": "2026-11-14T07:18:19",
                "petitionerName": "Knobbe Martens Olson & Bear, LLP",
                "petitionNumber": "2023-100276E",
                "proceedingTypeCategory": "EXPUNGEMENT",
                "decisionProceedingCategory": "ExpungReexam",
                "registrantName": "Huawei Technologies Co., Ltd.",
                "registrantCitizenshipCountryName": "CHINA",
                "fileSize": 36483,
                "registrationNumber": 5367228,
                "precedentialIndicator": False,
                "documentTypeDescriptionText": "NOTICE OF INSTITUTION / OFFICE ACTION ISSUED - EXPUNGEMENT",
                "filingBasis": "44(e)",
                "markLiteralText": "HUAWEI P15",
                "decisionActionDate": "2023-05-01",
                "documentURI": "https://tsdr.uspto.gov/#caseNumber=86853515&caseSearchType=US_APPLICATION&caseType=DEFAULT&searchType=documentSearch",
                "markImageURI": "https://tsdr.uspto.gov/img/86853515/tiny?1381306031",
                "documentIdentifier": "849017ca8b54a20ee89a2748aa49ec98af4821419cb0dd15b3635990a0428dd2",
            },
        ],
    }


class TestTrademarkDecisionFromDict:
    """Tests for TrademarkDecision.from_dict."""

    def test_expung_reexam_record(self, er_record_dict: dict[str, Any]) -> None:
        decision = TrademarkDecision.from_dict(er_record_dict)

        assert decision.document_identifier == (
            "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed"
        )
        assert decision.decision_proceeding_category == "ExpungReexam"
        assert decision.decision_action_date == date(2023, 1, 2)
        assert decision.document_type_description_text == (
            "PETITION FOR EXPUNGEMENT RECEIVED\xa0"
        )
        assert decision.proceeding_type_category == "EXPUNGEMENT"
        assert decision.proceeding_number is None
        assert decision.petition_number == "2023-100276E"
        assert decision.investigation_number is None
        assert decision.serial_number == 86853515
        assert decision.registration_number == 5367228
        assert decision.mark_literal_text == "HUAWEI P15"
        assert decision.filing_basis == "44(e)"
        assert decision.registrant_name == "Huawei Technologies Co., Ltd."
        assert decision.registrant_citizenship_country_name == "CHINA"
        assert decision.petitioner_name == "Knobbe Martens Olson & Bear, LLP"
        assert decision.party_name is None
        assert decision.initiated_by_director_indicator is False
        assert decision.precedential_indicator is False
        assert decision.delete_indicator is None
        assert decision.file_name == "TRR20230102154214036790.pdf"
        assert decision.file_size == 36483
        assert decision.ocr_search_text == ER_OCR_SEARCH_TEXT
        assert len(decision.ocr_search_text) == 503
        assert decision.textract_status == "SUCCEEDED"
        assert decision.document_uri == (
            "https://tsdr.uspto.gov/#caseNumber=86853515&caseSearchType="
            "US_APPLICATION&caseType=DEFAULT&searchType=documentSearch"
        )
        assert decision.mark_image_uri == (
            "https://tsdr.uspto.gov/img/86853515/tiny?6766972127"
        )
        assert decision.file_download_uri is None
        assert decision.last_modified_date_time == datetime(
            2026, 11, 14, 13, 45, 51, tzinfo=UTC
        )

    def test_petitions_to_director_record(
        self, ptd_record_dict: dict[str, Any]
    ) -> None:
        decision = TrademarkDecision.from_dict(ptd_record_dict)

        assert decision.document_identifier == (
            "2411372ced3ebb44a735642951e9e3b927ae127e156374cf19c4db957e8ba433"
        )
        assert decision.decision_proceeding_category == "PetitionsToDirector"
        assert decision.decision_action_date == date(2023, 7, 26)
        assert decision.document_type_description_text == (
            "PETITION TO DIRECTOR - GRANTED"
        )
        assert decision.proceeding_type_category is None
        assert decision.petition_number == "PDIR-2023-000004"
        assert decision.serial_number == 86694447
        assert decision.registration_number == 4972110
        assert decision.mark_literal_text == "RIDGES CHURRO BAR"
        assert decision.filing_basis is None
        assert decision.registrant_name is None
        assert decision.petitioner_name is None
        assert decision.party_name == "James Phan Nancy D. Phan"
        assert decision.initiated_by_director_indicator is None
        assert decision.precedential_indicator is False
        assert decision.delete_indicator is None
        assert decision.file_name == "PDR20230725034523795113.pdf"
        assert decision.file_size == 1
        assert decision.ocr_search_text is None
        assert decision.textract_status == "FAILED"
        assert decision.document_uri == (
            "https://tsdr.uspto.gov/#caseNumber=86694447&caseSearchType="
            "US_APPLICATION&caseType=DEFAULT&searchType=documentSearch"
        )
        assert decision.mark_image_uri == (
            "https://tsdr.uspto.gov/img/86694447/tiny?9282173213"
        )
        assert decision.file_download_uri is None
        assert decision.last_modified_date_time == datetime(
            2026, 11, 14, 11, 32, 44, tzinfo=UTC
        )

    def test_administrative_record(self, admin_record_dict: dict[str, Any]) -> None:
        decision = TrademarkDecision.from_dict(admin_record_dict)

        assert decision.document_identifier == (
            "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b"
        )
        assert decision.decision_proceeding_category == "Administrative"
        assert decision.decision_action_date == date(2023, 1, 17)
        assert decision.document_type_description_text == "Show-cause"
        assert decision.serial_number is None
        assert decision.registration_number is None
        assert decision.party_name == "In re Jerome Eady, Jr."
        assert decision.initiated_by_director_indicator is False
        assert decision.precedential_indicator is False
        assert decision.delete_indicator is False
        assert decision.file_name == "tm-show-cause-order-jerome-eady-redacted.pdf"
        assert decision.file_size == 1700
        assert decision.ocr_search_text == ADMIN_OCR_SEARCH_TEXT
        assert len(decision.ocr_search_text) == 503
        assert decision.textract_status == "Complete"
        assert decision.document_uri is None
        assert decision.mark_image_uri is None
        assert decision.file_download_uri == (
            "https://api.uspto.gov/api/v1/trademark/decision-proceeding/file/"
            "proceedings-decisions/"
            "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b.pdf"
        )
        assert decision.last_modified_date_time == datetime(
            2026, 11, 13, 22, 12, 30, tzinfo=UTC
        )

    def test_proceeding_and_investigation_numbers(self) -> None:
        decision = TrademarkDecision.from_dict(
            {
                "documentIdentifier": "x",
                "proceedingNumber": "P-1",
                "investigationNumber": 42,
            }
        )

        assert decision.proceeding_number == "P-1"
        assert decision.investigation_number == 42

    def test_minimal(self) -> None:
        decision = TrademarkDecision.from_dict({"documentIdentifier": "x"})

        assert decision == TrademarkDecision(document_identifier="x")

    def test_empty_dict(self) -> None:
        decision = TrademarkDecision.from_dict({})

        assert decision.document_identifier == ""
        assert decision.decision_action_date is None
        assert decision.last_modified_date_time is None

    def test_bad_decision_action_date(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", USPTODateParseWarning)
            decision = TrademarkDecision.from_dict(
                {"documentIdentifier": "x", "decisionActionDate": "not-a-date"}
            )

        assert decision.decision_action_date is None


class TestTrademarkDecisionToDict:
    """Tests for TrademarkDecision.to_dict."""

    def test_expung_reexam_round_trip(self, er_record_dict: dict[str, Any]) -> None:
        assert TrademarkDecision.from_dict(er_record_dict).to_dict() == er_record_dict

    def test_petitions_to_director_round_trip(
        self, ptd_record_dict: dict[str, Any]
    ) -> None:
        assert (
            TrademarkDecision.from_dict(ptd_record_dict).to_dict() == ptd_record_dict
        )

    def test_administrative_round_trip(self, admin_record_dict: dict[str, Any]) -> None:
        assert (
            TrademarkDecision.from_dict(admin_record_dict).to_dict()
            == admin_record_dict
        )

    def test_false_values_kept(self) -> None:
        result = TrademarkDecision(
            document_identifier="x",
            initiated_by_director_indicator=False,
            precedential_indicator=False,
            delete_indicator=False,
        ).to_dict()

        assert result == {
            "documentIdentifier": "x",
            "initiatedByDirectorIndicator": False,
            "precedentialIndicator": False,
            "deleteIndicator": False,
        }

    def test_none_dropped(self) -> None:
        assert TrademarkDecision(document_identifier="x").to_dict() == {
            "documentIdentifier": "x"
        }


class TestTrademarkDecisionResponse:
    """Tests for TrademarkDecisionResponse."""

    def test_list_bag(self, search_envelope: dict[str, Any]) -> None:
        response = TrademarkDecisionResponse.from_dict(search_envelope)

        assert response.count == 4
        assert response.request_identifier == "e8d7d9c7-69ea-43aa-9530-3e73a0b37862"
        assert [d.document_identifier for d in response.trademark_decisions_data_bag] == [
            "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed",
            "849017ca8b54a20ee89a2748aa49ec98af4821419cb0dd15b3635990a0428dd2",
        ]
        assert response.trademark_decisions_data_bag[1].decision_action_date == date(
            2023, 5, 1
        )

    def test_single_object_bag(self, by_id_envelope: dict[str, Any]) -> None:
        response = TrademarkDecisionResponse.from_dict(by_id_envelope)

        assert response.count == 1
        assert response.request_identifier == "ec1e9dbd-7e3e-4a34-91e1-64b3a4b47a36"
        assert len(response.trademark_decisions_data_bag) == 1
        assert response.trademark_decisions_data_bag[0].serial_number == 86853515

    def test_string_bag(self) -> None:
        response = TrademarkDecisionResponse.from_dict(
            {"count": 1, "trademarkDecisionsDataBag": "unexpected"}
        )

        assert response.trademark_decisions_data_bag == []

    def test_non_dict_items_skipped(self) -> None:
        response = TrademarkDecisionResponse.from_dict(
            {
                "count": 2,
                "trademarkDecisionsDataBag": [
                    "unexpected",
                    None,
                    {"documentIdentifier": "x"},
                ],
            }
        )

        assert response.trademark_decisions_data_bag == [
            TrademarkDecision(document_identifier="x")
        ]

    def test_empty_dict(self) -> None:
        response = TrademarkDecisionResponse.from_dict({})

        assert response.count == 0
        assert response.request_identifier is None
        assert response.trademark_decisions_data_bag == []
        assert response.raw_data is None

    def test_raw_data_only_when_requested(self, search_envelope: dict[str, Any]) -> None:
        without = TrademarkDecisionResponse.from_dict(search_envelope)
        with_raw = TrademarkDecisionResponse.from_dict(
            search_envelope, include_raw_data=True
        )

        assert without.raw_data is None
        assert with_raw.raw_data == json.dumps(search_envelope)

    def test_facets_ignored(self, search_envelope: dict[str, Any]) -> None:
        data = {
            **search_envelope,
            "facets": [
                {
                    "decisionProceedingCategory": [
                        {"value": "ExpungReexam", "count": 4}
                    ]
                }
            ],
        }

        response = TrademarkDecisionResponse.from_dict(data)

        assert "facets" not in response.to_dict()

    def test_to_dict_emits_bag_as_list(self, by_id_envelope: dict[str, Any]) -> None:
        result = TrademarkDecisionResponse.from_dict(by_id_envelope).to_dict()

        assert result == {
            "count": 1,
            "requestIdentifier": "ec1e9dbd-7e3e-4a34-91e1-64b3a4b47a36",
            "trademarkDecisionsDataBag": [by_id_envelope["trademarkDecisionsDataBag"]],
        }

    def test_to_dict_list_round_trip(self, search_envelope: dict[str, Any]) -> None:
        assert (
            TrademarkDecisionResponse.from_dict(search_envelope).to_dict()
            == search_envelope
        )
