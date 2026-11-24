"""Tests for the TrademarkDecisionsClient in pyUSPTO.clients.trademark_decisions.

This module tests TrademarkDecisionsClient initialization, search, lookup by
document identifier, search result downloads, Administrative PDF downloads, and
pagination.
"""

import io
import warnings
from collections.abc import Iterator
from datetime import date
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
import requests

from pyUSPTO.clients.trademark_decisions import TrademarkDecisionsClient
from pyUSPTO.config import USPTOConfig
from pyUSPTO.models.trademark_decisions import (
    TrademarkDecision,
    TrademarkDecisionResponse,
)
from pyUSPTO.warnings import USPTODataMismatchWarning

ER_ID = "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed"
ADMIN_ID = "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b"
SERIAL_IDS = [
    "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed",
    "849017ca8b54a20ee89a2748aa49ec98af4821419cb0dd15b3635990a0428dd2",
    "84fb0f4a2ccb648d275dbe12ce051f47fdd492065c0eba1462055897fa75acbc",
    "a9fc9ddd4d3a82dadf4289d505b71fcd84003ed24c87b062f065480bbeb28e35",
]
SEARCH_ENDPOINT = "api/v1/trademark/decision-proceeding/search"
BY_ID_ENDPOINT = f"api/v1/trademark/decision-proceeding/search/{ER_ID}"
DOWNLOAD_ENDPOINT = "api/v1/trademark/decision-proceeding/search/download"
ADMIN_PDF_URL = (
    "https://api.uspto.gov/api/v1/trademark/decision-proceeding/file/"
    f"proceedings-decisions/{ADMIN_ID}.pdf"
)
DEFAULT_PAGINATION_SORT = [
    "decisionActionDate desc",
    "fileSize asc",
    "petitionNumber asc",
    "serialNumber asc",
    "partyName asc",
    "documentTypeDescriptionText asc",
]


# --- Fixtures ---
@pytest.fixture
def uspto_config() -> USPTOConfig:
    """Provides a USPTOConfig instance with a test API key."""
    return USPTOConfig(api_key="test_key")


@pytest.fixture
def client(uspto_config: USPTOConfig) -> TrademarkDecisionsClient:
    """Provides a TrademarkDecisionsClient instance."""
    return TrademarkDecisionsClient(config=uspto_config)


@pytest.fixture
def client_with_mocked_request(
    client: TrademarkDecisionsClient,
) -> Iterator[tuple[TrademarkDecisionsClient, MagicMock]]:
    """Provides a client with a mocked _get_model method."""
    with patch.object(client, "_get_model", autospec=True) as mock_get_model:
        yield client, mock_get_model


@pytest.fixture
def client_with_mocked_stream(
    client: TrademarkDecisionsClient,
) -> Iterator[tuple[TrademarkDecisionsClient, MagicMock]]:
    """Provides a client with a mocked _stream_request method."""
    with patch.object(client, "_stream_request", autospec=True) as mock_stream_request:
        mock_stream_request.return_value = MagicMock(spec=requests.Response)
        yield client, mock_stream_request


@pytest.fixture
def admin_decision() -> TrademarkDecision:
    """Provides the Administrative record 643277abad9b..."""
    return TrademarkDecision(
        document_identifier=ADMIN_ID,
        decision_proceeding_category="Administrative",
        decision_action_date=date(2023, 1, 17),
        party_name="In re Jerome Eady, Jr.",
        file_name="tm-show-cause-order-jerome-eady-redacted.pdf",
        file_size=1700,
        file_download_uri=ADMIN_PDF_URL,
    )


@pytest.fixture
def decision() -> TrademarkDecision:
    """Provides the ExpungReexam record 31f495511bad..."""
    return TrademarkDecision(
        document_identifier=ER_ID,
        decision_proceeding_category="ExpungReexam",
        decision_action_date=date(2023, 1, 2),
        serial_number=86853515,
        registration_number=5367228,
        petition_number="2023-100276E",
        mark_literal_text="HUAWEI P15",
    )


