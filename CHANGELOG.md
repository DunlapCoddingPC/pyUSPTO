# Changelog

All notable changes to the pyUSPTO package will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.7.0] - 2026-12-09

### Added

- A Convenience Methods page in the documentation, covering `get_patent`, `get_publication`, `get_pct`, `get_IFW_metadata`, `get_IFW`, and `get_firm_portfolio`.
- `search_applications` takes `docket_number_q`, one docket number or a list. A single word with `*` or `?` is a wildcard pattern; a value with whitespace or a special character is quoted and matches exactly.
- `get_firm_portfolio` takes `docket_number`, one docket number or a list, matched as in `search_applications(docket_number_q=...)`.
- `OASearchClient` for the Office Action Search API: `search`, `paginate`, `get_record_by_id`, `download_search_results` (JSON or CSV), `get_office_action_text`, and `download_office_action_text`. Search results hold the first 500 characters of each office action; the text methods return the whole office action. `USPTOConfig` takes `oa_search_base_url` (environment variable `USPTO_OA_SEARCH_BASE_URL`).
- `OASearchClient.get_record_by_id`, `get_office_action_text`, and `download_office_action_text` strip whitespace from the office action record identifier and raise `ValueError` for a blank one. An identifier with a trailing newline or space no longer returns HTTP 404 for a record that exists.
- `TrademarkDecisionsClient` for the Trademark Decisions and Proceedings API: `search_decisions`, `paginate_decisions`, `get_decision_by_id`, `download_decisions` (JSON or CSV), and `download_decision_document` (Administrative PDFs). `USPTOConfig` takes `trademark_decisions_base_url` (environment variable `USPTO_TRADEMARK_DECISIONS_BASE_URL`).

### Changed

- **Breaking:** Convenience filters take one value or a list of values, and a string is always one literal value. A record matches if it matches any value in the list. `patent_number_q="10000000 OR 10000001"` becomes `patent_number_q=["10000000", "10000001"]`, and `office_action_category_q="CTNF OR CTFR"` becomes `office_action_category_q=["CTNF", "CTFR"]`. Put other search syntax (`OR`, `AND`, ranges) in `query` (`criteria` on `OAActionsClient`, `OACitationsClient`, and `OARejectionsClient`). A single word containing `*` or `?` is still a wildcard pattern. A text value that is an operator word (`AND`, `OR`, `NOT`, `TO`) or contains `<`, `>`, or `=` is quoted, and a set or generator raises `TypeError`. Applies to every search client.
- **Breaking:** Code and identifier filters raise `ValueError` for a value that is not one code or identifier, or a single-word wildcard pattern such as `16*`. Examples: `patent_number_q="10000000 OR 10000001"`, `customer_number_q="150 OR 161"`, `application_number_q="[16000000 TO 16999999]"`, `earliestPublicationNumber_q="not-a-pub-number"`, and `classification_q="electrodes"`. The message names the forms the filter accepts. In 0.6.2 most of these were sent inside parentheses. Pass a list, or put the expression in `query`. Applies to every search client.
- **Breaking:** `PTABTrialsClient.search_decisions(document_type_description_q=...)` matches the value as a phrase instead of wrapping it in `*`. The field is tokenized, so `"*Final*"` already matched the same records as `Final`. Multi-word values now match the words in order: `"Final Written Decision"` with trial `IPR2022-01094` returns its 2 final written decisions.
- **Breaking:** `legal_section_code_q` on `OACitationsClient` and `OARejectionsClient` matches whole section codes as text. On `OACitationsClient` it no longer wraps the value in `*`, so `"103"` no longer matches records coded `1032`, `1039`, `1103`, or `102103` (48 records in the live data). Multi-word codes such as `"nonstatutory double patenting"` now match on both clients.
- **Breaking:** `get_patent`, `get_publication`, `get_pct`, `get_IFW`, and `get_IFW_metadata(patent_number=..., publication_number=..., PCT_pub_number=...)` raise `ValueError` for a number they cannot read, instead of returning `None`. A well-formed number with no match still returns `None`.
- `patent_data_example.py` searches CPC with `H10D64/667` instead of the padded `H10D  64/667`, and adds an example that searches with lists of values.
- `patent_data_example.py` adds an example that filters by docket number, and `ifw_example.py` adds an example of the `ValueError` for more than one identifier.
- `patent_data_example.py` reads the Customer Numbers for its portfolio and docket examples from patents 10000000 and 11000000 at run time instead of naming them. `ifw_example.py` and the Convenience Methods page download the 17-document file wrapper of `PCT/US2023/067020` instead of the 184-document file wrapper of `14412875`. The `get_firm_portfolio` integration tests use Customer Numbers 18510 and 72822 and their docket numbers.
- `get_IFW_metadata` and `get_IFW` raise `ValueError` when more than one identifier is passed. Before, the method used only the first identifier (application number, patent number, publication number, PCT application number, PCT publication number, in that order) and ignored the rest, even when the first found nothing.
- `PetitionDecisionsClient.paginate_decisions` builds its tiebreak sort with a helper shared with `OASearchClient.paginate`. Behavior is unchanged.

