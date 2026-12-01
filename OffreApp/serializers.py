from rest_framework import serializers
from .models import Offre


class OffreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offre
        fields = '__all__'
        read_only_fields = ['transporteur']

    def validate_vehicule(self, vehicule):
        request = self.context.get('request')
        if request and hasattr(request.user, 'entreprise'):
            if vehicule.entreprise != request.user.entreprise:
                raise serializers.ValidationError(
                    "Ce véhicule n'appartient pas à votre entreprise de transport."
                )
        return vehicule