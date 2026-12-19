from rest_framework import serializers
from config.serializer_mixins import ModelCleanMixin
from .models import Vehicule


class VehiculeSerializer(ModelCleanMixin, serializers.ModelSerializer):
    class Meta:
        model = Vehicule
        fields = '__all__'
        read_only_fields = ['entreprise']
