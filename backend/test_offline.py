"""Local regressions for a fresh checkout. No tenant or network access."""
import unittest
from unittest.mock import AsyncMock, patch
import httpx
import auth
from main import app
from policy_fetcher import POLICY_ENDPOINTS, _fetch_policy_type, _extract_platform, graph_client


class PolicyTests(unittest.IsolatedAsyncioTestCase):
    async def test_each_endpoint_and_missing_permission(self):
        self.assertIn("DeviceManagementScripts.Read.All", auth.SCOPES)
        self.assertTrue(app.routes)
        for key, config in POLICY_ENDPOINTS.items():
            with self.subTest(key=key):
                fake = AsyncMock(return_value=[{"id": "sample", "name": "Sample policy"}])
                with patch.object(graph_client, "get_all", fake):
                    rows = await _fetch_policy_type(key, config)
                fake.assert_awaited_once_with(config["endpoint"])
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0].policy_type, key)
                self.assertEqual(rows[0].platform, config.get("platform"))
        error = httpx.HTTPStatusError("missing access", request=httpx.Request("GET", "https://example.invalid"),
                                      response=httpx.Response(403))
        with patch.object(graph_client, "get_all", AsyncMock(side_effect=error)), patch('builtins.print') as log:
            self.assertEqual(await _fetch_policy_type("macosShellScript", POLICY_ENDPOINTS["macosShellScript"]), [])
            self.assertIn("403", str(log.call_args_list))

    def test_auth_failures_keep_provider_details_private(self):
        with patch.object(auth, "_get_app", side_effect=RuntimeError("internal detail")):
            result = auth.check_auth()
            self.assertFalse(result["authenticated"])
            self.assertNotIn("internal detail", result["error"])

    def test_platform_precedence(self):
        self.assertEqual(_extract_platform({"platform":"macOS","@odata.type":"appleEnrollment"}), "macOS")
        self.assertEqual(_extract_platform({"@odata.type":"androidManagedAppProtection"}), "Android")
