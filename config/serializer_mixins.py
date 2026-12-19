from copy import copy

from django.core.exceptions import ValidationError
from rest_framework import serializers


class ModelCleanMixin:
    def validate(self, attrs):
        attrs = super().validate(attrs)
        obj = copy(self.instance) if self.instance else self.Meta.model()
        if not self.instance:
            user = getattr(self.context.get("request"), "user", None)
            obj.entreprise = self.context.get("entreprise") or getattr(
                user, "entreprise", None
            )
            if not obj.entreprise_id:
                raise serializers.ValidationError("Entreprise requise.")
            attrs["entreprise"] = obj.entreprise
        for field, value in attrs.items():
            setattr(obj, field, value)
        try:
            obj.clean()
        except ValidationError as exc:
            raise serializers.ValidationError(
                getattr(exc, "message_dict", exc.messages)
            ) from exc
        return attrs
