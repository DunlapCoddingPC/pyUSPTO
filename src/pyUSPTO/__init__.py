"""USPTO API Client - A Python client library for interacting with the USPTO APIs.

This package provides clients for interacting with the USPTO Open Data Portal APIs.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version(distribution_name="pyUSPTO")
except PackageNotFoundError:
    # package is not installed
    pass

from pyUSPTO.clients.bulk_data import BulkDataClient
from pyUSPTO.clients.enriched_citations import EnrichedCitationsClient
from pyUSPTO.clients.oa_actions import OAActionsClient
from pyUSPTO.clients.oa_citations import OACitationsClient
from pyUSPTO.clients.oa_rejections import OARejectionsClient
from pyUSPTO.clients.oa_search import OASearchClient
from pyUSPTO.clients.patent_data import FIELD_PRESETS, PatentDataClient
from pyUSPTO.clients.petition_decisions import (
    FinalPetitionDecisionsClient,
    PetitionDecisionsClient,
)
from pyUSPTO.clients.ptab_appeals import PTABAppealsClient
from pyUSPTO.clients.ptab_interferences import PTABInterferencesClient
from pyUSPTO.clients.ptab_trials import PTABTrialsClient
from pyUSPTO.clients.trademark_decisions import TrademarkDecisionsClient
from pyUSPTO.config import USPTOConfig
from pyUSPTO.exceptions import (
    FormatNotAvailableError,
    USPTOApiAuthError,
    USPTOApiError,
    USPTOApiNotFoundError,
    USPTOApiRateLimitError,
    USPTOConnectionError,
    USPTOTimeout,
)
from pyUSPTO.http_config import HTTPConfig
from pyUSPTO.models.bulk_data import (
    BulkDataProduct,
    BulkDataResponse,
    FileData,
    ProductFileBag,
)
from pyUSPTO.models.enriched_citations import (
    CitationCategoryCode,
    EnrichedCitation,
    EnrichedCitationFieldsResponse,
    EnrichedCitationResponse,
)

# Import model implementations
from pyUSPTO.models.oa_actions import (
    OAActionsFieldsResponse,
    OAActionsRecord,
    OAActionsResponse,
    OAActionsSection,
)
from pyUSPTO.models.oa_citations import (
    OACitationRecord,
    OACitationsFieldsResponse,
    OACitationsResponse,
)
from pyUSPTO.models.oa_rejections import (
    OARejectionsFieldsResponse,
    OARejectionsRecord,
    OARejectionsResponse,
)
from pyUSPTO.models.oa_search import (
    OASearchDownloadResponse,
    OASearchRecord,
    OASearchResponse,
)
from pyUSPTO.models.patent_data import (
    ApplicationContinuityData,
    PatentDataResponse,
    PatentFileWrapper,
)
from pyUSPTO.models.petition_decisions import (
    PetitionDecision,
    PetitionDecisionDocument,
    PetitionDecisionDownloadResponse,
    PetitionDecisionResponse,
)
from pyUSPTO.models.ptab import (
    PTABAppealDecision,
    PTABAppealResponse,
    PTABInterferenceDecision,
    PTABInterferenceResponse,
    PTABTrialProceeding,
    PTABTrialProceedingResponse,
)
from pyUSPTO.models.trademark_decisions import (
    TrademarkDecision,
    TrademarkDecisionResponse,
)
from pyUSPTO.warnings import (
    USPTOBooleanParseWarning,
    USPTODataMismatchWarning,
    USPTODataWarning,
    USPTODateParseWarning,
    USPTOEnumParseWarning,
    USPTOTimezoneWarning,
)

__all__ = [
    # Base classes
    "USPTOApiError",
    "USPTOApiAuthError",
    "USPTOApiRateLimitError",
    "USPTOApiNotFoundError",
    "FormatNotAvailableError",
    "USPTOConnectionError",
    "USPTOTimeout",
    "USPTOConfig",
    "HTTPConfig",
    # Warning classes
    "USPTODataWarning",
    "USPTODateParseWarning",
    "USPTOBooleanParseWarning",
    "USPTOTimezoneWarning",
    "USPTOEnumParseWarning",
    "USPTODataMismatchWarning",
    # OA Actions API
    "OAActionsClient",
    "OAActionsRecord",
    "OAActionsResponse",
    "OAActionsSection",
    "OAActionsFieldsResponse",
    # OA Citations API
    "OACitationsClient",
    "OACitationRecord",
    "OACitationsResponse",
    "OACitationsFieldsResponse",
    # OA Rejections API
    "OARejectionsClient",
    "OARejectionsRecord",
    "OARejectionsResponse",
    "OARejectionsFieldsResponse",
    # OA Search API
    "OASearchClient",
    "OASearchRecord",
    "OASearchResponse",
    "OASearchDownloadResponse",
    # Trademark Decisions API
    "TrademarkDecisionsClient",
    "TrademarkDecision",
    "TrademarkDecisionResponse",
    # Enriched Citations API
    "EnrichedCitationsClient",
    "CitationCategoryCode",
    "EnrichedCitation",
    "EnrichedCitationResponse",
    "EnrichedCitationFieldsResponse",
    # Bulk Data API
    "BulkDataClient",
    "BulkDataResponse",
    "BulkDataProduct",
    "ProductFileBag",
    "FileData",
    # Patent Data API
    "PatentDataClient",
    "FIELD_PRESETS",
    "ApplicationContinuityData",
    "PatentDataResponse",
    "PatentFileWrapper",
    # Petition Decisions API
    "PetitionDecisionsClient",
    "FinalPetitionDecisionsClient",
    "PetitionDecisionResponse",
    "PetitionDecision",
    "PetitionDecisionDocument",
    "PetitionDecisionDownloadResponse",
    # PTAB API
    "PTABTrialsClient",
    "PTABAppealsClient",
    "PTABInterferencesClient",
    "PTABTrialProceeding",
    "PTABTrialProceedingResponse",
    "PTABAppealDecision",
    "PTABAppealResponse",
    "PTABInterferenceDecision",
    "PTABInterferenceResponse",
]
