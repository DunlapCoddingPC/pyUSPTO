"""Tests for the OASearchClient in pyUSPTO.clients.oa_search.

This module tests OASearchClient initialization, search, lookup by record
identifier, and pagination.
"""

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from pyUSPTO.clients.oa_search import OASearchClient
from pyUSPTO.config import USPTOConfig
from pyUSPTO.models.oa_search import OASearchRecord, OASearchResponse
from pyUSPTO.warnings import USPTODataMismatchWarning

RECORD_ID = "00efb6cc483ed71b9cc1e9ca73880ae9"
SEARCH_ENDPOINT = "api/v1/patent/office-action/search"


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
