import json

from fastapi.testclient import TestClient

from app import app
from rag_prod.evaluation import evaluate

fixture_path = "examples/evaluation_fixture.json"
with open(fixture_path, encoding="utf-8") as fixture_file:
    fixture = json.load(fixture_file)

client = TestClient(app)
for document in fixture["documents"]:
    client.post("/documents", json=document)

relevant = {}
ranking = {}
for index, query in enumerate(fixture["queries"]):
    query_id = f"q{index + 1}"
    relevant[query_id] = set(query["relevant_document_ids"])
    response = client.post("/search", json={"query": query["query"], "top_k": 5})
    ranking[query_id] = [citation["document_id"] for citation in response.json()["citations"]]

print(json.dumps(evaluate(relevant, ranking, k=5), indent=2))
