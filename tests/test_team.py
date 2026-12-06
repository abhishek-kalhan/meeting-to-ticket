"""Team list matching and the Jira assignee lookup, with Jira faked (no network)."""

import meeting_to_ticket.integrations.jira as jira
from meeting_to_ticket.integrations.team import TeamMember, find_member, load_team, save_team
from meeting_to_ticket.schemas import Ticket

TEAM = [
    TeamMember(name="Rahul Verma", email="rahul@example.com", aliases=["RV"]),
    TeamMember(name="Neha Kapoor", email="neha@example.com"),
    TeamMember(name="Arjun Mehra", email=None),
    TeamMember(name="Arjun Singh", email="arjun.s@example.com"),
]


def _ticket(assignee):
    return Ticket(title="Fix it", description="d", assignee=assignee, due=None, priority=None, source_quote="q")


def test_find_member_by_full_name_alias_and_unique_first_name():
    assert find_member(TEAM, "Rahul Verma").email == "rahul@example.com"
    assert find_member(TEAM, "rv").name == "Rahul Verma"
    assert find_member(TEAM, " neha ").name == "Neha Kapoor"


def test_find_member_does_not_guess():
    assert find_member(TEAM, "Arjun") is None   # two Arjuns
    assert find_member(TEAM, "Priya") is None   # not on the team
    assert find_member(TEAM, None) is None


def test_team_file_round_trip(tmp_path):
    path = tmp_path / "team.json"
    assert load_team(path) == []                # no file yet is fine
    save_team(TEAM, path)
    assert load_team(path) == TEAM


def test_payload_has_assignee_only_when_an_account_was_found():
    assert "assignee" not in jira.build_payload(_ticket("Rahul"), "MTT")["fields"]
    fields = jira.build_payload(_ticket("Rahul"), "MTT", account_id="abc123")["fields"]
    assert fields["assignee"] == {"accountId": "abc123"}


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = str(body)

    def json(self):
        return self._body


def test_find_account_id_prefers_exact_email_and_caches(monkeypatch):
    jira._account_ids.clear()
    calls = []

    def fake_get(url, **kw):
        calls.append(kw["params"]["query"])
        return _Resp(200, [
            {"accountId": "app-1", "accountType": "app"},
            {"accountId": "wrong", "accountType": "atlassian", "emailAddress": "rahul.v@example.com"},
            {"accountId": "right", "accountType": "atlassian", "emailAddress": "rahul@example.com"},
        ])

    monkeypatch.setattr(jira.requests, "get", fake_get)
    assert jira.find_account_id("Rahul@Example.com") == "right"
    assert jira.find_account_id("rahul@example.com") == "right"
    assert calls == ["rahul@example.com"]   # second call came from the cache


def test_create_issue_retries_unassigned_if_jira_refuses_the_assignee(monkeypatch):
    monkeypatch.setattr(jira, "find_account_id", lambda email: "abc123")
    sent = []

    def fake_post(payload):
        sent.append("assignee" in payload["fields"])
        if len(sent) == 1:
            return _Resp(400, {"errors": {"assignee": "User cannot be assigned issues."}})
        return _Resp(201, {"key": "MTT-42"})

    monkeypatch.setattr(jira, "_post_issue", fake_post)
    assert jira.create_issue(_ticket("Rahul"), team=TEAM) == "MTT-42"
    assert sent == [True, False]
