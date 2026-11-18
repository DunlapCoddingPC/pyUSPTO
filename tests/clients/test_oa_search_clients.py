"""Tests for the OASearchClient in pyUSPTO.clients.oa_search.

This module tests OASearchClient initialization, search, lookup by record
identifier, reading and downloading the full office action text, search result
downloads, and pagination.
"""

import io
import warnings
from collections.abc import Iterator
from datetime import date
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import requests

from pyUSPTO.clients.oa_search import OASearchClient
from pyUSPTO.config import USPTOConfig
from pyUSPTO.models.oa_search import (
    OASearchDownloadResponse,
    OASearchRecord,
    OASearchResponse,
)
from pyUSPTO.warnings import USPTODataMismatchWarning

RECORD_ID = "00efb6cc483ed71b9cc1e9ca73880ae9"
SEARCH_ENDPOINT = "api/v1/patent/office-action/search"
DOWNLOAD_ENDPOINT = "api/v1/patent/office-action/search/download"
TEXT_ENDPOINT = f"api/v1/patent/office-action/{RECORD_ID}/download/officeActionText"


# --- Fixtures ---
@pytest.fixture
def uspto_config() -> USPTOConfig:
    """Provides a USPTOConfig instance with a test API key."""
    return USPTOConfig(api_key="test_key")


@pytest.fixture
def client(uspto_config: USPTOConfig) -> OASearchClient:
    """Provides an OASearchClient instance."""
    return OASearchClient(config=uspto_config)


@pytest.fixture
def client_with_mocked_request(
    client: OASearchClient,
) -> Iterator[tuple[OASearchClient, MagicMock]]:
    """Provides a client with a mocked _get_model method."""
    with patch.object(client, "_get_model", autospec=True) as mock_get_model:
        yield client, mock_get_model


@pytest.fixture
def client_with_mocked_stream(
    client: OASearchClient,
) -> Iterator[tuple[OASearchClient, MagicMock]]:
    """Provides a client with a mocked _stream_request method."""
    with patch.object(client, "_stream_request", autospec=True) as mock_stream_request:
        mock_stream_request.return_value = MagicMock(spec=requests.Response)
        yield client, mock_stream_request


@pytest.fixture
def record() -> OASearchRecord:
    """Provides the office action record 00efb6cc483ed71b9cc1e9ca73880ae9."""
    return OASearchRecord(
        office_action_record_identifier=RECORD_ID,
        application_number_text="14339556",
        patent_number="9585397",
        document_code="CTNF",
        document_code_description_text="Non-Final Rejections",
        group_art_unit_number=1671,
    )


@pytest.fixture
def response_with_record(record: OASearchRecord) -> OASearchResponse:
    """Provides a response holding one record."""
    return OASearchResponse(
        count=1,
        request_identifier="test-request-id",
        office_action_data_bag=[record],
    )


@pytest.fixture
def response_empty() -> OASearchResponse:
    """Provides a response with no records."""
    return OASearchResponse(count=0, office_action_data_bag=[])


@pytest.fixture
def download_response() -> OASearchDownloadResponse:
    """Provides a download response holding one record of application 14339556."""
    return OASearchDownloadResponse(
        office_actions_data=[
            OASearchRecord(
                office_action_record_identifier="799b98a860389790937e166b85e57754",
                submission_date=date(2015, 6, 9),
            )
        ]
    )


@pytest.fixture
def two_pages() -> list[OASearchResponse]:
    """Provides two pages of the office actions of application 14339556.

    The count is the total across pages: three records, limit 2.
    """
    return [
        OASearchResponse(
            count=3,
            office_action_data_bag=[
                OASearchRecord(
                    office_action_record_identifier="51a99092698862e64446344c00beb3a7"
                ),
                OASearchRecord(
                    office_action_record_identifier="0c02d49c1dd0846ddf1bdf1c4cec6979"
                ),
            ],
        ),
        OASearchResponse(
            count=3,
            office_action_data_bag=[
                OASearchRecord(
                    office_action_record_identifier="799b98a860389790937e166b85e57754"
                ),
            ],
        ),
    ]