### Fixed

- `classification_q` matches CPC symbols. The API stores them in a fixed-width form (`H01L  21/02`), so `H01L21/02`, `H01L 21/02`, and a bare subclass such as `H01L` matched nothing. A full symbol, a main group (`H01L21` or `H01L21*`, matching its subgroups), or a subclass (`H01L`) now works, and so does a list.
- `patent_number_q` accepts a `US` prefix, whitespace, commas, hyphens, and a kind code (`US 10,000,000 B2`, `US-10000000-B2`). The APIs store bare numbers (`10000000`, `D1154285`, `RE51038`), so those forms matched nothing. Applies to `PatentDataClient` (including `get_patent` and `get_IFW_metadata(patent_number=...)`), `PetitionDecisionsClient`, and `PTABTrialsClient`.
- `pctPublicationNumber_q` accepts a kind code and separators (`WO 2026/044302 A1`), and converts the pre-2004 two-digit-year form (`WO 03/106655` searches for `WO2003106655`). `WO2026044302A1` matched nothing, including in `get_pct`, whose own docstring example uses that form.

## [0.6.2] - 2026-11-11

### Changed

- `sanitize_application_number` now returns series-code input as 8 digits (`18/511,739` → `18511739`). Previously it kept the slash, so `get_application_by_number` and the other per-application methods requested `.../applications/18/511739`, which the API rejects with HTTP 403. This fixes every method that takes an application number, including `get_IFW_metadata(application_number=...)` and `get_IFW(application_number=...)`.
- A 403 response with the body `{"message":"Missing Authentication Token"}` now adds to its exception message that USPTO also returns this body when the requested URL path does not exist. It is still raised as `USPTOApiAuthError`.
- `error_handling_example.py` notes that a "Missing Authentication Token" error can also mean a bad URL path.
- Every client builds its convenience filters with one shared module, `pyUSPTO.clients.query`. `PTABTrialsClient` and `PTABInterferencesClient` no longer quote a single-word text value. Live, `trialStatusCategory:Instituted` and `trialStatusCategory:"Instituted"` both return 220 proceedings. `PTABInterferencesClient` also wraps each party-name filter's `OR` group in parentheses, which returned the same records as before in live checks.

### Fixed

