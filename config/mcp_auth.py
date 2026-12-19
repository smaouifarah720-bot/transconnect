from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken as MCPAccessToken
from mcp.server.mcpserver.exceptions import ToolError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken

from EntrepriseApp.models import Utilisateur


class JWTTokenVerifier:
    """Vérifie le jeton d'accès SimpleJWT envoyé dans l'en-tête Authorization: Bearer."""

    async def verify_token(self, token: str) -> MCPAccessToken | None:
        try:
            jwt = AccessToken(token)  # signature + expiration + type "access"
            user_id = jwt[api_settings.USER_ID_CLAIM]
            expiration = jwt["exp"]
        except (TokenError, KeyError):
            return None
        if (
            not isinstance(expiration, int)
            or not isinstance(user_id, str)
            or not await Utilisateur.objects.filter(
                pk=user_id, is_active=True
            ).aexists()
        ):
            return None
        return MCPAccessToken(
            token=token,
            client_id="transconnect",
            subject=str(user_id),
            scopes=[],
            expires_at=expiration,
        )


def utilisateur_courant() -> Utilisateur:
    """Équivalent MCP de request.user."""
    access = get_access_token()
    if access is None:
        raise ToolError("Utilisateur non authentifié.")
    user = (
        Utilisateur.objects.select_related("entreprise")
        .filter(pk=access.subject, is_active=True)
        .first()
    )
    if not user:
        raise ToolError("Utilisateur non authentifié.")
    return user


def entreprise_courante(type_requis: str | None = None):
    user = utilisateur_courant()
    entreprise = getattr(user, "entreprise", None)
    if entreprise is None:
        raise ToolError("Votre compte n'est associé à aucune entreprise.")
    if user.role != entreprise.type_entreprise:
        raise ToolError("Le rôle du compte ne correspond pas à son entreprise.")
    if type_requis and entreprise.type_entreprise != {
        "transporteur": "t",
        "chargeur": "c",
    }.get(type_requis):
        raise ToolError(f"Action réservée aux entreprises de type {type_requis}.")
    return entreprise
