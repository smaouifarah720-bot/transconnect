from config.mcp import mcp
from config.mcp_auth import entreprise_courante

from .serializers import EntrepriseSerializer


@mcp.resource("transconnect://entreprises/moi", mime_type="application/json")
def mon_entreprise() -> dict:
    "Fiche de votre entreprise sans les données du compte gérant."
    return EntrepriseSerializer(entreprise_courante()).data