@pytest.fixture
def response_with_decision(decision: TrademarkDecision) -> TrademarkDecisionResponse:
    """Provides a response holding one record."""
    return TrademarkDecisionResponse(
        count=1,
        request_identifier="ec1e9dbd-7e3e-4a34-91e1-64b3a4b47a36",
        trademark_decisions_data_bag=[decision],
    )


@pytest.fixture
def response_empty() -> TrademarkDecisionResponse:
    """Provides a response with no records."""
    return TrademarkDecisionResponse(count=0, trademark_decisions_data_bag=[])


@pytest.fixture
def two_pages() -> list[TrademarkDecisionResponse]:
    """Provides two pages of the four serial 86853515 records, limit 2."""
    return [
        TrademarkDecisionResponse(
            count=4,
            trademark_decisions_data_bag=[
                TrademarkDecision(document_identifier=SERIAL_IDS[0]),
                TrademarkDecision(document_identifier=SERIAL_IDS[1]),
            ],
        ),
        TrademarkDecisionResponse(
            count=4,
            trademark_decisions_data_bag=[
                TrademarkDecision(document_identifier=SERIAL_IDS[2]),
                TrademarkDecision(document_identifier=SERIAL_IDS[3]),
            ],
        ),
    ]


# --- Test Classes ---
class TestInit:
    """Tests for TrademarkDecisionsClient initialization."""

    def test_default_base_url(self, client: TrademarkDecisionsClient) -> None:
        assert client.base_url == "https://api.uspto.gov"

    def test_base_url_override(self, uspto_config: USPTOConfig) -> None:
        custom_url = "https://custom.api.test.com"

        client = TrademarkDecisionsClient(config=uspto_config, base_url=custom_url)

        assert client.base_url == custom_url

    def test_config_trademark_decisions_base_url(self) -> None:
        config_url = "https://config.api.test.com"
        config = USPTOConfig(
            api_key="config_key", trademark_decisions_base_url=config_url
        )

        client = TrademarkDecisionsClient(config=config)

        assert client.base_url == config_url
        assert client.config is config

    def test_without_config_reads_environment(self, monkeypatch: Any) -> None:
        monkeypatch.setenv("USPTO_API_KEY", "env_key")
        monkeypatch.setenv(
            "USPTO_TRADEMARK_DECISIONS_BASE_URL", "https://tmdecisions.example.com"
        )

        client = TrademarkDecisionsClient()

        assert client.config.api_key == "env_key"
        assert client._api_key == "env_key"
        assert client.base_url == "https://tmdecisions.example.com"


