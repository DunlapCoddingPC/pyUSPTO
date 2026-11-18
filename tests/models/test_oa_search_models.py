"""Tests for the oa_search models.

This module contains tests for all classes in pyUSPTO.models.oa_search.
"""

import json
import warnings
from datetime import UTC, date, datetime
from typing import Any

import pytest

from pyUSPTO.models.oa_search import (
    OASearchDownloadResponse,
    OASearchRecord,
    OASearchResponse,
)
from pyUSPTO.warnings import USPTODateParseWarning


@pytest.fixture
def sample_record_dict() -> dict[str, Any]:
    """Provide the record returned by get-by-ID for 00efb6cc483ed71b9cc1e9ca73880ae9."""
    return {
        "documentCode": "CTNF",
        "lastModifiedDateTime": "2026-10-07T23:17:43",
        "filingDate": "2014-07-24",
        "patentNumber": "9585397",
        "rejectionTypeBag": ["103", "DoublePatent"],
        "submissionDate": "2016-03-01",
        "groupArtUnitNumber": 1671,
        "applicationNumberText": "14339556",
        "inventionTitle": (
            "PEROXYCARBOXYLIC ACID COMPOSITIONS SUITABLE FOR INLINE OPTICAL "
            "OR CONDUCTIVITY MONITORING"
        ),
        "documentCodeDescriptionText": "Non-Final Rejections",
        "officeActionRecordIdentifier": "00efb6cc483ed71b9cc1e9ca73880ae9",
        "officeActionText": (
            "The present application is being examined under the pre-AIA  "
            "first to invent provisions. \nDETAILED ACTION\nContinued "
            "Examination Under 37 CFR 1.114\nA request for continued "
            "examination under 37 CFR 1.114, including the fee set forth in "
            "37 CFR 1.17(e), was filed in this application after final "
            "rejection.  Since this application is eligible for continued "
            "examination under 37 CFR 1.114, and the fee set forth in 37 CFR "
            "1.17(e) has been timely paid, the finality of the previous "
            "Office action has be ..."
        ),
        "obsoleteDocumentIdentifier": "IL40IWZVRXEAPX2",
        "publicStatusIndicator": True,
    }


@pytest.fixture
def sample_response_dict(sample_record_dict: dict[str, Any]) -> dict[str, Any]:
    """Provide the full get-by-ID envelope."""
    return {
        "count": 1,
        "requestIdentifier": "85705c81-a5c7-4e5d-9a63-4020946d4865",
        "officeActionDataBag": [sample_record_dict],
    }


@pytest.fixture
def sample_download_dict() -> dict[str, Any]:
    """Provide the first two records of the download for application 14339556."""
    return {
        "officeActionsData": [
            {
                "documentCode": "CTNF",
                "officeActionRecordIdentifier": "51a99092698862e64446344c00beb3a7",
                "patentNumber": "9585397",
                "submissionDate": "2014-09-30",
                "groupArtUnitNumber": 1671,
                "applicationNumberText": "14339556",
                "documentCodeDescriptionText": "Non-Final Rejections",
            },
            {
                "documentCode": "CTFR",
                "officeActionRecordIdentifier": "0c02d49c1dd0846ddf1bdf1c4cec6979",
                "patentNumber": "9585397",
                "submissionDate": "2015-03-04",
                "groupArtUnitNumber": 1671,
                "applicationNumberText": "14339556",
                "documentCodeDescriptionText": "Final Rejections",
            },
        ]
    }


