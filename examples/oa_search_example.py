"""Example usage of pyUSPTO for Office Action Search.

Demonstrates the OASearchClient for searching the office actions of an
application, looking up an office action record, reading the full office
action text, downloading search results as CSV, and paginating through results.

A search returns only the first 500 characters of each office action. The
get_office_action_text and download_office_action_text methods return the
whole office action.
"""

import os

from pyUSPTO import OASearchClient, USPTOConfig

APPLICATION_NUMBER = "14339556"
RECORD_IDENTIFIER = "00efb6cc483ed71b9cc1e9ca73880ae9"
DEST_PATH = "./downloads"

# --- Client Initialization ---
api_key = os.environ.get("USPTO_API_KEY", "YOUR_API_KEY_HERE")
if api_key == "YOUR_API_KEY_HERE":
    raise ValueError("API key is not set. Set the USPTO_API_KEY environment variable.")
config = USPTOConfig(api_key=api_key)
client = OASearchClient(config=config)

print("-" * 40)
print("Example 1: Search by application number")
print("-" * 40)

response = client.search(
    application_number_q=APPLICATION_NUMBER,
    sort="submissionDate asc",
)
print(f"Found {response.count} office actions for application {APPLICATION_NUMBER}.")
for record in response.office_action_data_bag:
    print(
        f"  {record.submission_date}: {record.document_code} "
        f"({record.document_code_description_text}), "
        f"record {record.office_action_record_identifier}"
    )

print("-" * 40)
print("Example 2: Search with convenience filters")
print("-" * 40)

response = client.search(
    application_number_q=APPLICATION_NUMBER,
    document_code_q=["CTNF", "CTFR"],
    sort="submissionDate asc",
)
print(
    f"Found {response.count} non-final and final rejections "
    f"for application {APPLICATION_NUMBER}."
)
for record in response.office_action_data_bag:
    print(
        f"  {record.submission_date}: {record.document_code}, "
        f"rejection types {record.rejection_type_bag}"
    )

print("-" * 40)
print("Example 3: Get an office action record by identifier")
print("-" * 40)

record = client.get_record_by_id(RECORD_IDENTIFIER)
if record:
    print(f"  Record: {record.office_action_record_identifier}")
    print(f"  Application: {record.application_number_text}")
    print(f"  Patent: {record.patent_number}")
    print(f"  Document code: {record.document_code}")
    print(f"  Submission date: {record.submission_date}")
    print(f"  Group art unit: {record.group_art_unit_number}")
    print(f"  Invention title: {record.invention_title}")
    print(f"  Rejection types: {record.rejection_type_bag}")
    if record.office_action_text:
        print(f"  Preview length: {len(record.office_action_text)} characters")

print("-" * 40)
print("Example 4: Get the full office action text")
print("-" * 40)

full_text = client.get_office_action_text(RECORD_IDENTIFIER)
print(f"Full text length: {len(full_text)} characters")
print(f"First 200 characters:\n{full_text[:200]}")

print("-" * 40)
print("Example 5: Download search results as CSV")
print("-" * 40)

file_path = client.download_search_results(
    format="csv",
    application_number_q=APPLICATION_NUMBER,
    sort="submissionDate asc",
    destination=DEST_PATH,
    file_name=f"oa_search_{APPLICATION_NUMBER}.csv",
    overwrite=True,
)
print(f"Saved search results to: {file_path}")

print("-" * 40)
print("Example 6: Paginate through results")
print("-" * 40)

count = 0
for record in client.paginate(
    application_number_q=APPLICATION_NUMBER, sort="submissionDate asc", limit=3
):
    count += 1
    print(f"  {count}. {record.submission_date}: {record.document_code}")

print(f"Retrieved {count} office actions via pagination.")
