"""clients.trademark_decisions - Client for the USPTO Trademark Decisions and Proceedings API.

This module provides a client for the USPTO Trademark Decisions and Proceedings
API. The client searches trademark decisions and proceedings, retrieves one
decision by document identifier, downloads search results as JSON or CSV,
downloads the PDF of an Administrative decision, and paginates through search
results.
"""

import warnings
from collections.abc import Iterator
from typing import Any, ClassVar

import requests

from pyUSPTO.clients.base import BaseUSPTOClient
from pyUSPTO.clients.query import all_of, boolean, code, date_range, text
from pyUSPTO.config import USPTOConfig
from pyUSPTO.models.trademark_decisions import (
    TrademarkDecision,
    TrademarkDecisionResponse,
)
from pyUSPTO.warnings import USPTODataMismatchWarning


class TrademarkDecisionsClient(BaseUSPTOClient[TrademarkDecisionResponse]):
    """Client for interacting with the USPTO Trademark Decisions and Proceedings API.

    The API holds three decision categories: ``ExpungReexam`` (expungement and
    reexamination proceedings), ``PetitionsToDirector``, and ``Administrative``
    (orders such as show-cause orders and sanctions).

    Each record holds at most 503 characters of the decision's OCR text in
    ``ocr_search_text``. No endpoint returns the full text. The full document
    is the PDF of an Administrative decision (see
    :meth:`download_decision_document`) or the TSDR web page at
    ``document_uri``. The ``file_size`` of a record appears to be in kilobytes.
    """

    ENDPOINTS = {
        "search_decisions": "api/v1/trademark/decision-proceeding/search",
        "get_decision_by_id": "api/v1/trademark/decision-proceeding/search/{documentIdentifier}",
        "download_decisions": "api/v1/trademark/decision-proceeding/search/download",
    }

    # The API's own order when a request names no sort.
    DEFAULT_SORT: ClassVar[str] = "decisionActionDate desc"

    # Paginated sorts end on these fields: the API orders tied records
    # differently from one request to the next, so offset pages would repeat
    # and skip decisions. No sortable field is unique, so several fields are needed.
    TIEBREAK_SORT_FIELDS: ClassVar[tuple[str, ...]] = (
        "fileSize",
        "petitionNumber",
        "serialNumber",
        "partyName",
        "documentTypeDescriptionText",
    )

    def __init__(
        self,
        config: USPTOConfig | None = None,
        base_url: str | None = None,
    ):
        """Initialize the TrademarkDecisionsClient.

        Args:
            config: USPTOConfig instance containing API key and settings. If not provided,
                creates config from environment variables (requires USPTO_API_KEY).
            base_url: Optional base URL override for the USPTO Trademark Decisions and
                Proceedings API. If not provided, uses
                config.trademark_decisions_base_url or default.
        """
        # Use provided config or create from environment
        if config is None:
            self.config = USPTOConfig.from_env()
        else:
            self.config = config

        # Determine effective base URL
        effective_base_url = base_url or self.config.trademark_decisions_base_url

        # Initialize base client
        super().__init__(
            base_url=effective_base_url,
            config=self.config,
        )

    def _get_decision_from_response(
        self,
        response_data: TrademarkDecisionResponse,
        document_identifier_for_validation: str | None = None,
    ) -> TrademarkDecision | None:
        """Extract a single TrademarkDecision from the response.

        Args:
            response_data: The API response containing trademark decisions.
            document_identifier_for_validation: Optional identifier to validate
                against the returned decision.

        Returns:
            Optional[TrademarkDecision]: The first trademark decision if found, None otherwise.
        """
        if not response_data or not response_data.trademark_decisions_data_bag:
            return None

        decision = response_data.trademark_decisions_data_bag[0]

        if (
            document_identifier_for_validation
            and decision.document_identifier != document_identifier_for_validation
        ):
            warnings.warn(
                f"API returned document identifier '{decision.document_identifier}' "
                f"but requested '{document_identifier_for_validation}'. "
                f"The mismatch may indicate an API data inconsistency.",
                USPTODataMismatchWarning,
                stacklevel=2,
            )
        return decision

    def _decisions_query(
        self,
        *,
        serial_number_q: int | str | list[int | str] | None,
        registration_number_q: int | str | list[int | str] | None,
        petition_number_q: str | list[str] | None,
        decision_proceeding_category_q: str | list[str] | None,
        proceeding_type_category_q: str | list[str] | None,
        document_type_q: str | list[str] | None,
        filing_basis_q: str | list[str] | None,
        mark_q: str | list[str] | None,
        registrant_name_q: str | list[str] | None,
        petitioner_name_q: str | list[str] | None,
        party_name_q: str | list[str] | None,
        registrant_country_q: str | list[str] | None,
        ocr_text_q: str | list[str] | None,
        decision_date_from_q: str | None,
        decision_date_to_q: str | None,
        precedential_q: bool | None,
        initiated_by_director_q: bool | None,
    ) -> str | None:
        """Build the ``q`` value for the trademark decision convenience filters."""
        return all_of(
            code("serialNumber", serial_number_q),
            code("registrationNumber", registration_number_q),
            code("petitionNumber", petition_number_q),
            code("decisionProceedingCategory", decision_proceeding_category_q),
            code("proceedingTypeCategory", proceeding_type_category_q),
            text("documentTypeDescriptionText", document_type_q),
            # A filing basis such as 1(a) holds parentheses, which code() rejects
            # and text() quotes.
            text("filingBasis", filing_basis_q),
            text("markLiteralText", mark_q),
            text("registrantName", registrant_name_q),
            text("petitionerName", petitioner_name_q),
            text("partyName", party_name_q),
            text("registrantCitizenshipCountryName", registrant_country_q),
            text("ocrSearchText", ocr_text_q),
            date_range("decisionActionDate", decision_date_from_q, decision_date_to_q),
            boolean("precedentialIndicator", precedential_q),
            boolean("initiatedByDirectorIndicator", initiated_by_director_q),
        )

    def search_decisions(
        self,
        query: str | None = None,
        sort: str | list[str] | None = None,
        offset: int | None = 0,
        limit: int | None = 25,
        facets: str | None = None,
        fields: str | None = None,
        filters: str | None = None,
        range_filters: str | None = None,
        post_body: dict[str, Any] | None = None,
        # Convenience query parameters
        serial_number_q: int | str | list[int | str] | None = None,
        registration_number_q: int | str | list[int | str] | None = None,
        petition_number_q: str | list[str] | None = None,
        decision_proceeding_category_q: str | list[str] | None = None,
        proceeding_type_category_q: str | list[str] | None = None,
        document_type_q: str | list[str] | None = None,
        filing_basis_q: str | list[str] | None = None,
        mark_q: str | list[str] | None = None,
        registrant_name_q: str | list[str] | None = None,
        petitioner_name_q: str | list[str] | None = None,
        party_name_q: str | list[str] | None = None,
        registrant_country_q: str | list[str] | None = None,
        ocr_text_q: str | list[str] | None = None,
        decision_date_from_q: str | None = None,
        decision_date_to_q: str | None = None,
        precedential_q: bool | None = None,
        initiated_by_director_q: bool | None = None,
        additional_query_params: dict[str, Any] | None = None,
    ) -> TrademarkDecisionResponse:
        """Return trademark decisions matching the given criteria.

        The method sends a GET request using query parameters, or a POST request
        if post_body is specified. A GET request takes either a direct query
        string or convenience parameters, which the method combines into a query
        string with AND. With no criteria, the API returns the newest decisions
        first (``decisionActionDate desc``).

        Each convenience filter takes one value or a list of values, and a
        record matches if the record matches any of them. Values are matched
        literally. A single word containing ``*`` or ``?`` is a wildcard
        pattern. Put other search syntax (``OR``, ``AND``, ranges) in
        ``query``. A code or identifier filter raises ``ValueError`` for a
        value the filter cannot read, before any request is sent.

        The ``ocr_search_text`` of each returned record holds at most 503
        characters of the decision text.

        Args:
            query: Direct query string in USPTO search syntax. The query takes
                precedence over the convenience filters.
            sort: Sort as "field order", e.g. "decisionActionDate desc". A list
                of keys is sent as one comma-joined ``sort`` value, because the
                API applies only the last of repeated ``sort`` parameters.
                ``documentIdentifier`` is not sortable.
            offset: Number of records to skip (pagination).
            limit: Maximum number of records to return, 1 to 100.
            facets: Facet configuration string. Facets in the response are not
                parsed.
            fields: Specific fields to return, comma-separated.
                ``documentIdentifier`` is always returned and cannot be named.
            filters: Filter as "field value" (a space, not a colon), e.g.
                "decisionProceedingCategory Administrative".
            range_filters: Range filter as "field from:to", e.g.
                "decisionActionDate 2025-01-01:2025-12-31". The method sends the
                value as the ``rangeFilters`` parameter.
            post_body: Optional POST body for complex queries. The body takes
                ``sort`` as a list of ``{"field": ..., "order": ...}`` dicts and
                ``pagination`` as ``{"offset": ..., "limit": ...}``.
            serial_number_q: Filter by trademark serial number.
            registration_number_q: Filter by trademark registration number.
            petition_number_q: Filter by petition number, e.g. "2023-100276E"
                or "PDIR-2023-000004".
            decision_proceeding_category_q: Filter by decision category:
                "ExpungReexam", "PetitionsToDirector", or "Administrative".
            proceeding_type_category_q: Filter by proceeding type:
                "EXPUNGEMENT" or "REEXAMINATION".
            document_type_q: Filter by document type description, e.g.
                "Show-cause".
            filing_basis_q: Filter by filing basis, e.g. "44(e)".
            mark_q: Filter by the literal text of the mark.
            registrant_name_q: Filter by registrant name.
            petitioner_name_q: Filter by petitioner name.
            party_name_q: Filter by party name.
            registrant_country_q: Filter by registrant citizenship country, e.g.
                "CHINA".
            ocr_text_q: Filter by words in the decision's OCR text.
            decision_date_from_q: Filter decisions from this date (YYYY-MM-DD).
            decision_date_to_q: Filter decisions to this date (YYYY-MM-DD).
            precedential_q: Filter by the precedential indicator.
            initiated_by_director_q: Filter by the initiated-by-Director
                indicator.
            additional_query_params: Additional custom query parameters.

        Returns:
            TrademarkDecisionResponse: Response containing the matching decisions.
                The response's ``count`` is the total number of matches.

        Raises:
            USPTOApiNotFoundError: If no record matches the query. The API
                answers a search with no matches with HTTP 404.
            ValueError: If a convenience filter value cannot be read.

        Examples:
            # Search with direct query
            >>> response = client.search_decisions(query="serialNumber:86853515")

            # Search with convenience parameters
            >>> response = client.search_decisions(
            ...     serial_number_q=86853515,
            ...     proceeding_type_category_q="EXPUNGEMENT",
            ...     sort=["decisionActionDate asc", "fileSize asc"],
            ... )
            >>> for decision in response.trademark_decisions_data_bag:
            ...     print(decision.decision_action_date, decision.document_type_description_text)

            # Search one category
            >>> response = client.search_decisions(
            ...     decision_proceeding_category_q="Administrative",
            ...     party_name_q="In re Jerome Eady, Jr.",
            ... )

            # Search with POST body
            >>> response = client.search_decisions(
            ...     post_body={
            ...         "q": "serialNumber:86853515",
            ...         "sort": [{"field": "decisionActionDate", "order": "asc"}],
            ...         "pagination": {"offset": 0, "limit": 2},
            ...     }
            ... )
        """
        endpoint = self.ENDPOINTS["search_decisions"]

        if post_body is not None:
            # POST request path
            return self._get_model(
                method="POST",
                endpoint=endpoint,
                response_class=TrademarkDecisionResponse,
                json_data=post_body,
                params=additional_query_params,
            )

        # GET request path
        params: dict[str, Any] = {}
        final_q = query

        if final_q is None:
            final_q = self._decisions_query(
                serial_number_q=serial_number_q,
                registration_number_q=registration_number_q,
                petition_number_q=petition_number_q,
                decision_proceeding_category_q=decision_proceeding_category_q,
                proceeding_type_category_q=proceeding_type_category_q,
                document_type_q=document_type_q,
                filing_basis_q=filing_basis_q,
                mark_q=mark_q,
                registrant_name_q=registrant_name_q,
                petitioner_name_q=petitioner_name_q,
                party_name_q=party_name_q,
                registrant_country_q=registrant_country_q,
                ocr_text_q=ocr_text_q,
                decision_date_from_q=decision_date_from_q,
                decision_date_to_q=decision_date_to_q,
                precedential_q=precedential_q,
                initiated_by_director_q=initiated_by_director_q,
            )

        # Add parameters
        if final_q is not None:
            params["q"] = final_q
        if sort is not None:
            params["sort"] = sort if isinstance(sort, str) else ",".join(sort)
        if offset is not None:
            params["offset"] = offset
        if limit is not None:
            params["limit"] = limit
        if facets is not None:
            params["facets"] = facets
        if fields is not None:
            params["fields"] = fields
        if filters is not None:
            params["filters"] = filters
        if range_filters is not None:
            params["rangeFilters"] = range_filters

        if additional_query_params:
            params.update(additional_query_params)

        return self._get_model(
            method="GET",
            endpoint=endpoint,
            response_class=TrademarkDecisionResponse,
            params=params,
        )

    def get_decision_by_id(
        self,
        document_identifier: str,
    ) -> TrademarkDecision | None:
        """Retrieve a specific trademark decision by document identifier.

        The method strips surrounding whitespace from the identifier and sends
        the stripped value. The request sends no query parameters, because the
        API ignores them on the get-by-ID endpoint and always returns the full
        record. The record's ``ocr_search_text`` holds at most 503 characters.

        Args:
            document_identifier: The unique identifier of the decision (64
                hexadecimal characters).

        Returns:
            Optional[TrademarkDecision]: The trademark decision if found, None otherwise.

        Raises:
            ValueError: If document_identifier is empty or blank.
            USPTOApiNotFoundError: If the API has no record with the identifier.
                The API answers an unknown identifier with HTTP 404.

        Examples:
            >>> decision = client.get_decision_by_id(
            ...     "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed"
            ... )
            >>> print(decision.serial_number, decision.mark_literal_text)
            86853515 HUAWEI P15
        """
        stripped_identifier = document_identifier.strip()
        if not stripped_identifier:
            raise ValueError("document_identifier must not be blank.")

        endpoint = self.ENDPOINTS["get_decision_by_id"].format(
            documentIdentifier=self._quote_path_value(stripped_identifier)
        )

        response_data = self._get_model(
            method="GET",
            endpoint=endpoint,
            response_class=TrademarkDecisionResponse,
            params=None,
        )
        return self._get_decision_from_response(
            response_data=response_data,
            document_identifier_for_validation=stripped_identifier,
        )

    def download_decisions(
        self,
        format: str = "json",
        query: str | None = None,
        sort: str | list[str] | None = None,
        offset: int | None = None,
        limit: int | None = None,
        fields: str | None = None,
        filters: str | None = None,
        range_filters: str | None = None,
        # Convenience query parameters
        serial_number_q: int | str | list[int | str] | None = None,
        registration_number_q: int | str | list[int | str] | None = None,
        petition_number_q: str | list[str] | None = None,
        decision_proceeding_category_q: str | list[str] | None = None,
        proceeding_type_category_q: str | list[str] | None = None,
        document_type_q: str | list[str] | None = None,
        filing_basis_q: str | list[str] | None = None,
        mark_q: str | list[str] | None = None,
        registrant_name_q: str | list[str] | None = None,
        petitioner_name_q: str | list[str] | None = None,
        party_name_q: str | list[str] | None = None,
        registrant_country_q: str | list[str] | None = None,
        ocr_text_q: str | list[str] | None = None,
        decision_date_from_q: str | None = None,
        decision_date_to_q: str | None = None,
        precedential_q: bool | None = None,
        initiated_by_director_q: bool | None = None,
        additional_query_params: dict[str, Any] | None = None,
        # File save options (for CSV format)
        file_name: str | None = None,
        destination: str | None = None,
        overwrite: bool = False,
    ) -> TrademarkDecisionResponse | requests.Response | str:
        """Download trademark decision search results as JSON or CSV.

        The download endpoint takes the same query, sort, and filter parameters
        as :meth:`search_decisions`, plus ``format``. The convenience filters
        follow the same rules as in :meth:`search_decisions`.

        The JSON download returns the same envelope as the search, but the
        response's ``count`` is the number of records returned, not the total
        number of matches. In a CSV download, the column order varies from one
        result set to another, and ``ocrSearchText`` cells contain line breaks,
        so read the rows with the ``csv`` module instead of splitting lines.

        A large download of full records can fail with HTTP 502. A 3,000-record
        JSON download of full records failed while the same download with a
        short ``fields`` list succeeded. Pass ``fields`` to shrink the rows.

        Args:
            format: Download format, either "json" or "csv". Defaults to "json".
            query: Direct query string in USPTO search syntax. The query takes
                precedence over the convenience filters.
            sort: Sort as "field order", e.g. "decisionActionDate desc". A list
                of keys is sent as one comma-joined ``sort`` value.
            offset: Number of records to skip.
            limit: Maximum number of records to return, 1 to 3000. The API
                returns 25 records when limit is not given.
            fields: Specific fields to return, comma-separated.
            filters: Filter as "field value" (a space, not a colon), e.g.
                "decisionProceedingCategory Administrative".
            range_filters: Range filter as "field from:to", e.g.
                "decisionActionDate 2025-01-01:2025-12-31".
            serial_number_q: Filter by trademark serial number.
            registration_number_q: Filter by trademark registration number.
            petition_number_q: Filter by petition number.
            decision_proceeding_category_q: Filter by decision category:
                "ExpungReexam", "PetitionsToDirector", or "Administrative".
            proceeding_type_category_q: Filter by proceeding type:
                "EXPUNGEMENT" or "REEXAMINATION".
            document_type_q: Filter by document type description.
            filing_basis_q: Filter by filing basis, e.g. "44(e)".
            mark_q: Filter by the literal text of the mark.
            registrant_name_q: Filter by registrant name.
            petitioner_name_q: Filter by petitioner name.
            party_name_q: Filter by party name.
            registrant_country_q: Filter by registrant citizenship country.
            ocr_text_q: Filter by words in the decision's OCR text.
            decision_date_from_q: Filter decisions from this date (YYYY-MM-DD).
            decision_date_to_q: Filter decisions to this date (YYYY-MM-DD).
            precedential_q: Filter by the precedential indicator.
            initiated_by_director_q: Filter by the initiated-by-Director
                indicator.
            additional_query_params: Additional custom query parameters.
            file_name: Optional filename for CSV downloads. Defaults to
                "trademark_decisions.csv".
            destination: Optional directory path to save the CSV file. If None,
                the method returns the streaming Response.
            overwrite: Whether to overwrite an existing file. Default False.

        Returns:
            Union[TrademarkDecisionResponse, requests.Response, str]:
                - If format="json": Returns TrademarkDecisionResponse
                - If format="csv" and destination is None: Returns streaming Response
                - If format="csv" and destination is set: Returns str path to saved file

        Raises:
            FileExistsError: If the CSV file exists and overwrite=False.
            ValueError: If a convenience filter value cannot be read.

        Examples:
            # Download as JSON
            >>> download = client.download_decisions(
            ...     format="json",
            ...     serial_number_q=86853515,
            ...     sort=["decisionActionDate asc", "fileSize asc"],
            ...     offset=1,
            ...     limit=2,
            ... )
            >>> for decision in download.trademark_decisions_data_bag:
            ...     print(decision.document_identifier)

            # Download CSV and save to file
            >>> file_path = client.download_decisions(
            ...     format="csv",
            ...     serial_number_q=86853515,
            ...     destination="./downloads",
            ... )
            >>> print(f"Saved to: {file_path}")
        """
        endpoint = self.ENDPOINTS["download_decisions"]

        params: dict[str, Any] = {"format": format}
        final_q = query

        if final_q is None:
            final_q = self._decisions_query(
                serial_number_q=serial_number_q,
                registration_number_q=registration_number_q,
                petition_number_q=petition_number_q,
                decision_proceeding_category_q=decision_proceeding_category_q,
                proceeding_type_category_q=proceeding_type_category_q,
                document_type_q=document_type_q,
                filing_basis_q=filing_basis_q,
                mark_q=mark_q,
                registrant_name_q=registrant_name_q,
                petitioner_name_q=petitioner_name_q,
                party_name_q=party_name_q,
                registrant_country_q=registrant_country_q,
                ocr_text_q=ocr_text_q,
                decision_date_from_q=decision_date_from_q,
                decision_date_to_q=decision_date_to_q,
                precedential_q=precedential_q,
                initiated_by_director_q=initiated_by_director_q,
            )

        # Add parameters
        if final_q is not None:
            params["q"] = final_q
        if sort is not None:
            params["sort"] = sort if isinstance(sort, str) else ",".join(sort)
        if offset is not None:
            params["offset"] = offset
        if limit is not None:
            params["limit"] = limit
        if fields is not None:
            params["fields"] = fields
        if filters is not None:
            params["filters"] = filters
        if range_filters is not None:
            params["rangeFilters"] = range_filters

        if additional_query_params:
            params.update(additional_query_params)

        if format.lower() == "json":
            # For JSON, parse the response
            return self._get_model(
                method="GET",
                endpoint=endpoint,
                response_class=TrademarkDecisionResponse,
                params=params,
            )

        # For CSV or other formats, get streaming response
        result = self._stream_request(method="GET", endpoint=endpoint, params=params)

        if destination is not None:
            # Save to file using the base class helper
            return self._save_response_to_file(
                response=result,
                destination=destination,
                file_name=file_name or "trademark_decisions.csv",
                overwrite=overwrite,
            )
        # Return streaming response for manual handling
        return result

    def download_decision_document(
        self,
        decision: TrademarkDecision,
        destination: str | None = None,
        file_name: str | None = None,
        overwrite: bool = False,
    ) -> str:
        """Download the PDF of an Administrative trademark decision.

        Only Administrative records carry a ``file_download_uri``. The API
        sends the PDF with no Content-Disposition header, so the file is saved
        under the name in the URL, ``<document_identifier>.pdf``, unless
        file_name is given. The record's ``file_name`` is not used as the
        default, because file names are not unique across records.

        Args:
            decision: TrademarkDecision whose PDF to download.
            destination: Optional directory path where the file should be saved.
                If not provided, saves to the current directory.
            file_name: Optional filename for the downloaded file. If not
                provided, the name comes from the URL.
            overwrite: Whether to overwrite an existing file. Defaults to False.

        Returns:
            str: The absolute path to the saved PDF.

        Raises:
            ValueError: If the decision has no file_download_uri (every
                ExpungReexam and PetitionsToDirector record).
            FileExistsError: If the file exists and overwrite=False.

        Examples:
            >>> decision = client.get_decision_by_id(
            ...     "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b"
            ... )
            >>> path = client.download_decision_document(
            ...     decision, destination="./downloads"
            ... )
            >>> print(path)
        """
        if decision.file_download_uri is None:
            raise ValueError(
                "TrademarkDecision has no file_download_uri; only Administrative "
                "decisions have a downloadable file."
            )

        return self._download_file(
            url=decision.file_download_uri,
            destination=destination,
            file_name=file_name,
            overwrite=overwrite,
        )

    def paginate_decisions(
        self, post_body: dict[str, Any] | None = None, **kwargs: Any
    ) -> Iterator[TrademarkDecision]:
        """Provide an iterator to paginate through trademark decision search results.

        The method fetches every decision matching a search by handling
        pagination automatically. The method supports both GET and POST
        requests. The offset is managed by the pagination logic. Set the page
        size with ``limit`` (GET, 1 to 100) or
        ``post_body["pagination"]["limit"]`` (POST).

        The API orders tied records differently from one request to the next,
        so pages would otherwise repeat and skip decisions. The method therefore
        adds sort keys after the caller's sort: ``fileSize``, ``petitionNumber``,
        ``serialNumber``, ``partyName``, and ``documentTypeDescriptionText``,
        each ascending, skipping any field the caller's sort already names.
        Without a caller sort, ``decisionActionDate desc`` (the API's default
        order) comes first. No sortable field is unique: 67 of the 26,300
        records (as of 2026-11-18) share all six sort values with another
        record, and those records may page out of order.

        Args:
            post_body: Optional POST body for complex search queries. A
                ``sort`` in the body is kept first.
            **kwargs: Keyword arguments for GET-based pagination, passed to
                :meth:`search_decisions`. A ``sort`` string may hold several
                comma-separated keys.

        Returns:
            Iterator[TrademarkDecision]: An iterator yielding every matching
                trademark decision across all pages.

        Examples:
            # GET pagination through the decisions of one serial number
            >>> for decision in client.paginate_decisions(
            ...     serial_number_q=86853515, sort="decisionActionDate asc"
            ... ):
            ...     print(decision.decision_action_date, decision.document_identifier)

            # POST pagination through one category
            >>> for decision in client.paginate_decisions(
            ...     post_body={
            ...         "q": "decisionProceedingCategory:Administrative",
            ...         "pagination": {"limit": 100},
            ...     }
            ... ):
            ...     print(decision.party_name)
        """
        if post_body is not None:
            body_sort = list(post_body.get("sort") or [])
            if not body_sort:
                body_sort = [{"field": "decisionActionDate", "order": "desc"}]
            post_body = {**post_body, "sort": body_sort}
        else:
            caller_sort = kwargs.get("sort")
            sort_values = (
                [caller_sort] if isinstance(caller_sort, str) else caller_sort or []
            )
            sort_keys = [
                key.strip()
                for value in sort_values
                for key in value.split(",")
                if key.strip()
            ]
            if not sort_keys:
                sort_keys = [self.DEFAULT_SORT]
            kwargs = {**kwargs, "sort": sort_keys}

        for field in self.TIEBREAK_SORT_FIELDS:
            post_body, kwargs = self._with_tiebreak_sort(field, post_body, kwargs)

        return self.paginate_results(
            method_name="search_decisions",
            response_container_attr="trademark_decisions_data_bag",
            post_body=post_body,
            **kwargs,
        )
