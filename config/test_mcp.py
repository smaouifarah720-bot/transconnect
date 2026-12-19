from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.test import TestCase
from django.utils import timezone
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from config.mcp import mcp
from config.mcp_auth import JWTTokenVerifier
from EntrepriseApp.models import Entreprise, Utilisateur
from ExpeditionApp import mcp_tools as expeditions
from ExpeditionApp.models import Expedition
from OffreApp import mcp_tools as offres
from OffreApp.models import offre
from VehiculeApp import mcp_tools as vehicules
from VehiculeApp.models import Vehicule


class MCPTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        companies = []
        for i, role in enumerate("cctt"):
            user = Utilisateur.objects.create_user(
                username=f"demo{i}", email=f"demo{i}@gmail.com", role=role
            )
            companies.append(
                Entreprise.objects.create(
                    gerant=user,
                    raison_social=f"Test {i}",
                    type_entreprise=role,
                    matricule_fiscal=f"1234567AAM00{i}",
                    adresse="Adresse de démonstration, Tunis",
                )
            )
        cls.a, cls.b, cls.t, cls.z = companies
        cls.v, cls.w = [
            Vehicule.objects.create(
                entreprise=company,
                immatriculation=f"TEST-{company.pk}",
                type_vehicule="fourgon",
                capacite_kg=500,
                disponible=True,
            )
            for company in (cls.t, cls.z)
        ]
        cls.date = timezone.now() + timedelta(days=2)
        cls.e = Expedition.objects.create(
            entreprise=cls.a,
            ville_depart="Sfax",
            ville_arrive="Tunis",
            date_souhaitee=cls.date,
            poids_kg=100,
            statut="publiee",
            description="Test",
        )

    def login_as(self, company):
        token = AccessToken.for_user(company.gerant)
        verified = async_to_sync(JWTTokenVerifier().verify_token)(str(token))
        self.assertIsNotNone(verified)
        return patch("config.mcp_auth.get_access_token", return_value=verified)

    def test_access(self):
        verify = async_to_sync(JWTTokenVerifier().verify_token)
        user = self.t.gerant
        valid = str(AccessToken.for_user(user))
        expired = AccessToken.for_user(user)
        expired.set_exp(lifetime=timedelta(seconds=-5))
        for invalid in ("invalid", str(expired), str(RefreshToken.for_user(user))):
            self.assertIsNone(verify(invalid))
        user.is_active = False
        user.save()
        self.assertIsNone(verify(valid))
        user.delete()
        self.assertIsNone(verify(valid))
        with self.assertRaises(ToolError):
            vehicules.mes_vehicules()

    def test_fleet_ownership(self):
        with self.login_as(self.z):
            self.assertEqual([v["id"] for v in vehicules.mes_vehicules()], [self.w.pk])
            for pk in (self.v.pk, 999):
                with self.assertRaisesRegex(ToolError, "introuvable"):
                    vehicules.changer_disponibilite(pk, False)
        self.v.refresh_from_db()
        self.assertTrue(self.v.disponible)
        with self.login_as(self.t):
            for _ in range(2):
                self.assertFalse(
                    vehicules.changer_disponibilite(self.v.pk, False)["disponible"]
                )
            with self.assertRaisesRegex(ToolError, "pas disponible"):
                offres.proposer_offre(self.e.reference, self.v.pk, 20, 1)
        with self.login_as(self.a):
            with self.assertRaises(ToolError):
                vehicules.changer_disponibilite(self.v.pk, True)

    def test_search_and_resource(self):
        day = self.date.date()
        self.assertEqual(
            len(expeditions.rechercher_expeditions("sfax", "TUNIS", day, day, 100)), 1
        )
        self.assertFalse(expeditions.rechercher_expeditions("Sfax", poids_max_kg=99))
        self.assertEqual(
            expeditions.fiche_expedition(self.e.reference)["nombre_offres"], 0
        )
        self.assertIn("confirmation", expeditions.trajets_compatibles("Sfax", "TEST"))
        self.e.statut = "annulee"
        self.e.save()
        self.assertFalse(expeditions.rechercher_expeditions())
        for ref in ("absent", self.e.reference):
            with self.assertRaises(ResourceNotFoundError):
                expeditions.fiche_expedition(ref)

    def test_offer_rules_and_rest(self):
        with self.login_as(self.t):
            for args in [(self.w.pk, 10, 1), (self.v.pk, 0, 1), (self.v.pk, 10, 0)]:
                with self.assertRaises(ToolError):
                    offres.proposer_offre(self.e.reference, *args)
            with self.assertRaises(ToolError):
                offres.proposer_offre("absent", self.v.pk, 20, 1)
            self.e.poids_kg = 501
            self.e.save()
            with self.assertRaisesRegex(ToolError, "insuffisante"):
                offres.proposer_offre(self.e.reference, self.v.pk, 20, 1)
            self.e.poids_kg = 100
            self.e.save()
            data = offres.proposer_offre(self.e.reference, self.v.pk, 20, 1)
            with self.assertRaisesRegex(ToolError, "déjà"):
                offres.proposer_offre(self.e.reference, self.v.pk, 20, 1)
        self.client.force_login(self.t.gerant)
        self.assertEqual(self.client.get("/api/offres/").json(), [data])

    def test_publish(self):
        with self.login_as(self.b):
            for city, weight, date in [
                ("sfax", 1, self.date),
                ("Tunis", 0, self.date),
                ("Tunis", 1, self.date - timedelta(days=4)),
            ]:
                with self.assertRaises(ToolError):
                    expeditions.publier_expedition(
                        "Sfax", city, Decimal(weight), date, "Test"
                    )
            data = expeditions.publier_expedition(
                "Sfax", "Tunis", Decimal(5), self.date, "Test"
            )
            self.assertEqual(data["entreprise"], self.b.pk)
            self.assertEqual(data["statut"], "publiee")
            self.assertEqual(self.a.expeditions.count(), 1)
        with self.login_as(self.t), self.assertRaises(ToolError):
            expeditions.publier_expedition(
                "Sfax", "Tunis", Decimal(5), self.date, "Test"
            )

    def test_own_shipments(self):
        with self.login_as(self.b):
            self.assertEqual(expeditions.mes_expeditions(), [])
        with self.login_as(self.a):
            self.assertEqual(expeditions.mes_expeditions("publiee")[0]["id"], self.e.pk)
            self.assertEqual(expeditions.mes_expeditions("attribuee"), [])
            with self.assertRaises(ToolError):
                expeditions.mes_expeditions("inconnu")
        with self.login_as(self.t), self.assertRaises(ToolError):
            expeditions.mes_expeditions()

    def test_received(self):
        for company, vehicle, delay in [(self.t, self.v, 3), (self.z, self.w, 1)]:
            with self.login_as(company):
                offres.proposer_offre(self.e.reference, vehicle.pk, 20, delay)
        with self.login_as(self.a):
            result = expeditions.offres_recues(self.e.reference)
            self.assertEqual([row["delai_jours"] for row in result], [1, 3])
            self.client.force_login(self.a.gerant)
            self.assertEqual(
                self.client.get(f"/api/expeditions/{self.e.pk}/offres/").json(), result
            )
        with self.login_as(self.b):
            for ref in ("absent", self.e.reference):
                with self.assertRaisesRegex(ToolError, "introuvable"):
                    expeditions.offres_recues(ref)
        with self.login_as(self.t), self.assertRaises(ToolError):
            expeditions.offres_recues(self.e.reference)
        self.assertIn(
            "sans rien accepter", expeditions.comparer_offres(self.e.reference)
        )

    def test_company(self):
        from EntrepriseApp.mcp_tools import mon_entreprise

        for company in (self.a, self.b, self.t, self.z):
            with self.login_as(company):
                data = mon_entreprise()
                self.assertEqual(data["id"], company.pk)
                self.assertEqual(set(data), {"id", "raison_social", "type_entreprise"})

    def test_withdraw(self):
        with self.login_as(self.t):
            pk = offres.proposer_offre(self.e.reference, self.v.pk, 20, 2)["id"]
        for company in (self.z, self.a):
            with self.login_as(company), self.assertRaises(ToolError):
                offres.retirer_offre(pk)
        with self.login_as(self.t):
            self.assertEqual(offres.retirer_offre(pk)["offre_retiree"], pk)
            self.assertFalse(offre.objects.filter(pk=pk).exists())
            with self.assertRaises(ToolError):
                offres.retirer_offre(pk)
            pk = offres.proposer_offre(self.e.reference, self.v.pk, 20, 2)["id"]
            offre.objects.filter(pk=pk).update(statut="r")
            with self.assertRaises(ToolError):
                offres.retirer_offre(pk)

    def test_acceptance(self):
        with self.login_as(self.t):
            pk = offres.proposer_offre(self.e.reference, self.v.pk, 20, 2)["id"]
        with self.login_as(self.z):
            other = offres.proposer_offre(self.e.reference, self.w.pk, 30, 1)["id"]
        for company in (self.b, self.t):
            with self.login_as(company), self.assertRaises(ToolError):
                offres.accepter_offre(pk)
        with self.login_as(self.a):
            self.assertEqual(offres.accepter_offre(pk)["statut"], "a")
            with self.assertRaises(ToolError):
                offres.accepter_offre(other)
        self.e.refresh_from_db()
        self.assertEqual(self.e.statut, "attribuee")
        self.assertEqual(offre.objects.get(pk=other).statut, "r")

    def test_limit_and_sort(self):
        for index in range(21):
            Expedition.objects.create(
                entreprise=self.a,
                ville_depart="Sfax",
                ville_arrive="Tunis",
                date_souhaitee=self.date + timedelta(days=21 - index),
                poids_kg=100,
                statut="publiee",
                description="Texte utilisateur",
            )
        result = expeditions.rechercher_expeditions()
        self.assertEqual(len(result), 20)
        dates = [item["date_souhaitee"] for item in result]
        self.assertEqual(dates, sorted(dates))

    def test_wrong_role_and_unpublished(self):
        self.e.statut = "annulee"
        self.e.save()
        for company in (self.a, self.t):
            with self.login_as(company), self.assertRaises(ToolError):
                offres.proposer_offre(self.e.reference, self.v.pk, 20, 1)
        self.t.gerant.role = "c"
        self.t.gerant.save()
        with self.login_as(self.t), self.assertRaisesRegex(ToolError, "rôle"):
            vehicules.mes_vehicules()

    def test_schema(self):
        from mcp import Client

        async def check():
            async with Client(mcp) as client:
                tools = {tool.name: tool for tool in (await client.list_tools()).tools}
                self.assertEqual(len(tools), 9)
                for tool in tools.values():
                    self.assertNotIn("entreprise_id", tool.input_schema["properties"])
                for name in ("retirer_offre", "accepter_offre"):
                    annotations = tools[name].annotations
                    self.assertTrue(annotations and annotations.destructive_hint)
                availability = tools["changer_disponibilite"].annotations
                self.assertTrue(availability and availability.idempotent_hint)
                for args in ({"poids_max_kg": -5}, {"date_max": "invalide"}):
                    response = await client.call_tool("rechercher_expeditions", args)
                    self.assertTrue(response.is_error)

        async_to_sync(check)()

    def test_shipment_deletion_requires_owner_and_confirmation(self):
        for route in ("delete", "deleteclass"):
            path = f"/expedition/{route}/{self.e.pk}/"
            self.client.logout()
            self.assertEqual(self.client.post(path).status_code, 404)
            for other in (self.b, self.t):
                self.client.force_login(other.gerant)
                self.assertEqual(self.client.post(path).status_code, 404)
            self.client.force_login(self.a.gerant)
            self.assertEqual(self.client.get(path).status_code, 200)
            self.assertTrue(Expedition.objects.filter(pk=self.e.pk).exists())
        self.assertEqual(self.client.post(path).status_code, 302)
        self.assertFalse(Expedition.objects.filter(pk=self.e.pk).exists())
