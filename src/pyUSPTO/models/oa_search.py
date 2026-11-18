"""models.oa_search - Data models for the USPTO Office Action Search API."""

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


def _parse_record_bag(items: Any) -> list["OASearchRecord"]:
    """Parse a list of record dictionaries, skipping non-dict items.

    Args:
        items: The value read from a bag key of an API response.

    Returns:
        list[OASearchRecord]: The parsed records, or an empty list when the
            value is not a list.
    """
    if not isinstance(items, list):
        return []
    return [OASearchRecord.from_dict(item) for item in items if isinstance(item, dict)]


@dataclass(frozen=True)
class OASearchRecord:
    """Represent an office action record from the Office Action Search API.

    Attributes:
        office_action_record_identifier: Unique 32-character hexadecimal
            identifier of the office action record.
        application_number_text: The USPTO application number.
        patent_number: The patent number, absent when no patent was granted.
        document_code: The code identifying the office action type (e.g.,
            "CTNF" or "CTFR").
        document_code_description_text: Description of the document code
            (e.g., "Non-Final Rejections"), or the code itself for codes
            without a description.
        obsolete_document_identifier: The legacy document identifier.
        filing_date: The filing date of the application.
        submission_date: The date the office action was submitted.
        group_art_unit_number: The art unit number.
        invention_title: Title of the invention.
        public_status_indicator: Whether the application is public.
        rejection_type_bag: The rejection types in the office action. Live
            values are "101", "102", "103", "112", "DoublePatent", and "Other".
            The list is empty for office actions without a rejection.
        office_action_text: The first 500 characters of the office action text,
            ending in " ...". The search and get-by-ID endpoints return only
            that excerpt. ``OASearchClient.get_office_action_text`` returns the
            full text.
        last_modified_date_time: The last time the record was modified.
    """

    office_action_record_identifier: str
    application_number_text: str | None = None
    patent_number: str | None = None
    document_code: str | None = None
    document_code_description_text: str | None = None
    obsolete_document_identifier: str | None = None
    filing_date: date | None = None
    submission_date: date | None = None
    group_art_unit_number: int | None = None
    invention_title: str | None = None
    public_status_indicator: bool | None = None
    rejection_type_bag: list[str] = field(default_factory=list)
    office_action_text: str | None = None
    last_modified_date_time: datetime | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OASearchRecord":
        """Create an OASearchRecord instance from a dictionary.

        Args:
            data: Dictionary containing office action record data from an API
                response.

        Returns:
            OASearchRecord: An instance of OASearchRecord.
        """
        rejection_type_bag = data.get("rejectionTypeBag", [])
        if not isinstance(rejection_type_bag, list):
            rejection_type_bag = []

        return cls(
            office_action_record_identifier=data.get(
                "officeActionRecordIdentifier", ""
            ),
            application_number_text=data.get("applicationNumberText"),
            patent_number=data.get("patentNumber"),
            document_code=data.get("documentCode"),
            document_code_description_text=data.get("documentCodeDescriptionText"),
            obsolete_document_identifier=data.get("obsoleteDocumentIdentifier"),
            filing_date=parse_to_date(data.get("filingDate")),
            submission_date=parse_to_date(data.get("submissionDate")),
            group_art_unit_number=data.get("groupArtUnitNumber"),
            invention_title=data.get("inventionTitle"),
            public_status_indicator=data.get("publicStatusIndicator"),
            rejection_type_bag=rejection_type_bag,
            office_action_text=data.get("officeActionText"),
            last_modified_date_time=parse_to_datetime_utc(
                data.get("lastModifiedDateTime")
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert the OASearchRecord instance to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation with camelCase keys.
        """
        d = {
            "officeActionRecordIdentifier": self.office_action_record_identifier,
            "applicationNumberText": self.application_number_text,
            "patentNumber": self.patent_number,
            "documentCode": self.document_code,
            "documentCodeDescriptionText": self.document_code_description_text,
            "obsoleteDocumentIdentifier": self.obsolete_document_identifier,
            "filingDate": serialize_date(self.filing_date),
            "submissionDate": serialize_date(self.submission_date),
            "groupArtUnitNumber": self.group_art_unit_number,
            "inventionTitle": self.invention_title,
            "publicStatusIndicator": self.public_status_indicator,
            "rejectionTypeBag": self.rejection_type_bag,
            "officeActionText": self.office_action_text,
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
class OASearchResponse:
    """Response from the Office Action Search API search and get-by-ID endpoints.

    The API adds a ``facets`` key to the response when the request asks for
    facets. OASearchResponse does not parse facets. With ``include_raw_data``
    set, the facets remain available in ``raw_data``.

    Attributes:
        count: The number of office action records returned in the response.
        request_identifier: A unique identifier for the API request.
        office_action_data_bag: List of office action records.
        raw_data: Optional raw JSON data from the API response (for debugging).
    """

    count: int = 0
    request_identifier: str | None = None
    office_action_data_bag: list[OASearchRecord] = field(default_factory=list)
    raw_data: str | None = field(default=None, compare=False, repr=False)

    @classmethod
    def from_dict(
        cls, data: dict[str, Any], include_raw_data: bool = False
    ) -> "OASearchResponse":
        """Create an OASearchResponse instance from a dictionary.

        Args:
            data: Dictionary containing API response data.
            include_raw_data: If True, store the raw JSON for debugging.

        Returns:
            OASearchResponse: An instance of OASearchResponse.
        """
        return cls(
            count=data.get("count", 0),
            request_identifier=data.get("requestIdentifier"),
            office_action_data_bag=_parse_record_bag(data.get("officeActionDataBag")),
            raw_data=json.dumps(data) if include_raw_data else None,
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert the OASearchResponse instance to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation with camelCase keys.
        """
        d = {
            "count": self.count,
            "requestIdentifier": self.request_identifier,
            "officeActionDataBag": [
                record.to_dict() for record in self.office_action_data_bag
            ],
        }
        return {
            k: v
            for k, v in d.items()
            if v is not None and (not isinstance(v, list) or v)
        }


@dataclass(frozen=True)
class OASearchDownloadResponse:
    """Response from the Office Action Search API download endpoint.

    The download endpoint with format=json returns the records under
    ``officeActionsData`` and sends no ``count``. The records carry fewer
    fields than the search endpoint records.

    Attributes:
        office_actions_data: List of office action records.
    """

    office_actions_data: list[OASearchRecord] = field(default_factory=list)

    @classmethod
    def from_dict(
        cls, data: dict[str, Any], include_raw_data: bool = False
    ) -> "OASearchDownloadResponse":
        """Create an OASearchDownloadResponse instance from a dictionary.

        Args:
            data: Dictionary containing download API response data.
            include_raw_data: Unused. Present for FromDictProtocol conformance.

        Returns:
            OASearchDownloadResponse: An instance of OASearchDownloadResponse.
        """
        return cls(office_actions_data=_parse_record_bag(data.get("officeActionsData")))

    def to_dict(self) -> dict[str, Any]:
        """Convert the OASearchDownloadResponse instance to a dictionary.

        Returns:
            Dict[str, Any]: Dictionary representation with camelCase keys.
        """
        d = {
            "officeActionsData": [
                record.to_dict() for record in self.office_actions_data
            ],
        }
        return {
            k: v
            for k, v in d.items()
            if v is not None and (not isinstance(v, list) or v)
        }
