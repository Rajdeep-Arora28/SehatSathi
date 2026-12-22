from fastapi.testclient import TestClient

from app.api import app, build_checklist, parse_bill_text, retrieve_policy, PolicyClause


def test_bill_parser_skips_total_and_flags_repeat():
    review = parse_bill_text("Blood test | 100\nBlood test | 100\nGrand total | 200")
    assert len(review.items) == 2
    assert review.total == 200
    assert review.possible_duplicates == ["Blood test"]


def test_policy_lookup_cites_matching_clause_and_abstains():
    clauses = [PolicyClause(clause_id="p1", title="Room limit", text="Room rent has a daily limit", page=4)]
    answer = retrieve_policy("room rent limit", clauses)
    assert answer.citations[0].page == 4
    missing = retrieve_policy("maternity waiting period", clauses)
    assert missing.needs_human_review and not missing.citations


def test_checklist_marks_documents_to_check():
    result = build_checklist("Invoice for services", "Policy schedule says limit applies")
    states = {item.label: item.status for item in result}
    assert states["Itemised hospital bill"] == "mentioned"
    assert states["Policy schedule"] == "mentioned"
    assert states["Discharge summary"] == "check"


def test_workspace_requires_authentication():
    with TestClient(app) as client:
        assert client.get("/api/documents").status_code == 401
