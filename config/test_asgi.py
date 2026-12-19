from datetime import timedelta
from secrets import token_urlsafe

from django.test import TransactionTestCase, override_settings
from rest_framework_simplejwt.tokens import AccessToken
from starlette.testclient import TestClient

from config.asgi import application
from EntrepriseApp.models import Utilisateur


@override_settings(DEBUG=True, ALLOWED_HOSTS=["127.0.0.1", "testserver"])
class TestASGI(TransactionTestCase):
    def test_routes_and_jwt(self):
        password = token_urlsafe()
        user = Utilisateur.objects.create_user(
            username="demo", email="demo@gmail.com", password=password
        )
        response = self.client.post(
            "/api/auth/jwt/", {"username": user.username, "password": password}
        )
        self.assertEqual(response.status_code, 200)
        pair = response.json()
        auth = {"Authorization": "Bearer " + pair["access"]}
        expired = AccessToken.for_user(user)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        with TestClient(application, base_url="http://127.0.0.1:8000") as client:
            for path in ("/expedition/home/", "/admin/", "/static/admin/css/base.css"):
                self.assertEqual(client.get(path).status_code, 200)
            for path in ("", "expeditions/", "entreprises/", "offres/", "vehicules/"):
                self.assertEqual(
                    client.get("/api/" + path, headers=auth).status_code, 200
                )
            discovery = "/.well-known/oauth-protected-resource/mcp"
            self.assertEqual(
                client.get(discovery).json()["resource"], "http://127.0.0.1:8000/mcp"
            )
            for token in (None, "incorrect", str(expired), pair["refresh"]):
                headers = {"Authorization": "Bearer " + token} if token else {}
                response = client.post("/mcp", headers=headers)
                self.assertEqual(response.status_code, 401)
                self.assertIn(discovery, response.headers["www-authenticate"])
            version = "2026-07-28"
            meta = {
                "io.modelcontextprotocol/protocolVersion": version,
                "io.modelcontextprotocol/clientCapabilities": {},
            }
            headers = {
                **auth,
                "MCP-Protocol-Version": version,
                "Accept": "application/json, text/event-stream",
                "Mcp-Method": "tools/list",
            }
            request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/list",
                "params": {"_meta": meta},
            }
            response = client.post("/mcp", headers=headers, json=request)
            self.assertEqual(response.status_code, 200)
            self.assertIn("rechercher_expeditions", response.text)
            self.assertNotIn("entreprise_id", response.text)
            headers.update({"Mcp-Method": "tools/call", "Mcp-Name": "mes_vehicules"})
            request.update(
                method="tools/call",
                params={"_meta": meta, "name": "mes_vehicules", "arguments": {}},
            )
            response = client.post("/mcp", headers=headers, json=request)
            self.assertIn("aucune entreprise", response.text)
            user.is_active = False
            user.save()
            self.assertEqual(client.post("/mcp", headers=auth).status_code, 401)
