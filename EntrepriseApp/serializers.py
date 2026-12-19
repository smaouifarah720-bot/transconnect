from rest_framework import serializers

from .models import Entreprise


class EntrepriseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Entreprise
        fields = ("id", "raison_social", "type_entreprise")