class TestSearchDecisions:
    """Tests for the search_decisions method."""

    def test_post_body_passthrough(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision
        post_body = {
            "q": "serialNumber:86853515",
            "sort": [{"field": "decisionActionDate", "order": "asc"}],
            "pagination": {"offset": 0, "limit": 2},
        }

        result = client.search_decisions(post_body=post_body)

        mock_get_model.assert_called_once_with(
            method="POST",
            endpoint=SEARCH_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            json_data=post_body,
            params=None,
        )
        assert result is response_with_decision

    def test_post_body_with_additional_query_params(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision
        post_body = {"q": "serialNumber:86853515"}

        client.search_decisions(
            post_body=post_body, additional_query_params={"extra": "value"}
        )

        mock_get_model.assert_called_once_with(
            method="POST",
            endpoint=SEARCH_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            json_data=post_body,
            params={"extra": "value"},
        )

    def test_direct_query(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision

        result = client.search_decisions(query="serialNumber:86853515", limit=10)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=SEARCH_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            params={"q": "serialNumber:86853515", "offset": 0, "limit": 10},
        )
        assert result is response_with_decision

    def test_defaults_send_offset_and_limit(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions()

        assert mock_get_model.call_args.kwargs["params"] == {"offset": 0, "limit": 25}

    def test_none_offset_and_limit_are_omitted(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions(offset=None, limit=None)

        assert mock_get_model.call_args.kwargs["params"] == {}

    def test_sort_string_sent_as_is(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions(sort="decisionActionDate desc")

        assert mock_get_model.call_args.kwargs["params"]["sort"] == (
            "decisionActionDate desc"
        )

    def test_sort_list_sent_comma_joined(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions(sort=["decisionActionDate desc", "fileSize asc"])

        assert mock_get_model.call_args.kwargs["params"]["sort"] == (
            "decisionActionDate desc,fileSize asc"
        )

    def test_pass_through_parameters(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions(
            facets="decisionProceedingCategory",
            fields="serialNumber,decisionActionDate",
            filters="decisionProceedingCategory Administrative",
            range_filters="decisionActionDate 2025-01-01:2025-12-31",
        )

        assert mock_get_model.call_args.kwargs["params"] == {
            "offset": 0,
            "limit": 25,
            "facets": "decisionProceedingCategory",
            "fields": "serialNumber,decisionActionDate",
            "filters": "decisionProceedingCategory Administrative",
            "rangeFilters": "decisionActionDate 2025-01-01:2025-12-31",
        }

    def test_query_wins_over_convenience_filter(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions(
            query="registrationNumber:5367228", serial_number_q=86853515
        )

        assert mock_get_model.call_args.kwargs["params"]["q"] == (
            "registrationNumber:5367228"
        )

    def test_additional_query_params_merged(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.search_decisions(
            serial_number_q=86853515, additional_query_params={"limit": 5}
        )

        assert mock_get_model.call_args.kwargs["params"] == {
            "q": "serialNumber:86853515",
            "offset": 0,
            "limit": 5,
        }


@pytest.mark.parametrize(
    ("kwargs", "expected_q"),
    [
        ({"serial_number_q": 86853515}, "serialNumber:86853515"),
        (
            {"serial_number_q": [86853515, 86694447]},
            "serialNumber:(86853515 OR 86694447)",
        ),
        ({"registration_number_q": "5367228"}, "registrationNumber:5367228"),
        ({"petition_number_q": "PDIR-2023-000004"}, "petitionNumber:PDIR-2023-000004"),
        (
            {"decision_proceeding_category_q": "ExpungReexam"},
            "decisionProceedingCategory:ExpungReexam",
        ),
        (
            {"proceeding_type_category_q": "EXPUNGEMENT"},
            "proceedingTypeCategory:EXPUNGEMENT",
        ),
        (
            {"document_type_q": "Show-cause"},
            'documentTypeDescriptionText:"Show-cause"',
        ),
        ({"filing_basis_q": "44(e)"}, 'filingBasis:"44(e)"'),
        ({"mark_q": "HUAWEI P15"}, 'markLiteralText:"HUAWEI P15"'),
        (
            {"registrant_name_q": "Huawei Technologies Co., Ltd."},
            'registrantName:"Huawei Technologies Co., Ltd."',
        ),
        (
            {"petitioner_name_q": "Knobbe Martens Olson & Bear, LLP"},
            'petitionerName:"Knobbe Martens Olson & Bear, LLP"',
        ),
        (
            {"party_name_q": "In re Jerome Eady, Jr."},
            'partyName:"In re Jerome Eady, Jr."',
        ),
        ({"registrant_country_q": "CHINA"}, "registrantCitizenshipCountryName:CHINA"),
        ({"ocr_text_q": "Huawei"}, "ocrSearchText:Huawei"),
        (
            {
                "decision_date_from_q": "2023-09-01",
                "decision_date_to_q": "2023-09-30",
            },
            "decisionActionDate:[2023-09-01 TO 2023-09-30]",
        ),
        ({"decision_date_from_q": "2023-05-01"}, "decisionActionDate:>=2023-05-01"),
        ({"decision_date_to_q": "2023-01-02"}, "decisionActionDate:<=2023-01-02"),
        ({"precedential_q": False}, "precedentialIndicator:false"),
        ({"initiated_by_director_q": True}, "initiatedByDirectorIndicator:true"),
        (
            {"serial_number_q": 86853515, "decision_proceeding_category_q": "ExpungReexam"},
            "serialNumber:86853515 AND decisionProceedingCategory:ExpungReexam",
        ),
    ],
)
def test_convenience_filters(
    client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    kwargs: dict[str, Any],
    expected_q: str,
) -> None:
    client, mock_get_model = client_with_mocked_request

    client.search_decisions(**kwargs)

    assert mock_get_model.call_args.kwargs["params"] == {
        "q": expected_q,
        "offset": 0,
        "limit": 25,
    }


def test_bad_code_filter_raises(
    client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
) -> None:
    client, mock_get_model = client_with_mocked_request

    with pytest.raises(ValueError, match="petitionNumber filter cannot read"):
        client.search_decisions(petition_number_q="A OR B")

    mock_get_model.assert_not_called()


class TestGetDecisionById:
    """Tests for the get_decision_by_id method."""

    def test_get_request_sends_no_params(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision

        client.get_decision_by_id(ER_ID)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=BY_ID_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            params=None,
        )

    def test_returns_decision(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
        decision: TrademarkDecision,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision

        assert client.get_decision_by_id(ER_ID) is decision

    def test_empty_bag_returns_none(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_empty: TrademarkDecisionResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_empty

        assert client.get_decision_by_id(ER_ID) is None

    def test_mismatched_identifier_warns(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
        decision: TrademarkDecision,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision

        with pytest.warns(USPTODataMismatchWarning, match=ER_ID):
            result = client.get_decision_by_id(ADMIN_ID)

        assert result is decision

    @pytest.mark.parametrize("blank", ["", "  "])
    def test_blank_identifier_raises(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        blank: str,
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        with pytest.raises(
            ValueError, match="document_identifier must not be blank."
        ):
            client.get_decision_by_id(blank)

        mock_get_model.assert_not_called()

    @pytest.mark.parametrize("padded", [f"{ER_ID}\n", f"  {ER_ID}  "])
    def test_surrounding_whitespace_is_stripped(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
        decision: TrademarkDecision,
        padded: str,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision

        with warnings.catch_warnings():
            warnings.simplefilter("error", USPTODataMismatchWarning)
            result = client.get_decision_by_id(padded)

        assert result is decision
        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=BY_ID_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            params=None,
        )

    def test_slash_in_identifier_is_percent_encoded(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        identifier = f"{ER_ID}/../download"
        mock_get_model.return_value = TrademarkDecisionResponse(
            count=1,
            trademark_decisions_data_bag=[
                TrademarkDecision(document_identifier=identifier)
            ],
        )

        client.get_decision_by_id(identifier)

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=f"{SEARCH_ENDPOINT}/{ER_ID}%2F..%2Fdownload",
            response_class=TrademarkDecisionResponse,
            params=None,
        )


class TestPaginateDecisions:
    """Tests for the paginate_decisions method."""

    def test_get_without_sort_adds_default_and_tiebreak(
        self, client: TrademarkDecisionsClient
    ) -> None:
        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            result = client.paginate_decisions(serial_number_q=86853515, limit=2)

        mock_paginate.assert_called_once_with(
            method_name="search_decisions",
            response_container_attr="trademark_decisions_data_bag",
            post_body=None,
            serial_number_q=86853515,
            limit=2,
            sort=DEFAULT_PAGINATION_SORT,
        )
        assert result is mock_paginate.return_value

    def test_get_keeps_caller_sort_first(
        self, client: TrademarkDecisionsClient
    ) -> None:
        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            client.paginate_decisions(
                serial_number_q=86853515,
                sort="decisionActionDate asc,serialNumber desc",
            )

        assert mock_paginate.call_args.kwargs["sort"] == [
            "decisionActionDate asc",
            "serialNumber desc",
            "fileSize asc",
            "petitionNumber asc",
            "partyName asc",
            "documentTypeDescriptionText asc",
        ]

    def test_get_caller_sort_list(self, client: TrademarkDecisionsClient) -> None:
        caller_sort = ["fileSize desc"]

        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            client.paginate_decisions(sort=caller_sort)

        assert mock_paginate.call_args.kwargs["sort"] == [
            "fileSize desc",
            "petitionNumber asc",
            "serialNumber asc",
            "partyName asc",
            "documentTypeDescriptionText asc",
        ]
        assert caller_sort == ["fileSize desc"]

    def test_post_without_sort_adds_default_and_tiebreak(
        self, client: TrademarkDecisionsClient
    ) -> None:
        post_body: dict[str, Any] = {
            "q": "serialNumber:86853515",
            "pagination": {"limit": 2},
        }

        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            client.paginate_decisions(post_body=post_body)

        mock_paginate.assert_called_once_with(
            method_name="search_decisions",
            response_container_attr="trademark_decisions_data_bag",
            post_body={
                "q": "serialNumber:86853515",
                "pagination": {"limit": 2},
                "sort": [
                    {"field": "decisionActionDate", "order": "desc"},
                    {"field": "fileSize", "order": "asc"},
                    {"field": "petitionNumber", "order": "asc"},
                    {"field": "serialNumber", "order": "asc"},
                    {"field": "partyName", "order": "asc"},
                    {"field": "documentTypeDescriptionText", "order": "asc"},
                ],
            },
        )
        assert post_body == {"q": "serialNumber:86853515", "pagination": {"limit": 2}}

    def test_post_keeps_caller_sort_first(
        self, client: TrademarkDecisionsClient
    ) -> None:
        caller_sort = [
            {"field": "decisionActionDate", "order": "asc"},
            {"field": "partyName", "order": "desc"},
        ]
        post_body: dict[str, Any] = {"q": "serialNumber:86853515", "sort": caller_sort}

        with patch.object(client, "paginate_results", autospec=True) as mock_paginate:
            client.paginate_decisions(post_body=post_body)

        assert mock_paginate.call_args.kwargs["post_body"]["sort"] == [
            {"field": "decisionActionDate", "order": "asc"},
            {"field": "partyName", "order": "desc"},
            {"field": "fileSize", "order": "asc"},
            {"field": "petitionNumber", "order": "asc"},
            {"field": "serialNumber", "order": "asc"},
            {"field": "documentTypeDescriptionText", "order": "asc"},
        ]
        assert post_body == {
            "q": "serialNumber:86853515",
            "sort": [
                {"field": "decisionActionDate", "order": "asc"},
                {"field": "partyName", "order": "desc"},
            ],
        }

    def test_get_yields_every_record_in_order(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        two_pages: list[TrademarkDecisionResponse],
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.side_effect = two_pages

        results = list(client.paginate_decisions(serial_number_q=86853515, limit=2))

        assert [r.document_identifier for r in results] == SERIAL_IDS
        joined_sort = ",".join(DEFAULT_PAGINATION_SORT)
        assert [c.kwargs["params"] for c in mock_get_model.call_args_list] == [
            {
                "q": "serialNumber:86853515",
                "sort": joined_sort,
                "offset": 0,
                "limit": 2,
            },
            {
                "q": "serialNumber:86853515",
                "sort": joined_sort,
                "offset": 2,
                "limit": 2,
            },
        ]


class TestDownloadDecisions:
    """Tests for the download_decisions method."""

    def test_json_calls_get_model(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
        response_with_decision: TrademarkDecisionResponse,
    ) -> None:
        client, mock_get_model = client_with_mocked_request
        mock_get_model.return_value = response_with_decision

        result = client.download_decisions(
            format="json", query="serialNumber:86853515", offset=1, limit=2
        )

        assert result is response_with_decision
        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            params={
                "format": "json",
                "q": "serialNumber:86853515",
                "offset": 1,
                "limit": 2,
            },
        )

    def test_format_defaults_to_json(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions()

        mock_get_model.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            response_class=TrademarkDecisionResponse,
            params={"format": "json"},
        )

    def test_sort_list_sent_comma_joined(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions(sort=["decisionActionDate asc", "fileSize asc"])

        assert mock_get_model.call_args.kwargs["params"]["sort"] == (
            "decisionActionDate asc,fileSize asc"
        )

    def test_sort_string_sent_as_is(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions(sort="decisionActionDate asc")

        assert mock_get_model.call_args.kwargs["params"]["sort"] == (
            "decisionActionDate asc"
        )

    def test_convenience_filter_builds_q(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions(serial_number_q=86853515)

        assert mock_get_model.call_args.kwargs["params"] == {
            "format": "json",
            "q": "serialNumber:86853515",
        }

    def test_every_convenience_filter_is_forwarded(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions(
            serial_number_q=86853515,
            registration_number_q=5367228,
            petition_number_q="2023-100276E",
            decision_proceeding_category_q="ExpungReexam",
            proceeding_type_category_q="EXPUNGEMENT",
            document_type_q="NOTICE OF TERMINATION ISSUED - EXPUNGEMENT",
            filing_basis_q="44(e)",
            mark_q="HUAWEI P15",
            registrant_name_q="Huawei Technologies Co., Ltd.",
            petitioner_name_q="Knobbe Martens Olson & Bear, LLP",
            party_name_q="In re Jerome Eady, Jr.",
            registrant_country_q="CHINA",
            ocr_text_q="Huawei",
            decision_date_from_q="2023-09-01",
            decision_date_to_q="2023-09-30",
            precedential_q=False,
            initiated_by_director_q=False,
        )

        assert mock_get_model.call_args.kwargs["params"]["q"] == (
            "serialNumber:86853515"
            " AND registrationNumber:5367228"
            " AND petitionNumber:2023-100276E"
            " AND decisionProceedingCategory:ExpungReexam"
            " AND proceedingTypeCategory:EXPUNGEMENT"
            ' AND documentTypeDescriptionText:"NOTICE OF TERMINATION ISSUED - EXPUNGEMENT"'
            ' AND filingBasis:"44(e)"'
            ' AND markLiteralText:"HUAWEI P15"'
            ' AND registrantName:"Huawei Technologies Co., Ltd."'
            ' AND petitionerName:"Knobbe Martens Olson & Bear, LLP"'
            ' AND partyName:"In re Jerome Eady, Jr."'
            " AND registrantCitizenshipCountryName:CHINA"
            " AND ocrSearchText:Huawei"
            " AND decisionActionDate:[2023-09-01 TO 2023-09-30]"
            " AND precedentialIndicator:false"
            " AND initiatedByDirectorIndicator:false"
        )

    def test_query_wins_over_convenience_filter(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions(
            query="registrationNumber:5367228", serial_number_q=86853515
        )

        assert mock_get_model.call_args.kwargs["params"]["q"] == (
            "registrationNumber:5367228"
        )

    def test_pass_through_parameters(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        client.download_decisions(
            offset=1,
            limit=3000,
            fields="serialNumber,decisionActionDate",
            filters="decisionProceedingCategory Administrative",
            range_filters="decisionActionDate 2025-01-01:2025-12-31",
            additional_query_params={"extra": "value"},
        )

        assert mock_get_model.call_args.kwargs["params"] == {
            "format": "json",
            "offset": 1,
            "limit": 3000,
            "fields": "serialNumber,decisionActionDate",
            "filters": "decisionProceedingCategory Administrative",
            "rangeFilters": "decisionActionDate 2025-01-01:2025-12-31",
            "extra": "value",
        }

    def test_bad_code_raises_before_any_request(
        self,
        client_with_mocked_request: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_get_model = client_with_mocked_request

        with pytest.raises(ValueError, match="petitionNumber filter cannot read"):
            client.download_decisions(petition_number_q="A OR B")

        mock_get_model.assert_not_called()

    def test_csv_without_destination_returns_stream_response(
        self,
        client_with_mocked_stream: tuple[TrademarkDecisionsClient, MagicMock],
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream

        result = client.download_decisions(format="csv", serial_number_q=86853515)

        assert result is mock_stream_request.return_value
        mock_stream_request.assert_called_once_with(
            method="GET",
            endpoint=DOWNLOAD_ENDPOINT,
            params={"format": "csv", "q": "serialNumber:86853515"},
        )

    def test_csv_with_destination_saves_file(
        self,
        client_with_mocked_stream: tuple[TrademarkDecisionsClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / "trademark_decisions.csv")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            result = client.download_decisions(
                format="csv",
                serial_number_q=86853515,
                destination=str(tmp_path),
            )

        assert result == expected_path
        mock_save.assert_called_once_with(
            response=mock_stream_request.return_value,
            destination=str(tmp_path),
            file_name="trademark_decisions.csv",
            overwrite=False,
        )

    def test_csv_custom_file_name_and_overwrite_pass_through(
        self,
        client_with_mocked_stream: tuple[TrademarkDecisionsClient, MagicMock],
        tmp_path: Any,
    ) -> None:
        client, mock_stream_request = client_with_mocked_stream
        expected_path = str(tmp_path / "serial_86853515.csv")

        with patch.object(
            client, "_save_response_to_file", autospec=True, return_value=expected_path
        ) as mock_save:
            result = client.download_decisions(
                format="csv",
                serial_number_q=86853515,
                destination=str(tmp_path),
                file_name="serial_86853515.csv",
                overwrite=True,
            )

        assert result == expected_path
        mock_save.assert_called_once_with(
            response=mock_stream_request.return_value,
            destination=str(tmp_path),
            file_name="serial_86853515.csv",
            overwrite=True,
        )


class TestDownloadDecisionDocument:
    """Tests for the download_decision_document method."""

    def test_calls_download_file_with_record_uri(
        self,
        client: TrademarkDecisionsClient,
        admin_decision: TrademarkDecision,
        tmp_path: Any,
    ) -> None:
        with patch.object(client, "_download_file", autospec=True) as mock_download:
            result = client.download_decision_document(
                admin_decision,
                destination=str(tmp_path),
                file_name="eady.pdf",
                overwrite=True,
            )

        mock_download.assert_called_once_with(
            url=ADMIN_PDF_URL,
            destination=str(tmp_path),
            file_name="eady.pdf",
            overwrite=True,
        )
        assert result is mock_download.return_value

    def test_file_name_defaults_to_none(
        self,
        client: TrademarkDecisionsClient,
        admin_decision: TrademarkDecision,
    ) -> None:
        with patch.object(client, "_download_file", autospec=True) as mock_download:
            client.download_decision_document(admin_decision)

        mock_download.assert_called_once_with(
            url=ADMIN_PDF_URL,
            destination=None,
            file_name=None,
            overwrite=False,
        )

    def test_without_file_download_uri_raises(
        self,
        client: TrademarkDecisionsClient,
        decision: TrademarkDecision,
    ) -> None:
        with patch.object(client, "_download_file", autospec=True) as mock_download:
            with pytest.raises(
                ValueError,
                match=(
                    "TrademarkDecision has no file_download_uri; only "
                    "Administrative decisions have a downloadable file."
                ),
            ):
                client.download_decision_document(decision)

        mock_download.assert_not_called()

    def test_saves_pdf_under_url_name(
        self,
        client: TrademarkDecisionsClient,
        admin_decision: TrademarkDecision,
        tmp_path: Any,
    ) -> None:
        body = b"%PDF-1.7\n%test\n"
        response = requests.Response()
        response.status_code = 200
        response.url = ADMIN_PDF_URL
        response.headers["Content-Type"] = "application/pdf"
        response.raw = io.BytesIO(body)

        with patch.object(
            client, "_execute_request", autospec=True, return_value=response
        ) as mock_execute:
            result = client.download_decision_document(
                admin_decision, destination=str(tmp_path)
            )

        mock_execute.assert_called_once_with(
            method="GET",
            url=ADMIN_PDF_URL,
            params=None,
            json_data=None,
            stream=True,
        )
        expected_path = tmp_path / f"{ADMIN_ID}.pdf"
        assert result == str(expected_path)
        assert expected_path.read_bytes() == body
        assert [p.name for p in tmp_path.iterdir()] == [f"{ADMIN_ID}.pdf"]
