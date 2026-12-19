from django.utils import timezone
from rest_framework import serializers

from config.serializer_mixins import ModelCleanMixin

from .models import Expedition


class ExpeditionSerializer(ModelCleanMixin, serializers.ModelSerializer):
    class Meta:
        model = Expedition
        fields = "__all__"
        read_only_fields = ("entreprise", "reference")

    def validate_poids_kg(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le poids doit être strictement positif.")
        return value

    def validate_date_souhaitee(self, value):
        if value < timezone.now():
            raise serializers.ValidationError("La date ne peut pas être passée.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        depart = attrs.get("ville_depart", getattr(self.instance, "ville_depart", ""))
        arrivee = attrs.get("ville_arrive", getattr(self.instance, "ville_arrive", ""))
        if depart.casefold() == arrivee.casefold():
            raise serializers.ValidationError("Les villes doivent être différentes.")
        return attrs
