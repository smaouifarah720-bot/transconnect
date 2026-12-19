from django.core.exceptions import ValidationError
from mcp.server.mcpserver.exceptions import ToolError


def enregistrer(serializer):
    if not serializer.is_valid():
        details = "; ".join(
            f"{champ} : {' '.join(map(str, messages))}"
            for champ, messages in serializer.errors.items()
        )
        raise ToolError(f"Données refusées - {details}")
    try:
        serializer.save()
    except ValidationError as exc:
        raise ToolError(" ".join(map(str, exc.messages))) from exc
    return serializer.data
