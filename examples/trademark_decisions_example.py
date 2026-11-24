"""Example usage of pyUSPTO for Trademark Decisions and Proceedings.

Demonstrates the TrademarkDecisionsClient for searching decisions by category
and serial number, looking up a decision by document identifier, downloading
the PDF of an Administrative decision, downloading search results as CSV, and
paginating through results.

Each record holds at most 503 characters of the decision's OCR text. Only
Administrative decisions have a downloadable PDF.
"""

import os

from pyUSPTO import TrademarkDecisionsClient, USPTOConfig

SERIAL_NUMBER = 97366469
EXPUNGEMENT_DOCUMENT_IDENTIFIER = (
    "31f495511badc10581ff1778553d86e66c23d7652591e241974d56a31a0432ed"
)
ADMINISTRATIVE_DOCUMENT_IDENTIFIER = (
    "643277abad9bad940bfdf5454a3e883beb746491733754548c7915d89114ba8b"
)
DEST_PATH = "./downloads"

# --- Client Initialization ---
api_key = os.environ.get("USPTO_API_KEY", "YOUR_API_KEY_HERE")
if api_key == "YOUR_API_KEY_HERE":
    raise ValueError("API key is not set. Set the USPTO_API_KEY environment variable.")
config = USPTOConfig(api_key=api_key)
client = TrademarkDecisionsClient(config=config)

print("-" * 40)
print("Example 1: Search one decision category")
print("-" * 40)

response = client.search_decisions(
    decision_proceeding_category_q="PetitionsToDirector", limit=5
)
print(f"Found {response.count} Petitions to the Director.")
print(f"Displaying the newest {len(response.trademark_decisions_data_bag)}:")
for decision in response.trademark_decisions_data_bag:
    print(
        f"  {decision.decision_action_date}: serial {decision.serial_number}, "
        f"{decision.document_type_description_text}"
    )

print("-" * 40)
print("Example 2: Search by serial number")
print("-" * 40)

response = client.search_decisions(
    serial_number_q=SERIAL_NUMBER, sort="decisionActionDate asc"
)
print(f"Found {response.count} records for serial number {SERIAL_NUMBER}.")
for decision in response.trademark_decisions_data_bag:
    print(
        f"  {decision.decision_action_date}: "
        f"{decision.document_type_description_text}"
    )

print("-" * 40)
print("Example 3: Get a decision by document identifier")
print("-" * 40)

decision = client.get_decision_by_id(EXPUNGEMENT_DOCUMENT_IDENTIFIER)
if decision:
    print(f"  Document identifier: {decision.document_identifier}")
    print(f"  Category: {decision.decision_proceeding_category}")
    print(f"  Proceeding type: {decision.proceeding_type_category}")
    print(f"  Petition number: {decision.petition_number}")
    print(f"  Serial number: {decision.serial_number}")
    print(f"  Registration number: {decision.registration_number}")
    print(f"  Mark: {decision.mark_literal_text}")
    print(f"  Registrant: {decision.registrant_name}")
    print(f"  Petitioner: {decision.petitioner_name}")
    print(f"  Decision date: {decision.decision_action_date}")
    if decision.ocr_search_text:
        print(f"  OCR text length: {len(decision.ocr_search_text)} characters")
    print(f"  TSDR page: {decision.document_uri}")

print("-" * 40)
print("Example 4: Download the PDF of an Administrative decision")
print("-" * 40)

administrative_decision = client.get_decision_by_id(ADMINISTRATIVE_DOCUMENT_IDENTIFIER)
if administrative_decision:
    print(f"  Party: {administrative_decision.party_name}")
    print(f"  Document type: {administrative_decision.document_type_description_text}")
    pdf_path = client.download_decision_document(
        administrative_decision, destination=DEST_PATH, overwrite=True
    )
    print(f"Saved the decision PDF to: {pdf_path}")

print("-" * 40)
print("Example 5: Download search results as CSV")
print("-" * 40)

file_path = client.download_decisions(
    format="csv",
    serial_number_q=SERIAL_NUMBER,
    destination=DEST_PATH,
    overwrite=True,
)
print(f"Saved search results to: {file_path}")

print("-" * 40)
print("Example 6: Paginate through results")
print("-" * 40)

count = 0
for decision in client.paginate_decisions(serial_number_q=SERIAL_NUMBER, limit=2):
    count += 1
    print(f"  {count}. {decision.decision_action_date}: {decision.document_identifier}")

print(f"Retrieved {count} records via pagination.")