class TestOASearchRecordFromDict:
    """Tests for OASearchRecord.from_dict method."""

    def test_from_dict_complete(self, sample_record_dict: dict[str, Any]) -> None:
        """Test from_dict with every field present."""
        record = OASearchRecord.from_dict(sample_record_dict)
        assert record.office_action_record_identifier == (
            "00efb6cc483ed71b9cc1e9ca73880ae9"
        )
        assert record.application_number_text == "14339556"
        assert record.patent_number == "9585397"
        assert record.document_code == "CTNF"
        assert record.document_code_description_text == "Non-Final Rejections"
        assert record.obsolete_document_identifier == "IL40IWZVRXEAPX2"
        assert record.filing_date == date(2014, 7, 24)
        assert record.submission_date == date(2016, 3, 1)
        assert record.group_art_unit_number == 1671
        assert record.invention_title == (
            "PEROXYCARBOXYLIC ACID COMPOSITIONS SUITABLE FOR INLINE OPTICAL "
            "OR CONDUCTIVITY MONITORING"
        )
        assert record.public_status_indicator is True
        assert record.rejection_type_bag == ["103", "DoublePatent"]
        assert record.office_action_text == sample_record_dict["officeActionText"]
        assert record.office_action_text is not None
        assert len(record.office_action_text) == 500
        assert record.office_action_text.endswith(" ...")
        assert record.last_modified_date_time == datetime(
            2026, 10, 8, 3, 17, 43, tzinfo=UTC
        )

    def test_from_dict_minimal(self) -> None:
        """Test from_dict with only the record identifier."""
        record = OASearchRecord.from_dict({"officeActionRecordIdentifier": "x"})
        assert record.office_action_record_identifier == "x"
        assert record.application_number_text is None
        assert record.patent_number is None
        assert record.document_code is None
        assert record.document_code_description_text is None
        assert record.obsolete_document_identifier is None
        assert record.filing_date is None
        assert record.submission_date is None
        assert record.group_art_unit_number is None
        assert record.invention_title is None
        assert record.public_status_indicator is None
        assert record.rejection_type_bag == []
        assert record.office_action_text is None
        assert record.last_modified_date_time is None

    def test_from_dict_empty(self) -> None:
        """Test from_dict with an empty dictionary."""
        record = OASearchRecord.from_dict({})
        assert record.office_action_record_identifier == ""
        assert record.rejection_type_bag == []

    def test_rejection_type_bag_not_a_list(self) -> None:
        """Test that a rejectionTypeBag given as a string becomes an empty list."""
        record = OASearchRecord.from_dict(
            {"officeActionRecordIdentifier": "x", "rejectionTypeBag": "103"}
        )
        assert record.rejection_type_bag == []

    def test_bad_filing_date(self) -> None:
        """Test that an unparseable filingDate becomes None."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", USPTODateParseWarning)
            record = OASearchRecord.from_dict(
                {"officeActionRecordIdentifier": "x", "filingDate": "not-a-date"}
            )
        assert record.filing_date is None


class TestOASearchRecordToDict:
    """Tests for OASearchRecord.to_dict method."""

    def test_roundtrip(self, sample_record_dict: dict[str, Any]) -> None:
        """Test that to_dict reproduces the source dictionary exactly."""
        record = OASearchRecord.from_dict(sample_record_dict)
        assert record.to_dict() == sample_record_dict
        assert record.to_dict()["lastModifiedDateTime"] == "2026-10-07T23:17:43"

    def test_false_indicator_is_kept(self) -> None:
        """Test that public_status_indicator=False is not dropped."""
        record = OASearchRecord(
            office_action_record_identifier="x", public_status_indicator=False
        )
        assert record.to_dict()["publicStatusIndicator"] is False

    def test_none_and_empty_lists_are_dropped(self) -> None:
        """Test that None values and empty lists are omitted."""
        record = OASearchRecord(office_action_record_identifier="x")
        assert record.to_dict() == {"officeActionRecordIdentifier": "x"}


class TestOASearchResponse:
    """Tests for OASearchResponse."""

    def test_from_dict_complete(self, sample_response_dict: dict[str, Any]) -> None:
        """Test from_dict with the full get-by-ID envelope."""
        response = OASearchResponse.from_dict(sample_response_dict)
        assert response.count == 1
        assert response.request_identifier == "85705c81-a5c7-4e5d-9a63-4020946d4865"
        assert len(response.office_action_data_bag) == 1
        record = response.office_action_data_bag[0]
        assert isinstance(record, OASearchRecord)
        assert record.office_action_record_identifier == (
            "00efb6cc483ed71b9cc1e9ca73880ae9"
        )
        assert response.raw_data is None

    def test_from_dict_empty(self) -> None:
        """Test from_dict with an empty dictionary."""
        response = OASearchResponse.from_dict({})
        assert response.count == 0
        assert response.request_identifier is None
        assert response.office_action_data_bag == []
        assert response.raw_data is None

    def test_bag_not_a_list(self) -> None:
        """Test that a non-list officeActionDataBag becomes an empty list."""
        response = OASearchResponse.from_dict({"officeActionDataBag": "oops"})
        assert response.office_action_data_bag == []

    def test_non_dict_items_skipped(self, sample_record_dict: dict[str, Any]) -> None:
        """Test that bag items that are not dictionaries are skipped."""
        response = OASearchResponse.from_dict(
            {"count": 2, "officeActionDataBag": ["oops", 5, None, sample_record_dict]}
        )
        assert response.count == 2
        assert len(response.office_action_data_bag) == 1
        assert response.office_action_data_bag[0].document_code == "CTNF"

    def test_raw_data_only_when_requested(
        self, sample_response_dict: dict[str, Any]
    ) -> None:
        """Test that raw_data is set only with include_raw_data=True."""
        without_raw = OASearchResponse.from_dict(sample_response_dict)
        assert without_raw.raw_data is None
        with_raw = OASearchResponse.from_dict(
            sample_response_dict, include_raw_data=True
        )
        assert with_raw.raw_data is not None
        assert json.loads(with_raw.raw_data) == sample_response_dict

    def test_facets_are_not_parsed(self, sample_response_dict: dict[str, Any]) -> None:
        """Test that facets in the input neither raise nor reach to_dict."""
        payload = {
            **sample_response_dict,
            "facets": [{"field": "documentCode", "values": [{"value": "CTNF"}]}],
        }
        response = OASearchResponse.from_dict(payload)
        assert response.count == 1
        assert "facets" not in response.to_dict()

    def test_to_dict_roundtrip(self, sample_response_dict: dict[str, Any]) -> None:
        """Test that to_dict reproduces the source envelope when the envelope has no facets."""
        response = OASearchResponse.from_dict(sample_response_dict)
        assert response.to_dict() == sample_response_dict


class TestOASearchDownloadResponse:
    """Tests for OASearchDownloadResponse."""

    def test_from_dict_complete(self, sample_download_dict: dict[str, Any]) -> None:
        """Test that two records are parsed from officeActionsData."""
        response = OASearchDownloadResponse.from_dict(sample_download_dict)
        assert len(response.office_actions_data) == 2
        first, second = response.office_actions_data
        assert first.office_action_record_identifier == (
            "51a99092698862e64446344c00beb3a7"
        )
        assert first.document_code == "CTNF"
        assert first.submission_date == date(2014, 9, 30)
        assert first.group_art_unit_number == 1671
        assert first.patent_number == "9585397"
        assert second.office_action_record_identifier == (
            "0c02d49c1dd0846ddf1bdf1c4cec6979"
        )
        assert second.document_code == "CTFR"
        assert second.submission_date == date(2015, 3, 4)

    def test_wrong_key_gives_empty_list(
        self, sample_download_dict: dict[str, Any]
    ) -> None:
        """Test that a payload keyed officeActionDataBag gives an empty list."""
        payload = {"officeActionDataBag": sample_download_dict["officeActionsData"]}
        response = OASearchDownloadResponse.from_dict(payload)
        assert response.office_actions_data == []

    def test_from_dict_empty(self) -> None:
        """Test from_dict with an empty dictionary."""
        response = OASearchDownloadResponse.from_dict({})
        assert response.office_actions_data == []

    def test_non_list_and_non_dict_items(
        self, sample_download_dict: dict[str, Any]
    ) -> None:
        """Test that a non-list value and non-dict items are tolerated."""
        assert (
            OASearchDownloadResponse.from_dict(
                {"officeActionsData": "oops"}
            ).office_actions_data
            == []
        )
        mixed = OASearchDownloadResponse.from_dict(
            {
                "officeActionsData": [
                    "oops",
                    sample_download_dict["officeActionsData"][0],
                ]
            }
        )
        assert len(mixed.office_actions_data) == 1

    def test_to_dict_roundtrip(self, sample_download_dict: dict[str, Any]) -> None:
        """Test that to_dict reproduces the source payload."""
        response = OASearchDownloadResponse.from_dict(sample_download_dict)
        assert response.to_dict() == sample_download_dict

    def test_to_dict_empty(self) -> None:
        """Test that an empty response serializes to an empty dictionary."""
        assert OASearchDownloadResponse().to_dict() == {}