- `application_number_q` (used by `search_applications` and `get_search_results`) now goes through `sanitize_application_number`, so `14/412875`, `14/412,875`, and `14412875` all match, and `PCT/US2025/047756` is sent as `PCTUS2025047756`. Previously the value was sent verbatim and `14/412875` matched nothing. Values containing `*`, and values the sanitizer rejects (such as range or `OR` expressions), are not sanitized.
- `application_number_q` values that are not a single application number (wildcards, `OR` and range expressions) are now sent inside parentheses, so the field applies to every term. Previously it applied only to the first term: `14412875 OR 10000000` searched `10000000` as free text and returned 3 applications instead of 1.
- The application-number filters on the other clients get the same cleanup as `application_number_q`, including the parentheses above: `PetitionDecisionsClient` (`application_number_q`), `PTABAppealsClient` (`application_number_text_q`), `PTABInterferencesClient` (`senior_party_application_number_q`, `junior_party_application_number_q`), `PTABTrialsClient.search_decisions` (`application_number_q`), and `patent_application_number_q` on `OAActionsClient`, `OACitationsClient`, `OARejectionsClient`, and `EnrichedCitationsClient`. Previously `17/765301` matched nothing in any of them, and `17/765,301` matched nothing in the office action and enriched citation APIs.
- Text filters (names, titles, categories, classifications) are quoted when the value contains whitespace or one of `+ - & | ! ( ) { } [ ] ^ " ~ : \ /`, and double quotes and backslashes inside the quotes are escaped. A single plain word, including one with a `*` or `?` wildcard, is sent unquoted. A wildcard value that also contains one of those characters (`Garcia-Lopez*`) is quoted, so its wildcard is searched as plain text. Live, quoted `"Garcia-Lopez*"` returns the same 119 applications as `"Garcia-Lopez"`, and the unquoted form, sent before this change, returned HTTP 404. Before, the filters that quoted at all did so only for a space (or, for `classification_q`, a slash), so `assignee_name_q="Smith-Kline"` was sent unquoted, and an inner quote broke the phrase: `inventor_name_q='Smith "John'` matched nothing and now matches. Applies to the convenience filters of every search client.
- Code filters (such as `patent_number_q`) send a value containing spaces inside parentheses, so the field applies to every term. `patent_number_q="10000000 OR 10000001"` returned 3 applications and now returns 2. Applies to the convenience filters of every search client.
- `PTABAppealsClient` `appellant_name_q`, `requestor_name_q`, and `decision_type_category_q` were never quoted and are now quoted under the rule above. A multi-word value searched every word after the first as free text: `appellant_name_q="Block, Inc."` returned 4303 decisions from 2025 instead of 1.
- The office action and enriched citation category filters are code filters under the rule above: `OAActionsClient` `access_level_category_q` and `application_type_category_q`, `action_type_category_q` on `OACitationsClient` and `OARejectionsClient`, and `EnrichedCitationsClient` `office_action_category_q`. Their values are single-word codes (`PUBLIC`, `REGULAR`, `rejected`, `CTNF`), so `office_action_category_q="CTNF OR CTFR"` is sent as `officeActionCategory:(CTNF OR CTFR)`, and the `OR` now applies to the field.
- `customer_number_q=[]` and `status_code_q=[]` raise `ValueError` instead of sending the malformed clause `field:()`. Dropping the filter instead would have run the search unfiltered.
- `OAActionsClient` `group_art_unit_number_q=""` adds no filter. It sent `groupArtUnitNumber:`.
- `PetitionDecisionsClient.get_decision_by_id`, `BulkDataClient.get_product_by_id`, and `BulkDataClient.download_file` (when the file has no download URI) now percent-encode the ID or file name in the URL path. Previously a `?` or `/` in the value changed the request; `get_decision_by_id("abc?x")` requested decision `abc`. A non-string ID, such as a `uuid.UUID`, still works as it did before.
- `PTABTrialsClient.search_decisions(document_type_description_q=...)` escapes double quotes and backslashes in the value. A `"` in the value closed the quoted search early and broke the query.
- `BulkDataClient.download_file(file_name=...)` uses `file_name` only as the local save name. When the file had no download URI, it also requested `file_name` from the server instead of the real file, so `download_file(file_data, file_name="custom.zip")` asked for `.../custom.zip`.

## [0.6.1] - 2026-10-27

### Changed

- `requirements.txt` pins `certifi` 2026.10.23 (was 2026.7.22).
- The lint job (ruff, mypy) and the docs workflow run on Python 3.15 (was 3.14).
- Development dependency updates: certifi 2026.10.23, coverage 7.17.0, pluggy 1.7.0, pytest 9.2.0, pytest-mock 3.17.0, ruff 0.17.3, sphinx 9.2.0, sphinx-autodoc-typehints 3.17.4, sphinxcontrib-jsmath 2.0.0.

## [0.6.0] - 2026-10-27

### Added

- Python 3.15 support.
- `PetitionDecision` fields from USPTO ODP Release 5.0: `decided_petition_type_code`, `decided_petition_type_code_description_text`, `decision_mail_date`, `application_status_date`, `application_status_description_text`, `final_petition_decision_indicator`, `ocr_search_text`, `all_searchable_fields`, and `last_modified_date_time`. Also `decision_petition_type_code_description_text`, which the API returned but the model never read.
- `PetitionDecisionsClient.search_decisions(decided_petition_type_code_q=...)` filters on `decidedPetitionTypeCode`.
- `BaseUSPTOClient.paginate_results(count_is_total=False)` paginates APIs whose `count` is the size of the current page rather than the total.

### Changed

