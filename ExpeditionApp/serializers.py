from rest_framework import serializers
from .models import Expedition
class ExpeditionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expedition
        fields = '__all__' 
        read_only_fields = ['entreprise']
    def validate_poids(self, value):
        if not value <= 0:
            raise serializers.ValidationError("Le poids doit etre superieur a 0.")
        return(value)
    def Validate_Entreprise(self, value):
        if value.type_entreprise != 'c':
              raise serializers.ValidationError("Une expedition ne peut etre cree que par un chargeur")
        return(value)