import tempfile
import unittest
from unittest.mock import patch

from app import create_app


class Household(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = directory.name
        self.app = create_app({"TESTING": True, "DEMO": True, "DATA_DIR": self.path})
        self.a, self.b = self.app.test_client(), self.app.test_client()
        self.headers = {"Origin": "http://localhost"}
        self.a.post("/demo/alex", json={}, headers=self.headers)
        self.b.post("/demo/sam", json={}, headers=self.headers)

    def state(self, client, **data):
        res = client.post("/api/state", json=data, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        return res.get_json()

    def vote(self, client, name, vote="love"):
        return self.state(client, action="vote", name=name, vote=vote)

    def test_privacy_matches_and_undo(self):
        self.vote(self.a, "Pearl")
        state = self.state(self.b)
        self.assertFalse(state["votes"] or state["rank"] or state["overlap"])
        self.assertEqual(self.vote(self.b, "Pearl", "maybe")["overlap"], ["Pearl"])
        self.assertEqual(self.vote(self.b, "Pearl")["rank"], ["Pearl"])
        self.assertEqual(self.state(self.b, action="undo")["votes"], {"Pearl": "maybe"})
        self.vote(self.b, "Pearl", "pass")
        self.assertEqual(self.state(self.a)["overlap"], [])
        self.assertEqual(self.state(self.a, action="undo")["votes"], {})

    def test_independent_ranks_and_conflict(self):
        for person in [self.a, self.b]:
            for name in ["Leo", "Ivy"]:
                self.vote(person, name)
        ranking = ["Leo", "Ivy"]
        self.assertIsNone(self.state(self.a, action="rank", rank=ranking)["theirs"])
        self.assertIsNone(self.state(self.b)["theirs"])
        self.assertEqual(
            self.state(self.b, action="rank", rank=ranking[::-1])["theirs"], ranking
        )
        self.vote(self.b, "Leo", "pass")
        res = self.a.post(
            "/api/state", json={"action": "rank", "rank": ranking}, headers=self.headers
        )
        self.assertEqual(res.status_code, 409)

    def test_questionnaire_filters_and_custom_names(self):
        p = {
            "styles": ["Nature"],
            "family": "Luna, Ivy",
            "avoid": "Stella",
            "likes": "Amélie",
            "surname": "North",
        }
        self.state(self.a, action="profile", profile=p)
        state = self.state(self.b)
        self.assertEqual(state["profile"], {})
        self.assertNotIn("North", str(state))
        names = {c["name"] for c in state["deck"]}
        self.assertTrue({"Luna", "Ivy", "Stella"}.isdisjoint(names))
        self.assertIn("Amélie", names)
        filters = {"gender": "Girl", "size": "Short", "initial": "R", "pop": "Rare"}
        deck = self.state(self.b, filters=filters)["deck"]
        self.assertTrue(deck)
        self.assertTrue(
            all(
                x["gender"] == "Girl"
                and x["name"][0] == "R"
                and len(x["name"]) <= 4
                and (not x["rank"] or x["rank"] > 1000)
                for x in deck
            )
        )
        self.vote(self.b, "Amélie")
        self.assertEqual(self.vote(self.a, "Amélie")["rank"], ["Amélie"])

    def test_isolation_and_validation(self):
        self.assertEqual(
            self.app.test_client()
            .post("/api/state", json={}, headers=self.headers)
            .status_code,
            401,
        )
        self.assertEqual(self.a.post("/api/state", json={}).status_code, 403)
        for bad in [
            {"action": "vote", "name": "<script>", "vote": "love"},
            {"action": "profile", "profile": []},
            {"action": "vote", "name": "Ivy", "vote": "skip"},
            {"action": "other"},
            {"filters": {"size": "XX"}},
        ]:
            self.assertEqual(
                self.a.post("/api/state", json=bad, headers=self.headers).status_code,
                400,
            )

    def test_production_identity(self):
        app = create_app(
            {
                "TESTING": True,
                "DEMO": False,
                "DATA_DIR": self.path,
                "PEOPLE": ["one", "two"],
                "BASE_URL": "https://example.org",
                "ISSUER": "https://id.example.org",
                "SECRET_KEY": "test",
                "CLIENT_ID": "test",
                "CLIENT_SECRET": "test",
            }
        )
        client = app.test_client()
        host = "https://example.org"
        headers = {"Origin": host}
        self.assertEqual(
            client.post(
                "/demo/alex", json={}, headers=headers, base_url=host
            ).status_code,
            404,
        )
        with patch(
            "authlib.integrations.flask_client.apps.FlaskOAuth2App.authorize_access_token"
        ) as oauth:
            for subject, code in [("unknown", 403), ("one", 302), ("two", 302)]:
                oauth.return_value = {
                    "userinfo": {
                        "iss": "https://id.example.org",
                        "sub": subject,
                        "given_name": subject,
                    }
                }
                self.assertEqual(
                    client.get("/callback", base_url=host).status_code, code
                )
                if code == 302:
                    state = client.post(
                        "/api/state", json={}, headers=headers, base_url=host
                    ).get_json()
                    self.assertEqual(state["me"], subject)
                    client.post("/logout", json={}, headers=headers, base_url=host)
                    self.assertEqual(
                        client.post(
                            "/api/state", json={}, headers=headers, base_url=host
                        ).status_code,
                        401,
                    )