- **Breaking:** `FinalPetitionDecisionsClient` is renamed `PetitionDecisionsClient`. Since USPTO ODP Release 5.0 the Petition Decisions API returns final and non-final decisions, so the old name no longer fit. `FinalPetitionDecisionsClient` is now a subclass that restricts every search, pagination, and `download_decisions` call to final decisions (`finalPetitionDecisionIndicator` true) and returns `None` from `get_decision_by_id` for a non-final decision. Code that used `FinalPetitionDecisionsClient` for all decisions must switch to `PetitionDecisionsClient`.
- `DecisionTypeCode` now covers all four decided types: `GRANTED` (`A`), `GRANTED_IN_PART` (`B`), `DENIED` (`C`), and `DISMISSED` (`D`).
- **Breaking:** `PetitionDecision.decision_petition_type_code` is now a `str`, matching the API.
- `DocumentMimeType` is now a `StrEnum`. `str()` and f-strings return the value (`"PDF"`) instead of `"DocumentMimeType.PDF"`. Equality with plain strings and `.value` are unchanged.
- `PetitionDecisionsClient.search_decisions(sort=...)` accepts a list of sort keys, sent as repeated `sort` parameters (the API rejects comma-joined keys).
- `ifw_example.py` looks up its publication number as plain digits; the library adds the search wildcards itself.
- **Breaking:** `paginate_*` methods yield nothing for a search with no matches instead of raising `USPTOApiNotFoundError` (the search endpoints answer no-match with HTTP 404), matching `get_patent` and the other single lookups. Code that caught that exception around a pagination loop can drop the `try`.

### Removed

- **Breaking:** Dropped support for Python 3.10, which has reached end of life. The minimum supported version is now Python 3.11.
- `typing-extensions` is no longer a dependency; `Self` is imported from `typing` directly.
- **Breaking:** `PetitionDecision.decision_type_code`, `decision_type_code_description_text`, and `last_ingestion_datetime`, and `search_decisions(decision_type_code_q=...)`. USPTO ODP Release 5.0 replaced `decisionTypeCode` with `decidedPetitionTypeCode`, and the API sends `lastModifiedDateTime` instead of `lastIngestionDateTime`, so these were always `None` and the filter never matched. Use the new fields under Added.
- **Breaking:** `PetitionDecisionDocument.direction_category` and the `DocumentDirectionCategory` enum. Petition decision documents have no `directionCategory` (none of the roughly 1.1 million decisions), so the attribute was always `None`.
- **Breaking:** the `include_documents` parameter of `get_decision_by_id` on both petition clients. The API returns a decision's documents without it.
- **Breaking:** `PetitionDecisionDocument.application_number_text`. The API never returns it: none of the roughly 1.1 million decisions has a document with `applicationNumberText`. `PetitionDecision.application_number_text` is unchanged.

### Fixed

