from typing import Annotated

from django.core.exceptions import ValidationError
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from config.mcp import mcp
from config.mcp_auth import entreprise_courante

from .serializers import VehiculeSerializer


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True))
def mes_vehicules() -> list[dict]:
    """Liste les véhicules de l'entreprise de l'utilisateur connecté (transporteur)."""
    entreprise = entreprise_courante("transporteur")
    return VehiculeSerializer(
        entreprise.vehicules.order_by("immatriculation"), many=True
    ).data


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, idempotent_hint=True))
def changer_disponibilite(
    vehicule_id: Annotated[
        int, Field(description="Identifiant renvoyé par mes_vehicules", gt=0)
    ],
    disponible: Annotated[
        bool, Field(description="Vrai pour permettre de nouvelles offres")
    ],
) -> dict:
    "Rend un véhicule de votre entreprise disponible ou indisponible pour de nouvelles offres."
    entreprise = entreprise_courante("transporteur")
    vehicule = entreprise.vehicules.filter(pk=vehicule_id).first()
    if not vehicule:
        raise ToolError(f"Véhicule {vehicule_id} introuvable.")
    if vehicule.disponible != disponible:
        vehicule.disponible = disponible
        try:
            vehicule.save(update_fields=["disponible", "updated_at"])
        except ValidationError as exc:
            raise ToolError(" ".join(map(str, exc.messages))) from exc
    return VehiculeSerializer(vehicule).data
