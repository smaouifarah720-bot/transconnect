from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from config.permissions import IsTransporteur, IsOwnerEntrepriseOrAdmin
from .models import Offre
from .serializers import OffreSerializer


class OffreViewSet(viewsets.ModelViewSet):
    serializer_class = OffreSerializer
    owner_field = 'transporteur'

    def get_queryset(self):
        user = self.request.user
        queryset = Offre.objects.all().order_by('-created_at')

        if user.role == 'administrateur':
            return queryset
        if user.role == 'transporteur':
            return queryset.filter(transporteur=user.entreprise)
        if user.role == 'chargeur':
            return queryset.filter(expedition__entreprise=user.entreprise)
        return queryset.none()

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(transporteur=self.request.user.entreprise)