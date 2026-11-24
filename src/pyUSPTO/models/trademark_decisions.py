"""models.trademark_decisions - Data models for the USPTO Trademark Decisions and Proceedings API.

This module provides frozen dataclasses for the records and responses of the
USPTO Trademark Decisions and Proceedings API. The search, get-by-ID, and JSON
download endpoints share one response envelope.
"""

import json
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from pyUSPTO.models.utils import (
    parse_to_date,
    parse_to_datetime_utc,
    serialize_date,
    serialize_datetime_as_naive,
)


@dataclass(frozen=True)
class TrademarkDecision:
    """Represent a trademark decision or proceeding record.

    Which fields are present depends on the decision category. String fields
    are stored exactly as the API sends them, including trailing non-breaking
    spaces.

    Attributes:
        document_identifier: Unique identifier of the record, 64 hex characters.
        decision_proceeding_category: Decision category: ``ExpungReexam``,
            ``PetitionsToDirector``, or ``Administrative``.
        decision_action_date: The date of the decision or action.
        document_type_description_text: Description of the document type, such
            as ``Show-cause``. Some values end in a non-breaking space.
        proceeding_type_category: Proceeding type of an ExpungReexam record:
            ``EXPUNGEMENT`` or ``REEXAMINATION``.
        proceeding_number: Proceeding number.
        petition_number: Petition number, such as ``2023-100276E`` or
            ``PDIR-2023-000004``.
        investigation_number: Investigation number.
        serial_number: Trademark application serial number.
        registration_number: Trademark registration number.
        mark_literal_text: Literal text of the mark.
        filing_basis: Filing basis, such as ``1(a)``, ``44(e)``, ``66(a)``, or
            ``1(a),44(e)``.
        registrant_name: Name of the registrant.
        registrant_citizenship_country_name: Citizenship country of the
            registrant.
        petitioner_name: Name of the petitioner.
        party_name: Name of the party, such as ``In re Jerome Eady, Jr.``.
        initiated_by_director_indicator: Whether the Director initiated the
            proceeding.
        precedential_indicator: Whether the decision is precedential.
        delete_indicator: Delete indicator as sent by the API.
        file_name: File name of the decision document. File names are not
            unique across records.
        file_size: Size of the decision document. The value appears to be in
            kilobytes, not bytes. The kilobyte reading was checked on one
            record only.
        ocr_search_text: OCR text of the decision document, at most 503
            characters. No endpoint returns the full text. The full document is
            the PDF at file_download_uri (Administrative records) or the TSDR
            web page at document_uri.
        textract_status: Status of the text extraction, such as ``SUCCEEDED``,
            ``FAILED``, or ``Complete``.
        document_uri: URL of the record's TSDR web page (not an API).
        mark_image_uri: URL of the mark image.
        file_download_uri: URL of the decision PDF. Only Administrative records
            carry a file_download_uri.
        last_modified_date_time: The last time the record was modified.
    """

    document_identifier: str
    decision_proceeding_category: str | None = None
    decision_action_date: date | None = None
    document_type_description_text: str | None = None
    proceeding_type_category: str | None = None
    proceeding_number: str | None = None
    petition_number: str | None = None
    investigation_number: int | None = None
    serial_number: int | None = None
    registration_number: int | None = None
    mark_literal_text: str | None = None
    filing_basis: str | None = None
    registrant_name: str | None = None
    registrant_citizenship_country_name: str | None = None
    petitioner_name: str | None = None
    party_name: str | None = None
    initiated_by_director_indicator: bool | None = None
    precedential_indicator: bool | None = None
    delete_indicator: bool | None = None
    file_name: str | None = None
    file_size: int | None = None
    ocr_search_text: str | None = None
    textract_status: str | None = None
    document_uri: str | None = None
    mark_image_uri: str | None = None
    file_download_uri: str | None = None
    last_modified_date_time: datetime | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "TrademarkDecision":
        """Create a TrademarkDecision instance from a dictionary.

        Args:
            data: Dictionary containing one record from the API response.

        Returns:
            TrademarkDecision: An instance of TrademarkDecision.
        """
        return cls(
            document_identifier=data.get("documentIdentifier", ""),
            decision_proceeding_category=data.get("decisionProceedingCategory"),
            decision_action_date=parse_to_date(data.get("decisionActionDate")),
            document_type_description_text=data.get("documentTypeDescriptionText"),
            proceeding_type_category=data.get("proceedingTypeCategory"),
            proceeding_number=data.get("proceedingNumber"),
            petition_number=data.get("petitionNumber"),
            investigation_number=data.get("investigationNumber"),
            serial_number=data.get("serialNumber"),
            registration_number=data.get("registrationNumber"),
            mark_literal_text=data.get("markLiteralText"),
            filing_basis=data.get("filingBasis"),
            registrant_name=data.get("registrantName"),
            registrant_citizenship_country_name=data.get(
                "registrantCitizenshipCountryName"
            ),
            petitioner_name=data.get("petitionerName"),
            party_name=data.get("partyName"),
            initiated_by_director_indicator=data.get("initiatedByDirectorIndicator"),
            precedential_indicator=data.get("precedentialIndicator"),
            delete_indicator=data.get("deleteIndicator"),
            file_name=data.get("fileName"),
            file_size=data.get("fileSize"),
            ocr_search_text=data.get("ocrSearchText"),
            textract_status=data.get("textractStatus"),
            document_uri=data.get("documentURI"),
            mark_image_uri=data.get("markImageURI"),
            file_download_uri=data.get("fileDownloadURI"),
            last_modified_date_time=parse_to_datetime_utc(
                data.get("lastModifiedDateTime")
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert the TrademarkDecision instance to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation with camelCase keys.
        """
        d: dict[str, Any] = {
            "documentIdentifier": self.document_identifier,
            "decisionProceedingCategory": self.decision_proceeding_category,
            "decisionActionDate": serialize_date(self.decision_action_date),
            "documentTypeDescriptionText": self.document_type_description_text,
            "proceedingTypeCategory": self.proceeding_type_category,
            "proceedingNumber": self.proceeding_number,
            "petitionNumber": self.petition_number,
            "investigationNumber": self.investigation_number,
            "serialNumber": self.serial_number,
            "registrationNumber": self.registration_number,
            "markLiteralText": self.mark_literal_text,
            "filingBasis": self.filing_basis,
            "registrantName": self.registrant_name,
            "registrantCitizenshipCountryName": self.registrant_citizenship_country_name,
            "petitionerName": self.petitioner_name,
            "partyName": self.party_name,
            "initiatedByDirectorIndicator": self.initiated_by_director_indicator,
            "precedentialIndicator": self.precedential_indicator,
            "deleteIndicator": self.delete_indicator,
            "fileName": self.file_name,
            "fileSize": self.file_size,
            "ocrSearchText": self.ocr_search_text,
            "textractStatus": self.textract_status,
            "documentURI": self.document_uri,
            "markImageURI": self.mark_image_uri,
            "fileDownloadURI": self.file_download_uri,
            "lastModifiedDateTime": (
                serialize_datetime_as_naive(self.last_modified_date_time)
                if self.last_modified_date_time
                else None
            ),
        }
        return {
            k: v
            for k, v in d.items()
            if v is not None and (not isinstance(v, list) or v)
        }


@dataclass(frozen=True)
class TrademarkDecisionResponse:
    """Response from the Trademark Decisions and Proceedings API.

    The search endpoint, the get-by-ID endpoint, and the download endpoint with
    format=json return this envelope. Search and download send
    ``trademarkDecisionsDataBag`` as a list. Get-by-ID sends the bag as a single
    record object, which becomes a one-record list. Facets in the response are
    not parsed.

    Attributes:
        count: For search, the total number of matching records. For a JSON
            download, the number of records returned. For get-by-ID, 1.
        request_identifier: A unique identifier for the API request.
        trademark_decisions_data_bag: List of trademark decision records.
        raw_data: Optional raw JSON data from the API response (for debugging).
    """

    count: int = 0
    request_identifier: str | None = None
    trademark_decisions_data_bag: list[TrademarkDecision] = field(default_factory=list)
    raw_data: str | None = field(default=None, compare=False, repr=False)

    @classmethod
    def from_dict(
        cls, data: dict[str, Any], include_raw_data: bool = False
    ) -> "TrademarkDecisionResponse":
        """Create a TrademarkDecisionResponse instance from a dictionary.

        A list bag is parsed record by record, skipping items that are not
        dictionaries. A single dictionary bag becomes a one-record list. Any
        other bag becomes an empty list.

        Args:
            data: Dictionary containing API response data.
            include_raw_data: If True, store the raw JSON for debugging.

        Returns:
            TrademarkDecisionResponse: An instance of TrademarkDecisionResponse.
        """
        bag = data.get("trademarkDecisionsDataBag")
        if isinstance(bag, dict):
            bag = [bag]
        decisions = (
            [
                TrademarkDecision.from_dict(item)
                for item in bag
                if isinstance(item, dict)
            ]
            if isinstance(bag, list)
            else []
        )

        return cls(
            count=data.get("count", 0),
            request_identifier=data.get("requestIdentifier"),
            trademark_decisions_data_bag=decisions,
            raw_data=json.dumps(data) if include_raw_data else None,
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert the TrademarkDecisionResponse instance to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation with camelCase keys. The
                bag is always a list.
        """
        d = {
            "count": self.count,
            "requestIdentifier": self.request_identifier,
            "trademarkDecisionsDataBag": [
                decision.to_dict() for decision in self.trademark_decisions_data_bag
            ],
        }
        return {
            k: v
            for k, v in d.items()
            if v is not None and (not isinstance(v, list) or v)
        }
