from typing import Annotated

from django.core.exceptions import ValidationError
from django.db import transaction
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from config.mcp import mcp
from config.mcp_auth import entreprise_courante
from config.mcp_utils import enregistrer
from ExpeditionApp.models import Expedition

from .models import offre
from .serializers import OffreSerializer


@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=False, destructive_hint=False, idempotent_hint=False
    )
)
def proposer_offre(
    reference: Annotated[
        str, Field(description="Référence de l'expédition, ex. EXP_26_00001")
    ],
    vehicule_id: Annotated[
        int, Field(description="Identifiant d'un de vos véhicules (voir mes_vehicules)")
    ],
    prix_tnd: Annotated[float, Field(description="Prix proposé en dinars tunisiens")],
    delai_jours: Annotated[int, Field(description="Délai de livraison en jours")],
) -> dict:
    """Propose une offre sur une expédition publiée, au nom de l'entreprise connectée."""
    entreprise = entreprise_courante("transporteur")
    expedition = Expedition.objects.filter(
        reference=reference, statut="publiee"
    ).first()
    if expedition is None:
        raise ToolError(f"Aucune expédition {reference}.")
    serializer = OffreSerializer(
        data={
            "expedition": expedition.pk,
            "vehicule": vehicule_id,
            "prix": prix_tnd,
            "delai_jours": delai_jours,
        },
        context={"entreprise": entreprise},
    )
    return enregistrer(serializer)


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True))
def retirer_offre(
    offre_id: Annotated[
        int, Field(description="Identifiant de votre offre encore proposée", gt=0)
    ],
) -> dict:
    """Supprime définitivement une offre proposée par le transporteur connecté."""
    entreprise = entreprise_courante("transporteur")
    with transaction.atomic():
        proposition = (
            entreprise.offres.select_for_update()
            .filter(pk=offre_id, statut="p")
            .first()
        )
        if not proposition:
            raise ToolError("Offre proposée introuvable.")
        proposition.delete()
    return {"offre_retiree": offre_id}


@mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True))
def accepter_offre(
    offre_id: Annotated[
        int, Field(description="Offre à accepter après confirmation explicite", gt=0)
    ],
) -> dict:
    """Attribue votre expédition et refuse les offres concurrentes. Réservé au chargeur."""
    entreprise = entreprise_courante("chargeur")
    with transaction.atomic():
        proposition = (
            offre.objects.select_for_update()
            .filter(
                pk=offre_id,
                expedition__entreprise=entreprise,
                expedition__statut="publiee",
                statut="p",
            )
            .first()
        )
        if not proposition:
            raise ToolError("Offre proposée introuvable.")
        proposition.statut = "a"
        try:
            proposition.save(update_fields=["statut", "updated_at"])
        except ValidationError as exc:
            raise ToolError(" ".join(map(str, exc.messages))) from exc
        return OffreSerializer(proposition).data