- `Document.direction_category` (patent application documents) was always `None`. The model read `documentDirectionCategory`, but the API sends `directionCategory`. `to_dict()` now emits `directionCategory`, and `DirectionCategory` gains `INTERNAL`, which the API uses for about a fifth of documents.
- `earliestPublicationNumber_q` (used by `search_applications`, `get_publication`, and `get_IFW_metadata(publication_number=...)`) is now reduced to its digits and searched with wildcards, so bare digits (`20210138233`), `US`-prefixed forms, kind codes, and separators (`US 2021/0138233 A1`) all match the stored `USyyyyNNNNNNNAn` value. Previously the value was sent verbatim and bare digits never matched. Values already containing `*` pass through unchanged.
- **Breaking:** `get_patent`, `get_publication`, `get_pct` (publication form), and the search-based branches of `get_IFW_metadata` now return `None` on no match, as documented. The search endpoint answers no-match with HTTP 404, which previously surfaced as `USPTOApiNotFoundError`. Code that caught that exception from these methods should check for `None` instead.
- Unit tests no longer depend on `USPTO_*` variables set in the developer's shell. An autouse fixture in `tests/conftest.py` clears every variable `USPTOConfig` reads (`USPTO_API_KEY`, the `USPTO_*_BASE_URL` variables, and the HTTP-setting variables such as `USPTO_REQUEST_TIMEOUT`) before each unit test.
- `petition_decisions_example.py` no longer fails when rerun (its document download now passes `overwrite=True`), and its pagination example prints each decision under a page header.
- Pagination on clients whose `count` is the total (every client except bulk data) requested one page past the end when the total number of results was an exact multiple of the page size. The petition API answers that request with a 404.
- `BulkDataClient.paginate_products` returned at most two pages of products (for example 20 of 47 with `limit=10`). The bulk data API's `count` is the size of the current page, not the total, so pagination now stops on a short page, or on the 404 the API returns past the last product.
- POST pagination in `paginate_applications`, `paginate_decisions` (petitions, PTAB appeals, PTAB interferences), and `paginate_proceedings` failed with a 400 unless `post_body` already had a `pagination` dict, because the API rejects top-level `offset`/`limit`. Offset and limit now always go in `post_body["pagination"]`, and a top-level `limit` raises `ValueError`.
- `paginate_decisions` repeated and skipped decisions (about 1 in 5) because the API orders tied records differently on each request. It now appends `petitionDecisionRecordIdentifier asc` to the sort.
- Docstring examples that failed against the API: a top-level `limit` in POST bodies (petitions, PTAB appeals, PTAB interferences), an unknown `download_decisions` argument, dead decision IDs, a string `fields` in the `paginate_applications` POST body, and PTAB queries on field names the API doesn't have.
- Documented the `filters` syntax for petition and PTAB searches: `"field value"` with a space, not a colon (the API rejects the colon form), and PTAB field names are nested (e.g. `decisionData.decisionTypeCategory`). Unit tests now use valid filter strings.
- `get_decision_by_id(..., include_documents=...)` returned an unrelated decision, with only a `USPTODataMismatchWarning`: any query parameter on that endpoint, including the documented `includeDocuments`, makes the API ignore the ID.
- The contributor docs implied the development environment runs on Python 3.11, but its documentation tools (Sphinx 9.1) need 3.12+. `CONTRIBUTING.md` and the installation page now state 3.12+ as the development minimum.
- An API error whose JSON body isn't an object (a list, string, or number) raised `AttributeError` while the exception was being built. It now falls back to the HTTP reason and the response text, like any other body without error fields.
- Archive downloads now extract only regular files from a TAR. Named pipes and device files are skipped, and the archive's permission bits and ownership are no longer applied, so a setuid flag is dropped and files get default permissions. Previously Python 3.11–3.13 recreated these entries as stored, and Python 3.14 stopped partway with `tarfile.SpecialFileError`.
- A ZIP download holding one file whose stored name contains `..` (e.g. `a/../b.txt`) returned a path that didn't exist. It now returns the path the file was written to.

## [0.5.5] - 2026-07-22

### Added

- `PatentDataClient.get_firm_portfolio(customer_numbers, ...)` — helper that searches a law firm's portfolio across one or more USPTO Customer Numbers. Builds a single Lucene `OR` query, applies a named field preset by default, and returns a `PatentDataResponse`. Pairs with `get_application_metadata` / `get_application_by_number` for per-application drill-down.
- `FIELD_PRESETS` constant (exported from `pyUSPTO`) — three named field sets for `get_firm_portfolio`'s `fields` argument: `"minimal"` (8 firm-internal identifiers), `"portfolio"` (16 fields for status + deadline derivation, default), and `"full_meta"` (uses the API's `applicationMetaData` shorthand for the entire 27-key metadata object, ~7.5× payload reduction vs. the un-fielded default).
- Multi-value `customer_number_q` and `status_code_q` on `search_applications` and `get_search_results` — accept a single value or a list; lists are OR-joined as `field:(a OR b)`.
- New `status_date_from_q` / `status_date_to_q` on `search_applications` and `get_search_results` — date-range filters against `applicationMetaData.applicationStatusDate`, mirroring the existing `filing_date` and `grant_date` range params. Useful for bounding the deadline-coming-due horizon.

## [0.5.4] - 2026-05-27

### Changed

- **Breaking**: `sanitize_application_number` now emits the standardized 15-character PCT format (`PCT` + 2-char country + 4-digit year + 6-digit zero-padded serial, e.g. `PCTUS2024012345`) per USPTO ODP Release 3.6 (2026-04-10). Previously emitted a non-standard 12-character form (e.g. `PCTUS2412345`). Affects every endpoint that takes a PCT application number, including `get_pct`, `get_application_by_number`, and `get_IFW_metadata(PCT_app_number=...)`. 2-digit year inputs are expanded via a sliding window (YY≥78 → 19YY, else 20YY). Legacy 12-character PCT strings are no longer accepted as input.
- `USPTOConfig` now applies user > env > default precedence uniformly across all fields. Previously only `api_key` fell back to its environment variable; base URLs and `HTTPConfig` ignored env in the constructor. Env reading is consolidated in an internal `_env_values()` helper shared by `__init__` and `from_env`.

