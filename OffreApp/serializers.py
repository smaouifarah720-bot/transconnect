from django.utils import timezone
from rest_framework import serializers

from config.serializer_mixins import ModelCleanMixin

from .models import offre


class OffreSerializer(ModelCleanMixin, serializers.ModelSerializer):
    type_vehicule = serializers.CharField(
        source="vehicule.type_vehicule", read_only=True
    )
    date_proposition = serializers.DateTimeField(default=timezone.now)

    class Meta:
        model = offre
        fields = "__all__"
        read_only_fields = ("entreprise", "statut")


def offres_triees(expedition):
    qs = expedition.offres.select_related("vehicule").order_by("prix", "delai_jours")
    return OffreSerializer(qs, many=True).data
