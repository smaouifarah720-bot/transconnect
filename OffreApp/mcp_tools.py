from typing import Annotated

from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

from config.mcp import mcp
from config.mcp_auth import entreprise_courante
from config.mcp_utils import enregistrer
from ExpeditionApp.models import Expedition
from .serializers import OffreSerializer


@mcp.tool()
def proposer_offre(
    reference: Annotated[str, Field(description="Référence de l'expédition, ex. EXP-26-00001")],
    vehicule_id: Annotated[int, Field(description="Identifiant d'un de vos véhicules (voir mes_vehicules)")],
    prix_tnd: Annotated[float, Field(description="Prix proposé en dinars tunisiens")],
    delai_jours: Annotated[int, Field(description="Délai de livraison en jours")],
) -> dict:
    """Propose une offre sur une expédition publiée, au nom de l'entreprise connectée."""
    entreprise = entreprise_courante('transporteur')
    expedition = Expedition.objects.filter(reference=reference, statut='publiee').first()
    if expedition is None:
        raise ToolError(f"Aucune expédition {reference}.")
    serializer = OffreSerializer(data={
        'expedition': expedition.pk,
        'vehicule': vehicule_id,
        'prix': prix_tnd,
        'delai_jours': delai_jours,
    }, context={"entreprise": entreprise})
    return enregistrer(serializer)