### Deprecated

- `Address.country_or_state_code` — USPTO ODP Release 3.6 removed `countryOrStateCode` from the Patent Assignment API response; the location data now lives in `geographicRegionCode` (already exposed as `Address.geographic_region_code`). The attribute remains for backward compatibility and will be `None` for responses from updated endpoints.

### Fixed

- `USPTO_API_KEY=""` was stored as `""` instead of `None`, breaking `is None` checks. Empty-string constructor arguments are now treated as no-value and fall back to env.

## [0.5.3] - 2026-05-13

### Changed

- Maintenance release: dependency updates only (including urllib3 v2.7.0 security update); no library code changes.

## [0.5.2] - 2026-04-16

### Added

- `PatentDataClient.stream_document(document, format)` — returns a streaming `requests.Response` the caller consumes via `iter_content()` or `iter_lines()`. Accepts the same `format` argument (`DocumentMimeType` enum or MIME string) as `download_document` and raises the same `FormatNotAvailableError` on an unavailable format. The returned response is the caller's responsibility — use as a context manager or call `.close()` when finished.
- Streaming download example in `examples/patent_data_example.py`
- Bulk Data product identifier reference table in the documentation

### Changed

- `stream_document` and `download_document` now share format resolution through an internal `_resolve_document_format` helper, so both methods raise identical errors for missing formats or missing download URLs. No changes to existing `download_document` behavior.

## [0.5.1] - 2026-03-30

### Added

- `OAActionsClient` — Office Action Text Retrieval API (v1): full-text office action documents including body text and structured section data (§101/102/103/112 rejections, citations, etc.)
- `OARejectionsClient` — Office Action Rejections API (v2): rejection-level records with rejection type indicators (`hasRej101/102/103/112/DP`), claim arrays, and examiner classification metadata
- `OACitationsClient` — Office Action Citations API: enriched citation records from office actions including cited document identifiers, legal section codes, and examiner-cited indicators
- Config and environment variable support for the three new base URLs (`USPTO_OA_ACTIONS_BASE_URL`, `USPTO_OA_REJECTIONS_BASE_URL`, `USPTO_OA_CITATIONS_BASE_URL`)

## [0.5.0] - 2026-03-27

### Added

- `EnrichedCitationsClient` for the USPTO Enriched Cited Reference Metadata API (v3) — citation data extracted from patent office actions using AI/NLP, including citation category codes (X/Y/A/etc.), passage locations in the prior art, rejected claims, and examiner vs. applicant citation indicators
- Client methods: `search_citations()` (POST-based search with convenience parameters), `paginate_citations()` (auto-paginating iterator), and `get_fields()`
- Models: `EnrichedCitation` (21 fields), `EnrichedCitationResponse`, `EnrichedCitationFieldsResponse`

## [0.4.5] - 2026-03-11

### Changed

- **Refactor**: Split `_make_request` into three typed request methods:
  - `_get_model` — returns parsed model `T`
  - `_get_json` — returns `dict[str, Any]`
  - `_stream_request` — returns `requests.Response`
- Removed all `assert isinstance` runtime checks and `# type: ignore` annotations at 28 call sites
- `DocumentBag`, `StatusCodeSearchResponse`, and `PetitionDecisionDownloadResponse` now conform to `FromDictProtocol` (`include_raw_data` parameter added to `from_dict`)

### Fixed

- PTAB appeals integration test query (`Appeal` → `REGULAR` for `applicationTypeCategory`)
- Read the Docs build: updated Python from 3.10 to 3.14 to satisfy `myst-parser>=3.11` requirement

## [0.4.4] - 2026-03-08

### Added

- `get_patent(patent_number)` — lookup `PatentFileWrapper` by granted patent number
- `get_publication(publication_number)` — lookup by publication number
- `get_pct(pct_number)` — lookup by PCT application or publication number (auto-detected)

### Fixed

- `sanitize_application_number` now strips leading zeros from PCT serial numbers

## [0.4.3] - 2026-03-05

### Added

