"""clients.oa_search - Client for the USPTO Office Action Search API.

This module provides a client for the USPTO Office Action Search API. The client
searches the office actions of patent applications, retrieves one office action
record by identifier, reads or downloads the full office action text, downloads
search results as JSON or CSV, and paginates through search results.
"""

import warnings
from collections.abc import Iterator
from typing import Any, ClassVar

import requests

from pyUSPTO.clients.base import BaseUSPTOClient
from pyUSPTO.clients.query import (
    all_of,
    application_number,
    code,
    date_range,
    patent_number,
    text,
)
from pyUSPTO.config import USPTOConfig
from pyUSPTO.models.oa_search import (
    OASearchDownloadResponse,
    OASearchRecord,
    OASearchResponse,
)
from pyUSPTO.warnings import USPTODataMismatchWarning


class OASearchClient(BaseUSPTOClient[OASearchResponse]):
    """Client for interacting with the USPTO Office Action Search API.

    The client searches the office actions of patent applications, retrieves
    a single office action record by identifier, reads or downloads the full
    office action text, and downloads search results as JSON or CSV.

    Each office action record holds the first 500 characters of the office action
    text in ``office_action_text``, ending in " ...".
    """

    ENDPOINTS = {
        "search": "api/v1/patent/office-action/search",
        "get_record_by_id": "api/v1/patent/office-action/{officeActionRecordIdentifier}",
        "download_search_results": "api/v1/patent/office-action/search/download",
        "office_action_text": "api/v1/patent/office-action/{officeActionRecordIdentifier}/download/officeActionText",
    }

    # Paginated sorts end on this unique field: the API orders tied records
    # differently on each request, so offset pages would repeat and skip records.
    TIEBREAK_SORT_FIELD: ClassVar[str] = "officeActionRecordIdentifier"

    def __init__(
        self,
        config: USPTOConfig | None = None,
        base_url: str | None = None,
    ):
        """Initialize the OASearchClient.

        Args:
            config: USPTOConfig instance containing API key and settings. If not provided,
                creates config from environment variables (requires USPTO_API_KEY).
            base_url: Optional base URL override for the USPTO Office Action Search API.
                If not provided, uses config.oa_search_base_url or default.
        """
        # Use provided config or create from environment
        if config is None:
            self.config = USPTOConfig.from_env()
        else:
            self.config = config

        # Determine effective base URL
        effective_base_url = base_url or self.config.oa_search_base_url

        # Initialize base client
        super().__init__(
            base_url=effective_base_url,
            config=self.config,
        )

    def _get_record_from_response(
        self,
        response_data: OASearchResponse,
        office_action_record_identifier_for_validation: str | None = None,
    ) -> OASearchRecord | None:
        """Extract a single OASearchRecord from the response.

        Args:
            response_data: The API response containing office action records.
            office_action_record_identifier_for_validation: Optional identifier
                to validate against the returned record.

        Returns:
            Optional[OASearchRecord]: The first office action record if found, None otherwise.
        """
        if not response_data or not response_data.office_action_data_bag:
            return None

        record = response_data.office_action_data_bag[0]

        if (
            office_action_record_identifier_for_validation
            and record.office_action_record_identifier
            != office_action_record_identifier_for_validation
        ):
            warnings.warn(
                f"API returned record identifier '{record.office_action_record_identifier}' "
                f"but requested '{office_action_record_identifier_for_validation}'. "
                f"The mismatch may indicate an API data inconsistency.",
                USPTODataMismatchWarning,
                stacklevel=2,
            )
        return record

    @staticmethod
    def _require_record_identifier(office_action_record_identifier: str) -> str:
        """Return the office action record identifier without surrounding whitespace.

        A blank identifier makes the API return an arbitrary application, so the
        helper raises before any request is sent. Surrounding whitespace would be
        percent-encoded into the URL and turn a real record into an HTTP 404, so
        the helper strips the identifier and the caller uses the stripped value.

        Args:
            office_action_record_identifier: The identifier to check.

        Returns:
            str: The identifier with surrounding whitespace removed.

        Raises:
            ValueError: If the identifier is empty or whitespace only.
        """
        stripped_identifier = office_action_record_identifier.strip()
        if not stripped_identifier:
            raise ValueError("office_action_record_identifier must not be blank.")
        return stripped_identifier

    def _search_query(
        self,
        *,
        application_number_q: str | list[str] | None,
        patent_number_q: str | list[str] | None,
        document_code_q: str | list[str] | None,
        rejection_type_q: str | list[str] | None,
        group_art_unit_number_q: int | str | list[int | str] | None,
        invention_title_q: str | list[str] | None,
        office_action_text_q: str | list[str] | None,
        submission_date_from_q: str | None,
        submission_date_to_q: str | None,
        filing_date_from_q: str | None,
        filing_date_to_q: str | None,
    ) -> str | None:
        """Build the ``q`` value for the office action convenience filters."""
        return all_of(
            application_number("applicationNumberText", application_number_q),
            patent_number("patentNumber", patent_number_q),
            code("documentCode", document_code_q),
            code("rejectionTypeBag", rejection_type_q),
            code("groupArtUnitNumber", group_art_unit_number_q),
            text("inventionTitle", invention_title_q),
            text("officeActionText", office_action_text_q),
            date_range("submissionDate", submission_date_from_q, submission_date_to_q),
            date_range("filingDate", filing_date_from_q, filing_date_to_q),
        )

    def search(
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
        application_number_q: str | list[str] | None = None,
        patent_number_q: str | list[str] | None = None,
        document_code_q: str | list[str] | None = None,
        rejection_type_q: str | list[str] | None = None,
        group_art_unit_number_q: int | str | list[int | str] | None = None,
        invention_title_q: str | list[str] | None = None,
        office_action_text_q: str | list[str] | None = None,
        submission_date_from_q: str | None = None,
        submission_date_to_q: str | None = None,
        filing_date_from_q: str | None = None,
        filing_date_to_q: str | None = None,
        additional_query_params: dict[str, Any] | None = None,
    ) -> OASearchResponse:
        """Return office action records matching the given criteria.

        The method sends a GET request using query parameters, or a POST request
        if post_body is specified. A GET request takes either a direct query
        string or convenience parameters, which the method combines into a query
        string with AND.

        Each convenience filter takes one value or a list of values, and a
        record matches if the record matches any of them. Values are matched
        literally. A single word containing ``*`` or ``?`` is a wildcard
        pattern. Put other search syntax (``OR``, ``AND``, ranges) in
        ``query``. A code or identifier filter raises ``ValueError`` for a
        value the filter cannot read, before any request is sent.

        The ``office_action_text`` of each returned record holds only the first
        500 characters of the office action text, ending in " ...".

        Args:
            query: Direct query string in USPTO search syntax. The query takes
                precedence over the convenience filters.
            sort: Sort as "field order", e.g. "submissionDate desc". A list sends
                one sort parameter per key; the API rejects comma-joined keys.
            offset: Number of records to skip (pagination).
            limit: Maximum number of records to return.
            facets: Facet configuration string.
            fields: Specific fields to return.
            filters: Filter as "field value" (a space, not a colon), e.g.
                "documentCode CTNF".
            range_filters: Range filter as "field from:to", e.g.
                "submissionDate 2016-01-01:2016-12-31". The method sends the
                value as the ``rangeFilters`` parameter.
            post_body: Optional POST body for complex queries.
            application_number_q: Filter by application number.
                Any common form matches (``14/339,556``, ``14339556``).
            patent_number_q: Filter by patent number.
            document_code_q: Filter by office action document code ("CTNF" for a
                non-final rejection, "CTFR" for a final rejection).
            rejection_type_q: Filter by rejection type. The values are "101",
                "102", "103", "112", "DoublePatent", and "Other".
            group_art_unit_number_q: Filter by group art unit number.
            invention_title_q: Filter by invention title.
            office_action_text_q: Filter by words in the office action text. The
                search covers the full text, not only the first 500 characters
                that the record returns.
            submission_date_from_q: Filter office actions submitted from this date
                (YYYY-MM-DD).
            submission_date_to_q: Filter office actions submitted to this date
                (YYYY-MM-DD).
            filing_date_from_q: Filter applications filed from this date
                (YYYY-MM-DD).
            filing_date_to_q: Filter applications filed to this date (YYYY-MM-DD).
            additional_query_params: Additional custom query parameters.

        Returns:
            OASearchResponse: Response containing the matching office action records.

        Raises:
            USPTOApiNotFoundError: If no record matches the query. The API
                answers a search with no matches with HTTP 404.
            ValueError: If a convenience filter value cannot be read.

        Examples:
            # Search with direct query
            >>> response = client.search(query="applicationNumberText:14339556")

            # Search with convenience parameters
            >>> response = client.search(
            ...     application_number_q="14339556",
            ...     document_code_q=["CTNF", "CTFR"],
            ...     submission_date_from_q="2016-01-01",
            ...     sort="submissionDate asc",
            ... )
            >>> for record in response.office_action_data_bag:
            ...     print(record.office_action_record_identifier, record.submission_date)

            # Search with POST body
            >>> response = client.search(
            ...     post_body={
            ...         "q": "applicationNumberText:14339556",
            ...         "pagination": {"offset": 0, "limit": 2},
            ...     }
            ... )
        """
        endpoint = self.ENDPOINTS["search"]

        if post_body is not None:
            # POST request path
            return self._get_model(
                method="POST",
                endpoint=endpoint,
                response_class=OASearchResponse,
                json_data=post_body,
                params=additional_query_params,
            )

        # GET request path
        params: dict[str, Any] = {}
        final_q = query

        if final_q is None:
            final_q = self._search_query(
                application_number_q=application_number_q,
                patent_number_q=patent_number_q,
                document_code_q=document_code_q,
                rejection_type_q=rejection_type_q,
                group_art_unit_number_q=group_art_unit_number_q,
                invention_title_q=invention_title_q,
                office_action_text_q=office_action_text_q,
                submission_date_from_q=submission_date_from_q,
                submission_date_to_q=submission_date_to_q,
                filing_date_from_q=filing_date_from_q,
                filing_date_to_q=filing_date_to_q,
            )

        # Add parameters
        if final_q is not None:
            params["q"] = final_q
        if sort is not None:
            params["sort"] = sort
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
            response_class=OASearchResponse,
            params=params,
        )

    def get_record_by_id(
        self,
        office_action_record_identifier: str,
    ) -> OASearchRecord | None:
        """Retrieve a specific office action record by record identifier.

        The request sends no query parameters: with any present, the API
        rejects the request with HTTP 400. The record's ``office_action_text``
        holds only the first 500 characters of the office action text.

        Args:
            office_action_record_identifier: The unique identifier for the office
                action record (32 hexadecimal characters).

        Returns:
            Optional[OASearchRecord]: The office action record if found, None otherwise.

        Raises:
            ValueError: If office_action_record_identifier is empty or blank. A
                blank identifier makes the API return an arbitrary application.
            USPTOApiNotFoundError: If the API has no record with the identifier.
                The API answers an unknown identifier with HTTP 404.

        Examples:
            >>> record = client.get_record_by_id("00efb6cc483ed71b9cc1e9ca73880ae9")
            >>> print(record.application_number_text, record.document_code)
            14339556 CTNF
        """
        record_identifier = self._require_record_identifier(
            office_action_record_identifier
        )

        endpoint = self.ENDPOINTS["get_record_by_id"].format(
            officeActionRecordIdentifier=self._quote_path_value(record_identifier)
        )

        response_data = self._get_model(
            method="GET",
            endpoint=endpoint,
            response_class=OASearchResponse,
            params=None,
        )
        return self._get_record_from_response(
            response_data=response_data,
            office_action_record_identifier_for_validation=record_identifier,
        )

    def download_search_results(
        self,
        format: str = "json",
        query: str | None = None,
        sort: str | None = None,
        offset: int | None = None,
        limit: int | None = None,
        fields: str | None = None,
        filters: str | None = None,
        range_filters: str | None = None,
        # Convenience query parameters
        application_number_q: str | list[str] | None = None,
        patent_number_q: str | list[str] | None = None,
        document_code_q: str | list[str] | None = None,
        rejection_type_q: str | list[str] | None = None,
        group_art_unit_number_q: int | str | list[int | str] | None = None,
        invention_title_q: str | list[str] | None = None,
        office_action_text_q: str | list[str] | None = None,
        submission_date_from_q: str | None = None,
        submission_date_to_q: str | None = None,
        filing_date_from_q: str | None = None,
        filing_date_to_q: str | None = None,
        additional_query_params: dict[str, Any] | None = None,
        # File save options (for CSV format)
        file_name: str | None = None,
        destination: str | None = None,
        overwrite: bool = False,
    ) -> OASearchDownloadResponse | requests.Response | str:
        """Download office action search results in the specified format.

        The download endpoint is designed for bulk downloads of search results.
        The endpoint supports JSON and CSV formats and takes the same query
        and convenience filters as ``search``. The method sends a GET request.

        Each record in the download holds only the office action record
        identifier, application number, patent number, document code, document
        code description, submission date, and group art unit number. The
        download holds no office action text. The JSON response sends no
        ``count``.

        Each convenience filter takes one value or a list of values, and a
        record matches if the record matches any of them. Values are matched
        literally. A single word containing ``*`` or ``?`` is a wildcard
        pattern. Put other search syntax (``OR``, ``AND``, ranges) in
        ``query``. A code or identifier filter raises ``ValueError`` for a
        value the filter cannot read, before any request is sent.

        Args:
            format: Download format, either "json" or "csv". Defaults to "json".
            query: Direct query string in USPTO search syntax. The query takes
                precedence over the convenience filters.
            sort: Sort as "field order", e.g. "submissionDate asc".
            offset: Number of records to skip (pagination).
            limit: Maximum number of records to return.
            fields: Specific fields to return, comma-separated, e.g.
                "officeActionRecordIdentifier,submissionDate".
            filters: Filter as "field value" (a space, not a colon), e.g.
                "documentCode CTNF".
            range_filters: Range filter as "field from:to", e.g.
                "submissionDate 2016-01-01:2016-12-31". The method sends the
                value as the ``rangeFilters`` parameter.
            application_number_q: Filter by application number.
                Any common form matches (``14/339,556``, ``14339556``).
            patent_number_q: Filter by patent number.
            document_code_q: Filter by office action document code ("CTNF" for a
                non-final rejection, "CTFR" for a final rejection).
            rejection_type_q: Filter by rejection type. The values are "101",
                "102", "103", "112", "DoublePatent", and "Other".
            group_art_unit_number_q: Filter by group art unit number.
            invention_title_q: Filter by invention title.
            office_action_text_q: Filter by words in the office action text. The
                search covers the full text.
            submission_date_from_q: Filter office actions submitted from this date
                (YYYY-MM-DD).
            submission_date_to_q: Filter office actions submitted to this date
                (YYYY-MM-DD).
            filing_date_from_q: Filter applications filed from this date
                (YYYY-MM-DD).
            filing_date_to_q: Filter applications filed to this date (YYYY-MM-DD).
            additional_query_params: Additional custom query parameters.
            file_name: Optional file name for CSV downloads. Defaults to
                "oa_search_results.csv". The method ignores file_name for JSON.
            destination: Optional directory path to save the CSV file. If None,
                the method returns the streaming Response. The method ignores
                destination for JSON.
            overwrite: Whether to overwrite an existing file. Default False.

        Returns:
            Union[OASearchDownloadResponse, requests.Response, str]:
                - If format="json": Returns OASearchDownloadResponse
                - If format="csv" and destination is None: Returns streaming Response
                - If format="csv" and destination is set: Returns str path to saved file

        Raises:
            FileExistsError: If the CSV file exists and overwrite=False.
            ValueError: If a convenience filter value cannot be read.

        Examples:
            # Download a page of the office actions of an application as JSON
            >>> download = client.download_search_results(
            ...     format="json",
            ...     application_number_q="14339556",
            ...     sort="submissionDate asc",
            ...     fields="officeActionRecordIdentifier,submissionDate",
            ...     offset=2,
            ...     limit=2,
            ... )
            >>> for record in download.office_actions_data:
            ...     print(record.office_action_record_identifier, record.submission_date)
            799b98a860389790937e166b85e57754 2015-06-09
            2252dbb184af7fa841c96b43f5317b96 2015-11-06

            # Download CSV and save to file
            >>> file_path = client.download_search_results(
            ...     format="csv",
            ...     application_number_q="14339556",
            ...     destination="./downloads",
            ... )
            >>> print(f"Saved to: {file_path}")

            # Download CSV as streaming response (advanced usage)
            >>> response = client.download_search_results(
            ...     format="csv", application_number_q="14339556"
            ... )
            >>> with open("oa_search_results.csv", "wb") as f:
            ...     for chunk in response.iter_content(chunk_size=8192):
            ...         f.write(chunk)
        """
        endpoint = self.ENDPOINTS["download_search_results"]

        params: dict[str, Any] = {"format": format}
        final_q = query

        if final_q is None:
            final_q = self._search_query(
                application_number_q=application_number_q,
                patent_number_q=patent_number_q,
                document_code_q=document_code_q,
                rejection_type_q=rejection_type_q,
                group_art_unit_number_q=group_art_unit_number_q,
                invention_title_q=invention_title_q,
                office_action_text_q=office_action_text_q,
                submission_date_from_q=submission_date_from_q,
                submission_date_to_q=submission_date_to_q,
                filing_date_from_q=filing_date_from_q,
                filing_date_to_q=filing_date_to_q,
            )

        # Add parameters
        if final_q is not None:
            params["q"] = final_q
        if sort is not None:
            params["sort"] = sort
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
                response_class=OASearchDownloadResponse,
                params=params,
            )

        # For CSV or other formats, get the streaming response
        result = self._stream_request(method="GET", endpoint=endpoint, params=params)

        if destination is not None:
            # Save to file using the base class helper
            return self._save_response_to_file(
                response=result,
                destination=destination,
                file_name=file_name or "oa_search_results.csv",
                overwrite=overwrite,
            )

        # Return the streaming response for manual handling
        return result

    def get_office_action_text(
        self,
        office_action_record_identifier: str,
    ) -> str:
        """Return the full text of an office action.

        The search returns only the first 500 characters of each office action
        in ``office_action_text``. The method returns the whole office action.

        Args:
            office_action_record_identifier: The unique identifier for the office
                action record (32 hexadecimal characters).

        Returns:
            str: The full text of the office action.

        Raises:
            ValueError: If office_action_record_identifier is empty or blank.
            USPTOApiNotFoundError: If the API has no record with the identifier.
                The API answers an unknown identifier with HTTP 404.

        Examples:
            >>> text = client.get_office_action_text("00efb6cc483ed71b9cc1e9ca73880ae9")
            >>> print(text.splitlines()[1])
            DETAILED ACTION
        """
        record_identifier = self._require_record_identifier(
            office_action_record_identifier
        )

        endpoint = self.ENDPOINTS["office_action_text"].format(
            officeActionRecordIdentifier=self._quote_path_value(record_identifier)
        )
        return self._get_text("GET", endpoint)

    def download_office_action_text(
        self,
        office_action_record_identifier: str,
        destination: str | None = None,
        file_name: str | None = None,
        overwrite: bool = False,
    ) -> str:
        """Save the full text of an office action to a file.

        The search returns only the first 500 characters of each office action
        in ``office_action_text``. The file holds the whole office action as the
        raw UTF-8 bytes that the API sends. The method decodes nothing.

        The API names the download with a Content-Disposition name that ends in
        ``.text/plain``. The method ignores that name and saves the file as
        ``<office_action_record_identifier>.txt`` unless ``file_name`` is given.

        Args:
            office_action_record_identifier: The unique identifier for the office
                action record (32 hexadecimal characters).
            destination: Directory to save the file in. If None, the method saves
                the file in the current working directory.
            file_name: Optional file name. Defaults to
                ``<office_action_record_identifier>.txt``.
            overwrite: Whether to overwrite an existing file. Default False.

        Returns:
            str: The path of the saved file.

        Raises:
            ValueError: If office_action_record_identifier is empty or blank.
            USPTOApiNotFoundError: If the API has no record with the identifier.
                The API answers an unknown identifier with HTTP 404.
            FileExistsError: If the file exists and overwrite=False.

        Examples:
            >>> file_path = client.download_office_action_text(
            ...     "00efb6cc483ed71b9cc1e9ca73880ae9",
            ...     destination="./office_actions",
            ... )
            >>> print(f"Saved to: {file_path}")
        """
        record_identifier = self._require_record_identifier(
            office_action_record_identifier
        )

        endpoint = self.ENDPOINTS["office_action_text"].format(
            officeActionRecordIdentifier=self._quote_path_value(record_identifier)
        )
        response = self._stream_request("GET", endpoint)
        return self._save_response_to_file(
            response,
            destination,
            file_name or f"{record_identifier}.txt",
            overwrite,
        )

    def paginate(
        self, post_body: dict[str, Any] | None = None, **kwargs: Any
    ) -> Iterator[OASearchRecord]:
        """Provide an iterator to paginate through office action search results.

        The method fetches every office action record matching a search by
        handling pagination automatically. Both GET and POST requests work.

        The pagination logic manages the offset. Set the page size with
        ``limit`` (GET) or ``post_body["pagination"]["limit"]`` (POST).

        Results are sorted on ``officeActionRecordIdentifier`` last, ascending
        unless the caller's sort already includes the field. The API orders tied
        records differently on each request, so pages would otherwise repeat
        and skip records.

        Args:
            post_body: Optional POST body for complex search queries.
            **kwargs: Keyword arguments for GET-based pagination.

        Returns:
            Iterator[OASearchRecord]: An iterator yielding OASearchRecord objects,
                allowing iteration over all matching office action records across
                multiple pages of results.

        Examples:
            # GET pagination through all office actions of an application
            >>> for record in client.paginate(application_number_q="14339556"):
            ...     print(record.submission_date, record.document_code)

            # POST pagination with a date range
            >>> for record in client.paginate(
            ...     post_body={
            ...         "q": "applicationNumberText:14339556 AND submissionDate:>=2016-01-01"
            ...     }
            ... ):
            ...     print(record.office_action_record_identifier)
        """
        post_body, kwargs = self._with_tiebreak_sort(
            self.TIEBREAK_SORT_FIELD, post_body, kwargs
        )
        return self.paginate_results(
            method_name="search",
            response_container_attr="office_action_data_bag",
            post_body=post_body,
            **kwargs,
        )