# --- Test Classes ---
class TestInit:
    """Tests for OASearchClient initialization."""

    def test_default_base_url(self, client: OASearchClient) -> None:
        assert client.base_url == "https://api.uspto.gov"

    def test_base_url_override(self, uspto_config: USPTOConfig) -> None:
        custom_url = "https://custom.api.test.com"

        client = OASearchClient(config=uspto_config, base_url=custom_url)

        assert client.base_url == custom_url

    def test_config_oa_search_base_url(self) -> None:
        config_url = "https://config.api.test.com"
        config = USPTOConfig(api_key="config_key", oa_search_base_url=config_url)

        client = OASearchClient(config=config)

        assert client.base_url == config_url
        assert client.config is config

    def test_without_config_reads_environment(self, monkeypatch: Any) -> None:
        monkeypatch.setenv("USPTO_API_KEY", "env_key")

        client = OASearchClient()

        assert client.config.api_key == "env_key"
        assert client._api_key == "env_key"


class TestSearch:
    """Tests for the search method."""

    def test_post_body_passthrough(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record
        post_body = {
            "q": "applicationNumberText:14339556",
            "pagination": {"offset": 0, "limit": 2},
        }

        result = client.search(post_body=post_body)

        mock_get_model.assert_called_once_with(
            method="POST",
            endpoint=SEARCH_ENDPOINT,
            response_class=OASearchResponse,
            json_data=post_body,
            params=None,
        )
        assert result is response_with_record

    def test_post_body_with_additional_query_params(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record
        post_body = {"q": "applicationNumberText:14339556"}

        client.search(
            post_body=post_body, additional_query_params={"customParam": "customValue"}
        )

        mock_get_model.assert_called_once_with(
            method="POST",
            endpoint=SEARCH_ENDPOINT,
            response_class=OASearchResponse,
            json_data=post_body,
            params={"customParam": "customValue"},
        )

    def test_direct_query(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        result = client.search(
            query="applicationNumberText:14339556", limit=10, offset=0
        )

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=SEARCH_ENDPOINT,
            response_class=OASearchResponse,
            params={
                "q": "applicationNumberText:14339556",
                "limit": 10,
                "offset": 0,
            },
        )
        assert result is response_with_record

    def test_defaults_send_offset_and_limit(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.search()

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=SEARCH_ENDPOINT,
            response_class=OASearchResponse,
            params={"offset": 0, "limit": 25},
        )

    def test_none_offset_and_limit_are_omitted(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.search(offset=None, limit=None)

        assert mock_get_model.call_args.kwargs["params"] == {}

    @pytest.mark.parametrize(
        ("kwargs", "expected_params"),
        [
            (
                {"sort": "submissionDate desc"},
                {"sort": "submissionDate desc"},
            ),
            (
                {"sort": ["submissionDate desc", "officeActionRecordIdentifier asc"]},
                {"sort": ["submissionDate desc", "officeActionRecordIdentifier asc"]},
            ),
            ({"facets": "documentCode"}, {"facets": "documentCode"}),
            (
                {"fields": "officeActionRecordIdentifier,submissionDate"},
                {"fields": "officeActionRecordIdentifier,submissionDate"},
            ),
            ({"filters": "documentCode CTNF"}, {"filters": "documentCode CTNF"}),
            (
                {"range_filters": "submissionDate 2016-01-01:2016-12-31"},
                {"rangeFilters": "submissionDate 2016-01-01:2016-12-31"},
            ),
        ],
    )
    def test_pass_through_parameters(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
        kwargs: dict[str, Any],
        expected_params: dict[str, Any],
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.search(**kwargs)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=SEARCH_ENDPOINT,
            response_class=OASearchResponse,
            params={"offset": 0, "limit": 25, **expected_params},
        )

    def test_query_wins_over_convenience_filter(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.search(query="applicationNumberText:14339556", patent_number_q="9585397")

        assert (
            mock_get_model.call_args.kwargs["params"]["q"]
            == "applicationNumberText:14339556"
        )

    def test_additional_query_params_merged_last(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.search(
            query="applicationNumberText:14339556",
            additional_query_params={"customParam": "customValue", "limit": 5},
        )

        assert mock_get_model.call_args.kwargs["params"] == {
            "q": "applicationNumberText:14339556",
            "offset": 0,
            "limit": 5,
            "customParam": "customValue",
        }

    @pytest.mark.parametrize(
        ("kwargs", "expected_q"),
        [
            (
                {"application_number_q": "14/339,556"},
                "applicationNumberText:14339556",
            ),
            ({"patent_number_q": "9585397"}, "patentNumber:9585397"),
            (
                {"document_code_q": ["CTNF", "CTFR"]},
                "documentCode:(CTNF OR CTFR)",
            ),
            (
                {"rejection_type_q": "DoublePatent"},
                "rejectionTypeBag:DoublePatent",
            ),
            ({"group_art_unit_number_q": 1671}, "groupArtUnitNumber:1671"),
            (
                {"invention_title_q": "PEROXYCARBOXYLIC ACID"},
                'inventionTitle:"PEROXYCARBOXYLIC ACID"',
            ),
            (
                {"office_action_text_q": "double patenting"},
                'officeActionText:"double patenting"',
            ),
            (
                {
                    "submission_date_from_q": "2016-01-01",
                    "submission_date_to_q": "2016-12-31",
                },
                "submissionDate:[2016-01-01 TO 2016-12-31]",
            ),
            (
                {"submission_date_from_q": "2016-01-01"},
                "submissionDate:>=2016-01-01",
            ),
            (
                {"submission_date_to_q": "2016-12-31"},
                "submissionDate:<=2016-12-31",
            ),
            (
                {"filing_date_from_q": "2014-07-24"},
                "filingDate:>=2014-07-24",
            ),
            ({"filing_date_to_q": "2014-07-24"}, "filingDate:<=2014-07-24"),
            (
                {
                    "application_number_q": "14339556",
                    "patent_number_q": "9585397",
                },
                "applicationNumberText:14339556 AND patentNumber:9585397",
            ),
            (
                {
                    "filing_date_to_q": "2014-07-24",
                    "submission_date_from_q": "2016-01-01",
                    "submission_date_to_q": "2016-12-31",
                    "office_action_text_q": "double patenting",
                    "invention_title_q": "PEROXYCARBOXYLIC ACID",
                    "group_art_unit_number_q": 1671,
                    "rejection_type_q": "DoublePatent",
                    "document_code_q": ["CTNF", "CTFR"],
                    "patent_number_q": "9585397",
                    "application_number_q": "14339556",
                },
                "applicationNumberText:14339556"
                " AND patentNumber:9585397"
                " AND documentCode:(CTNF OR CTFR)"
                " AND rejectionTypeBag:DoublePatent"
                " AND groupArtUnitNumber:1671"
                ' AND inventionTitle:"PEROXYCARBOXYLIC ACID"'
                ' AND officeActionText:"double patenting"'
                " AND submissionDate:[2016-01-01 TO 2016-12-31]"
                " AND filingDate:<=2014-07-24",
            ),
        ],
    )
    def test_search_convenience_filters(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
        kwargs: dict[str, Any],
        expected_q: str,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.search(**kwargs)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=SEARCH_ENDPOINT,
            response_class=OASearchResponse,
            params={"q": expected_q, "offset": 0, "limit": 25},
        )

    def test_search_bad_code_raises(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        with pytest.raises(ValueError, match="query"):
            client.search(document_code_q="CTNF OR CTFR")

        mock_get_model.assert_not_called()


class TestGetRecordById:
    """Tests for the get_record_by_id method."""

    def test_get_request_sends_no_params(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        client.get_record_by_id(RECORD_ID)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=f"api/v1/patent/office-action/{RECORD_ID}",
            response_class=OASearchResponse,
            params=None,
        )

    def test_returns_record(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
        record: OASearchRecord,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        result = client.get_record_by_id(RECORD_ID)

        assert result is record

    def test_empty_bag_returns_none(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_empty: OASearchResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_empty

        assert client.get_record_by_id(RECORD_ID) is None

    def test_mismatched_identifier_warns(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
        record: OASearchRecord,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        with pytest.warns(USPTODataMismatchWarning, match=RECORD_ID):
            result = client.get_record_by_id("51a99092698862e64446344c00beb3a7")

        assert result is record

    def test_surrounding_whitespace_is_stripped(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        response_with_record: OASearchResponse,
        record: OASearchRecord,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_record

        with warnings.catch_warnings():
            warnings.simplefilter("error", USPTODataMismatchWarning)
            result = client.get_record_by_id(f" {RECORD_ID}\n")

        assert result is record
        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=f"api/v1/patent/office-action/{RECORD_ID}",
            response_class=OASearchResponse,
            params=None,
        )

    @pytest.mark.parametrize("blank", ["", "  "])
    def test_blank_identifier_raises(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        blank: str,
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        with pytest.raises(
            ValueError, match="office_action_record_identifier must not be blank."
        ):
            client.get_record_by_id(blank)

        mock_get_model.assert_not_called()

    def test_slash_in_identifier_is_percent_encoded(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        identifier = f"{RECORD_ID}/../search"
        mock_get_model.return_value = OASearchResponse(
            count=1,
            office_action_data_bag=[
                OASearchRecord(office_action_record_identifier=identifier)
            ],
        )

        client.get_record_by_id(identifier)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=f"api/v1/patent/office-action/{RECORD_ID}%2F..%2Fsearch",
            response_class=OASearchResponse,
            params=None,
        )


class TestDownloadSearchResults:
    """Tests for the download_search_results method."""

    def test_json_parses_download_response(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        result = client.download_search_results(
            format="json", query="applicationNumberText:14339556"
        )

        assert result is download_response
        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            response_class=OASearchDownloadResponse,
            params={"format": "json", "q": "applicationNumberText:14339556"},
        )

    def test_format_defaults_to_json(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        client.download_search_results()

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            response_class=OASearchDownloadResponse,
            params={"format": "json"},
        )

    def test_format_is_case_insensitive(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        result = client.download_search_results(format="JSON")

        assert result is download_response
        assert mock_get_model.call_args.kwargs["params"] == {"format": "JSON"}

    def test_csv_without_destination_returns_stream_response(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream

        result = client.download_search_results(
            format="csv", query="applicationNumberText:14339556"
        )

        assert result is mock_stream_request.return_value
        mock_stream_request.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            params={"format": "csv", "q": "applicationNumberText:14339556"},
        )

    def test_csv_with_destination_saves_file(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / "oa_search_results.csv")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            result = client.download_search_results(
                format="csv",
                application_number_q="14339556",
                destination=str(tmp_path),
            )

        assert result == expected_path
        mock_save.assert_called_once_with(
            response=mock_stream_request.return_value,
            destination=str(tmp_path),
            file_name="oa_search_results.csv",
            overwrite=False,
        )

    def test_csv_custom_file_name_and_overwrite_pass_through(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / "app_14339556.csv")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            result = client.download_search_results(
                format="csv",
                application_number_q="14339556",
                destination=str(tmp_path),
                file_name="app_14339556.csv",
                overwrite=True,
            )

        assert result == expected_path
        mock_save.assert_called_once_with(
            response=mock_stream_request.return_value,
            destination=str(tmp_path),
            file_name="app_14339556.csv",
            overwrite=True,
        )

    def test_file_options_are_ignored_for_json(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
        tmp_path: Any,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        with patch.object(client, "_save_response_to_file", autospec=True) as mock_save:
            result = client.download_search_results(
                format="json", destination=str(tmp_path), file_name="ignored.csv"
            )

        assert result is download_response
        mock_save.assert_not_called()

    @pytest.mark.parametrize(
        ("kwargs", "expected_params"),
        [
            ({"sort": "submissionDate asc"}, {"sort": "submissionDate asc"}),
            ({"offset": 2}, {"offset": 2}),
            ({"limit": 2}, {"limit": 2}),
            (
                {"fields": "officeActionRecordIdentifier,submissionDate"},
                {"fields": "officeActionRecordIdentifier,submissionDate"},
            ),
            ({"filters": "documentCode CTNF"}, {"filters": "documentCode CTNF"}),
            (
                {"range_filters": "submissionDate 2016-01-01:2016-12-31"},
                {"rangeFilters": "submissionDate 2016-01-01:2016-12-31"},
            ),
            (
                {"additional_query_params": {"customParam": "customValue"}},
                {"customParam": "customValue"},
            ),
        ],
    )
    def test_pass_through_parameters(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
        kwargs: dict[str, Any],
        expected_params: dict[str, Any],
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        client.download_search_results(**kwargs)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            response_class=OASearchDownloadResponse,
            params={"format": "json", **expected_params},
        )

    def test_query_wins_over_convenience_filter(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        client.download_search_results(
            query="applicationNumberText:14339556", patent_number_q="9585397"
        )

        assert (
            mock_get_model.call_args.kwargs["params"]["q"]
            == "applicationNumberText:14339556"
        )

    def test_convenience_filter_builds_q(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        client.download_search_results(application_number_q="14/339,556")

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            response_class=OASearchDownloadResponse,
            params={"format": "json", "q": "applicationNumberText:14339556"},
        )

    def test_every_convenience_filter_is_forwarded(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        download_response: OASearchDownloadResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = download_response

        client.download_search_results(
            application_number_q="14339556",
            patent_number_q="9585397",
            document_code_q=["CTNF", "CTFR"],
            rejection_type_q="DoublePatent",
            group_art_unit_number_q=1671,
            invention_title_q="PEROXYCARBOXYLIC ACID",
            office_action_text_q="double patenting",
            submission_date_from_q="2016-01-01",
            submission_date_to_q="2016-12-31",
            filing_date_from_q="2014-07-01",
            filing_date_to_q="2014-07-31",
        )

        assert mock_get_model.call_args.kwargs["params"]["q"] == (
            "applicationNumberText:14339556"
            " AND patentNumber:9585397"
            " AND documentCode:(CTNF OR CTFR)"
            " AND rejectionTypeBag:DoublePatent"
            " AND groupArtUnitNumber:1671"
            ' AND inventionTitle:"PEROXYCARBOXYLIC ACID"'
            ' AND officeActionText:"double patenting"'
            " AND submissionDate:[2016-01-01 TO 2016-12-31]"
            " AND filingDate:[2014-07-01 TO 2014-07-31]"
        )

    def test_convenience_filters_apply_to_csv(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream

        client.download_search_results(
            format="csv",
            application_number_q="14339556",
            document_code_q=["CTNF", "CTFR"],
        )

        mock_stream_request.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            params={
                "format": "csv",
                "q": "applicationNumberText:14339556 AND documentCode:(CTNF OR CTFR)",
            },
        )

    def test_bad_code_raises_before_any_request(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        with patch.object(client, "_stream_request", autospec=True) as mock_stream:
            with pytest.raises(ValueError, match="query"):
                client.download_search_results(
                    format="csv", document_code_q="CTNF OR CTFR"
                )

        mock_get_model.assert_not_called()
        mock_stream.assert_not_called()


class TestPaginate:
    """Tests for the paginate method."""

    def test_get_calls_paginate_results_with_tiebreak_sort(
        self, client: OASearchClient
    ) -> None:
        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            result = client.paginate(application_number_q="14339556", limit=2)

        mock_paginate.assert_called_once_with(
            method_name="search",
            response_container_attr="office_action_data_bag",
            post_body=None,
            application_number_q="14339556",
            limit=2,
            sort=["officeActionRecordIdentifier asc"],
        )
        assert result is mock_paginate.return_value

    def test_get_appends_tiebreak_to_caller_sort(self, client: OASearchClient) -> None:
        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            client.paginate(query="q", sort="submissionDate asc")

        assert mock_paginate.call_args.kwargs["sort"] == [
            "submissionDate asc",
            "officeActionRecordIdentifier asc",
        ]

    def test_post_adds_tiebreak_to_body_sort(self, client: OASearchClient) -> None:
        post_body: dict[str, Any] = {
            "q": "applicationNumberText:14339556",
            "pagination": {"limit": 2},
        }

        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            client.paginate(post_body=post_body)

        mock_paginate.assert_called_once_with(
            method_name="search",
            response_container_attr="office_action_data_bag",
            post_body={
                "q": "applicationNumberText:14339556",
                "pagination": {"limit": 2},
                "sort": [{"field": "officeActionRecordIdentifier", "order": "asc"}],
            },
        )
        assert "sort" not in post_body

    def test_get_yields_every_record_in_order(
        self,
        client_with_mocked_request: tuple[OASearchClient, MagicMock],
        two_pages: list[OASearchResponse],
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.side_effect = two_pages

        results = list(client.paginate(application_number_q="14339556", limit=2))

        assert [r.office_action_record_identifier for r in results] == [
            "51a99092698862e64446344c00beb3a7",
            "0c02d49c1dd0846ddf1bdf1c4cec6979",
            "799b98a860389790937e166b85e57754",
        ]
        assert [c.kwargs["params"] for c in mock_get_model.call_args_list] == [
            {
                "q": "applicationNumberText:14339556",
                "sort": ["officeActionRecordIdentifier asc"],
                "offset": 0,
                "limit": 2,
            },
            {
                "q": "applicationNumberText:14339556",
                "sort": ["officeActionRecordIdentifier asc"],
                "offset": 2,
                "limit": 2,
            },
        ]


class TestOfficeActionText:
    """Tests for the get_office_action_text and download_office_action_text methods."""

    @pytest.fixture
    def client_with_mocked_text(
        self, client: OASearchClient
    ) -> Iterator[tuple[OASearchClient, MagicMock]]:
        """Provides a client with a mocked _get_text method."""
        with patch.object(client, "_get_text", autospec=True) as mock_get_text:
            mock_get_text.return_value = "Applicant’s remarks §"
            yield client, mock_get_text

    def test_get_text_calls_get_text_and_returns_its_value(
        self,
        client_with_mocked_text: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_get_text = client_with_mocked_text

        result = client.get_office_action_text(RECORD_ID)

        assert result == "Applicant’s remarks §"
        mock_get_text.assert_called_once_with("GET", TEXT_ENDPOINT)

    def test_get_text_slash_in_identifier_is_percent_encoded(
        self,
        client_with_mocked_text: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_get_text = client_with_mocked_text

        client.get_office_action_text(f"{RECORD_ID}/../search")

        mock_get_text.assert_called_once_with(
            "GET",
            f"api/v1/patent/office-action/{RECORD_ID}%2F..%2Fsearch"
            "/download/officeActionText",
        )

    def test_get_text_surrounding_whitespace_is_stripped(
        self,
        client_with_mocked_text: tuple[OASearchClient, MagicMock],
    ) -> None:
        client, mock_get_text = client_with_mocked_text

        client.get_office_action_text(f" {RECORD_ID}\n")

        mock_get_text.assert_called_once_with("GET", TEXT_ENDPOINT)

    @pytest.mark.parametrize("blank", ["", "  "])
    def test_get_text_blank_identifier_raises(
        self,
        client_with_mocked_text: tuple[OASearchClient, MagicMock],
        blank: str,
    ) -> None:
        client, mock_get_text = client_with_mocked_text

        with pytest.raises(
            ValueError, match="office_action_record_identifier must not be blank."
        ):
            client.get_office_action_text(blank)

        mock_get_text.assert_not_called()

    def test_download_defaults_file_name_to_identifier_txt(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / f"{RECORD_ID}.txt")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            result = client.download_office_action_text(RECORD_ID)

        assert result == expected_path
        mock_stream_request.assert_called_once_with("GET", TEXT_ENDPOINT)
        mock_save.assert_called_once_with(
            mock_stream_request.return_value,
            None,
            f"{RECORD_ID}.txt",
            False,
        )

    def test_download_slash_in_identifier_is_percent_encoded(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream

        with patch.object(
            client,
            "_save_response_to_file",
            autospec=True,
            return_value=str(tmp_path / "saved.txt"),
        ):
            client.download_office_action_text(f"{RECORD_ID}/../search")

        mock_stream_request.assert_called_once_with(
            "GET",
            f"api/v1/patent/office-action/{RECORD_ID}%2F..%2Fsearch"
            "/download/officeActionText",
        )

    def test_download_surrounding_whitespace_is_stripped(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / f"{RECORD_ID}.txt")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            client.download_office_action_text(f" {RECORD_ID}\n")

        mock_stream_request.assert_called_once_with("GET", TEXT_ENDPOINT)
        mock_save.assert_called_once_with(
            mock_stream_request.return_value,
            None,
            f"{RECORD_ID}.txt",
            False,
        )

    def test_download_custom_file_name_destination_and_overwrite_pass_through(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / "ctnf_2016-03-01.txt")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            result = client.download_office_action_text(
                RECORD_ID,
                destination=str(tmp_path),
                file_name="ctnf_2016-03-01.txt",
                overwrite=True,
            )

        assert result == expected_path
        mock_save.assert_called_once_with(
            mock_stream_request.return_value,
            str(tmp_path),
            "ctnf_2016-03-01.txt",
            True,
        )

    @pytest.mark.parametrize("blank", ["", "  "])
    def test_download_blank_identifier_raises(
        self,
        client_with_mocked_stream: tuple[OASearchClient, MagicMock],
        blank: str,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream

        with (
            patch.object(client, "_get_text", autospec=True) as mock_get_text,
            pytest.raises(
                ValueError, match="office_action_record_identifier must not be blank."
            ),
        ):
            client.download_office_action_text(blank)

        mock_stream_request.assert_not_called()
        mock_get_text.assert_not_called()

    def test_download_saves_raw_bytes_under_identifier_name(
        self, client: OASearchClient, tmp_path: Any
    ) -> None:
        """Test the saved file ignores the Content-Disposition name and keeps the bytes."""
        body = "Applicant’s remarks §\n“quoted”".encode()
        response = requests.Response()
        response.status_code = 200
        response.headers["Content-Type"] = "text/plain"
        response.headers["Content-Disposition"] = (
            'attachment;filename="results-2026-11-18T22-04-38.text/plain"'
        )
        response.raw = io.BytesIO(body)

        with patch.object(
            client, "_execute_request", autospec=True, return_value=response
        ) as mock_execute:
            result = client.download_office_action_text(
                RECORD_ID, destination=str(tmp_path)
            )

        mock_execute.assert_called_once_with(
            method="GET",
            url=f"{client.base_url}/{TEXT_ENDPOINT}",
            params=None,
            json_data=None,
            stream=True,
        )
        expected_path = tmp_path / f"{RECORD_ID}.txt"
        assert result == str(expected_path)
        assert expected_path.read_bytes() == body
        assert [p.name for p in tmp_path.iterdir()] == [f"{RECORD_ID}.txt"]