- `get_IFW` method for bulk downloading all documents in an application's IFW
- `IFWResult` model with document map and optional ZIP output
- `get_IFW_metadata` now populates `document_bag` on the returned `PatentFileWrapper`
- Example: searching CPC codes (#102)

### Fixed

- Auto-quote `classification_q` values containing spaces or slashes (#101)
- Missing `typing_extensions` dependency
- CI refactor to exclude dev requirements from install

## [0.4.2] - 2026-02-26

### Fixed

- Quote multi-word values in query convenience parameters

## [0.4.1] - 2026-02-25

### Added

- Download path validation and zip-bomb protection
- Sanitize download filenames to prevent path traversal
- Skip symlinks during archive extraction
- Session lifecycle and extraction safety documentation

### Changed

- Enable retries for POST requests
- Remove unused `utils.http` module and `ALLOWED_METHODS`
- Enforce keyword-only arguments in `get_IFW_metadata`
- Optimize tox deps and enable parallel

## [0.4.0] - 2026-02-23

### Changed

- **Refactor**: Centralize session management in `USPTOConfig`
- `FileData.file_date` changed to `datetime` type

### Fixed

- Prevent path traversal in archive extraction
- Fix #79

## [0.3.4] - 2026-01-11

### Added

- JSON parsing error handling
- Pagination validation
- Documentation for HTTP method restrictions and `include_raw_data` flag

### Changed

- Aligned backoff factor default

## [0.3.3] - 2026-01-08

### Changed

- Bulk data client refactor (#40)

## [0.3.2] - 2025-12-31

### Changed

- Refactor downloads (#35)
- Configurable download chunk size
- Session sharing across clients

## [0.3.1] - 2025-12-15

### Added

- `paginate_decisions` POST support
- Configurable download chunk size
- Session sharing across clients
- Bulk data endpoint updates

## [0.3.0] - 2025-12-09

### Added

- **PTAB API 3.0 Support**: New clients for PTAB trials, appeals, and interferences
  - `PTABTrialsClient` - Search trial proceedings, documents, and decisions
  - `PTABAppealsClient` - Search ex parte appeal decisions
  - `PTABInterferencesClient` - Search interference decisions
- New data models in `pyUSPTO.models.ptab` for PTAB responses:
  - `PTABTrialProceeding`, `PTABAppealDecision`, `PTABInterferenceDecision`
  - Supporting models for party data, metadata, and decision information
- Configuration support for PTAB base URL in `USPTOConfig`
- Comprehensive examples for all three PTAB clients (`examples/ptab_*.py`)
- Additional convenience parameters for `PTABTrialsClient` search methods:
  - `search_documents()`: petitioner name, inventor, patent details, real party in interest
  - `search_decisions()`: trial type, patent/application numbers, status, party information, document category

### Changed

- Enhanced `PTABTrialsClient.search_documents()` with convenience parameters for petitioner, inventor, patent details
- Enhanced `PTABTrialsClient.search_decisions()` with convenience parameters for trial type, status, and party information

## [0.2.2]

### Added

- Assignment fields: `image_available_status_code`, `attorney_docket_number`, `domestic_representative`
- Address fields: `country_or_state_code`, `ict_state_code`, `ict_country_code`
- PCT application number format support in `sanitize_application_number()`

### Changed

- **BREAKING**: Assignment `correspondence_address_bag` changed to `correspondence_address` (single object, not list)
- All `PatentDataClient` methods now automatically sanitize application numbers before API requests

## [0.2.1]

### Added

- `USPTODataMismatchWarning` for API data validation
- `sanitize_application_number()` method supporting 8-digit and series code formats
- Optional `include_raw_data` parameter in `USPTOConfig` for debugging
- Content-Disposition header parsing with RFC 2231 support
- `HTTPConfig` class for configurable timeouts, retries, and headers
- `USPTOTimeout` and `USPTOConnectionError` exceptions
- Document type filtering in `get_application_documents()`
- Utility module `models/utils.py` for shared model helpers

### Changed

- Response models now support optional `include_raw_data` parameter
- Replaced print statements with Python warnings module
- Refactored base client to use `HTTPConfig`

## [0.2.0]

### Added

- Full support for USPTO Final Petition Decisions API
- `FinalPetitionDecisionsClient` with search, pagination, and document download
- Data models: `PetitionDecision`, `PetitionDecisionDocument`, `PetitionDecisionResponse`
- Enums: `DecisionTypeCode`, `DocumentDirectionCategory`
- CSV and JSON export for petition decisions

## [0.1.2]

### Added

- Initial release
- USPTO Patent Data API support
- USPTO Bulk Data API support
