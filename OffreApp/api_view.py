from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from config.permissions import IsTransporteur, IsOwnerEntrepriseOrAdmin
from .models import offre as Offre
from .serializers import OffreSerializer


class OffreViewSet(viewsets.ModelViewSet):
    serializer_class = OffreSerializer
    owner_field = 'entreprise'

    def get_queryset(self):
        user = self.request.user
        queryset = Offre.objects.all().order_by('-created_at')

        if user.role == 'admin':
            return queryset
        if not hasattr(user, 'entreprise'):
            return queryset.none()
        if user.role == 't':
            return queryset.filter(entreprise=user.entreprise)
        if user.role == 'c':
            return queryset.filter(expedition__entreprise=user.entreprise)
        return queryset.none()

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsTransporteur()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(entreprise=self.request.user.entreprise)
