import json

from django.core.management.base import BaseCommand
from django.test import Client


class Command(BaseCommand):
    help = "Run API smoke checks against the configured demo database."

    def handle(self, *args, **options):
        client = Client()

        admin_token = self._login(client, "admin", "Admin@123")
        dashboard = self._get(client, "/api/admin/dashboard", admin_token)
        self.stdout.write(f"Dashboard requiredScoreCount={dashboard['data']['requiredScoreCount']}")

        export_response = client.get(
            "/api/exports/summary",
            HTTP_AUTHORIZATION=f"Bearer {admin_token}",
        )
        if export_response.status_code != 200 or not export_response.content.startswith(b"PK"):
            raise RuntimeError("summary export failed")
        self.stdout.write("Summary export OK")

        for export_type in ["scoreTable", "expertSummary", "publicTable"]:
            response = client.get(
                f"/api/admin/exports/{export_type}",
                {"title": "艺术表演类集体项目-班级合唱-甲组"},
                HTTP_AUTHORIZATION=f"Bearer {admin_token}",
            )
            if response.status_code != 200 or not response.content.startswith(b"PK"):
                raise RuntimeError(f"{export_type} export failed")
            content_disposition = response.get("Content-Disposition", "")
            if "filename*=UTF-8''" not in content_disposition:
                raise RuntimeError(f"{export_type} export filename header missing UTF-8 filename")
        self.stdout.write("Template exports OK")

        expert_token = self._login(client, "expert01", "Expert@123")
        programs = self._get(client, "/api/expert/programs", expert_token)["data"]["list"]
        if not programs:
            raise RuntimeError("expert01 has no assigned programs")
        self.stdout.write(f"expert01 assigned programs={len(programs)}")

        invalid_response = client.post(
            "/api/expert/scores/save",
            data=json.dumps({"items": [{"programId": programs[0]["id"], "score": "101.00"}]}),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {expert_token}",
        )
        if invalid_response.status_code != 400:
            raise RuntimeError("invalid score validation did not fail")
        self.stdout.write("Invalid score validation OK")

        target = next((item for item in programs if item["scoreStatus"] == "UNSCORED"), None)
        if target:
            self._post(
                client,
                "/api/expert/scores/save",
                expert_token,
                {"items": [{"programId": target["id"], "score": "95.25", "comment": "smoke draft"}]},
            )
            self._post(
                client,
                "/api/expert/scores/submit",
                expert_token,
                {"items": [{"programId": target["id"], "score": "95.25", "comment": "smoke submit"}]},
            )
            self.stdout.write(f"Score save/submit OK programId={target['id']}")
        else:
            self.stdout.write("Score save/submit skipped: no UNSCORED program for expert01")

        records = self._get(client, "/api/expert/records", expert_token)
        self.stdout.write(f"expert01 records={len(records['data']['list'])}")
        self.stdout.write(self.style.SUCCESS("Smoke checks passed."))

    def _login(self, client, account, password):
        response = client.post(
            "/api/auth/login",
            data=json.dumps({"account": account, "password": password}),
            content_type="application/json",
        )
        if response.status_code != 200:
            raise RuntimeError(f"login failed for {account}: {response.status_code} {response.content!r}")
        payload = response.json()
        if payload.get("code") != 0:
            raise RuntimeError(f"login returned error for {account}: {payload}")
        return payload["data"]["accessToken"]

    def _get(self, client, path, token):
        response = client.get(path, HTTP_AUTHORIZATION=f"Bearer {token}")
        if response.status_code != 200:
            raise RuntimeError(f"GET {path} failed: {response.status_code} {response.content!r}")
        payload = response.json()
        if payload.get("code") != 0:
            raise RuntimeError(f"GET {path} returned error: {payload}")
        return payload

    def _post(self, client, path, token, payload):
        response = client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )
        if response.status_code != 200:
            raise RuntimeError(f"POST {path} failed: {response.status_code} {response.content!r}")
        body = response.json()
        if body.get("code") != 0:
            raise RuntimeError(f"POST {path} returned error: {body}")
        return body
