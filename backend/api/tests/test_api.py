import json
from datetime import datetime, timedelta, timezone
from unittest import mock

from django.test import SimpleTestCase

from api.errors import ApiError


def future_iso(hours=2):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def post(client, path, payload):
    return client.post(path, data=json.dumps(payload), content_type="application/json")


class RoutesValidationTests(SimpleTestCase):
    def valid(self, **overrides):
        body = {"origin": "Dallas, TX", "destination": "Denver, CO", "departure": future_iso(),
                "load_lb": 42000, "interval_mi": 25}
        body.update(overrides)
        return body

    def assertError(self, resp, status, code):
        self.assertEqual(resp.status_code, status)
        self.assertEqual(resp.json()["error"]["code"], code)

    def test_health(self):
        self.assertEqual(self.client.get("/api/health/").json(), {"status": "ok"})

    def test_same_origin_and_destination(self):
        self.assertError(post(self.client, "/api/routes/", self.valid(destination=" dallas, tx ")), 400, "same_location")

    def test_invalid_load(self):
        for load in (0, -5, 90000, "abc"):
            with self.subTest(load=load):
                self.assertError(post(self.client, "/api/routes/", self.valid(load_lb=load)), 400, "invalid_load" if load != "abc" else "invalid_request")

    def test_invalid_departure(self):
        self.assertError(post(self.client, "/api/routes/", self.valid(departure="tomorrow-ish")), 400, "invalid_departure")
        self.assertError(post(self.client, "/api/routes/", self.valid(departure="2020-01-01T00:00:00Z")), 400, "invalid_departure")

    def test_invalid_interval(self):
        self.assertError(post(self.client, "/api/routes/", self.valid(interval_mi=15)), 400, "invalid_interval")

    def test_missing_token_gives_clear_error(self):
        with self.settings(MAPBOX_ACCESS_TOKEN=""):
            self.assertError(post(self.client, "/api/routes/", self.valid()), 503, "not_configured")

    def test_unexpected_errors_are_hidden(self):
        with mock.patch("api.views.geocode", side_effect=RuntimeError("secret stack detail")):
            resp = post(self.client, "/api/routes/", self.valid())
        self.assertEqual(resp.status_code, 500)
        self.assertNotIn("secret", resp.content.decode())

    def test_origin_not_found(self):
        err = ApiError("Could not find a location for the origin.", 422, "invalid_origin")
        with mock.patch("api.views.geocode", side_effect=err):
            self.assertError(post(self.client, "/api/routes/", self.valid()), 422, "invalid_origin")


class AssessValidationTests(SimpleTestCase):
    def test_rejects_missing_routes(self):
        resp = post(self.client, "/api/assess/", {"departure": future_iso(), "load_lb": 1000})
        self.assertEqual(resp.status_code, 400)

    def test_rejects_malformed_checkpoints(self):
        body = {"departure": future_iso(), "load_lb": 1000,
                "routes": [{"id": "r", "distance_mi": 10, "duration_s": 600, "checkpoints": [{"nope": 1}]}]}
        self.assertEqual(post(self.client, "/api/assess/", body).status_code, 400)
