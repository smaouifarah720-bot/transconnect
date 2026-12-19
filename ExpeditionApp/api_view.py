from rest_framework.decorators import action
from rest_framework.response import Response
from OffreApp.serializers import OffreSerializer
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from config.permissions import IsChargeur, IsOwnerEntrepriseOrAdmin
from .models import Expedition
from .serializers import ExpeditionSerializer


class ExpeditionViewSet(viewsets.ModelViewSet):
    queryset = Expedition.objects.all()
    serializer_class = ExpeditionSerializer
    owner_field = 'entreprise'

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsChargeur()]
        if self.action in ['update', 'partial_update', 'destroy', 'offres']:
            return [IsAuthenticated(), IsOwnerEntrepriseOrAdmin()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(entreprise=self.request.user.entreprise)
    @action(detail=True, methods=["get"])
    def offres(self, request, pk=None):
        offres = self.get_object().offres.select_related("vehicule").order_by("prix", "delai_jours")
        return Response(OffreSerializer(offres, many=True).data)
