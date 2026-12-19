from django.shortcuts import get_object_or_404, render
from django.views.generic import ListView
from django.views.generic import DetailView
from django.views.generic import DeleteView
from django.views.generic import CreateView
from django.views.generic import UpdateView
from EntrepriseApp.models import Utilisateur
from .forms import ExpeditionForm
from django.urls import reverse_lazy
from .models import Expedition


# Create your views here.
def home(request):
    return render(request, "expedition/home.html")
def welcome(request , name):
    return render(request, "expedition/welcome.html", {"name": name})

def listExpedition(request):
    liste= Expedition.objects.filter(statut="publiee").order_by('date_souhaitee')
    return render(request, 'expedition/list.html',{"list":liste})
def detailExpedition(request, pk):
    expedition = get_object_or_404(Expedition, pk=pk)
    return render(request, 'expedition/detail.html',{"expedition":expedition})


class ListExpedition(ListView):
    model=Expedition
    template_name='expedition/list.html'
    context_object_name='list'

class DetailExpedition(DetailView):
    model=Expedition
    template_name='expedition/detail.html'
    context_object_name='expedition'
class DeleteExpedition(DeleteView):
    model=Expedition
    template_name='expedition/delete.html'
    success_url = reverse_lazy('listclass')
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not isinstance(user, Utilisateur) or not user.is_active:
            return queryset.none()
        if user.is_superuser or user.role == "admin":
            return queryset
        if user.role != "c":
            return queryset.none()
        return queryset.filter(entreprise__gerant=user, entreprise__type_entreprise="c")


class CreateExpedition(CreateView):
    model=Expedition
    template_name='expedition/forms.html'
    #fields="__all__"
    form_class = ExpeditionForm
    success_url=reverse_lazy('listclass')

class UpdateExpedition(UpdateView):
    model=Expedition
    template_name='expedition/forms.html'
    form_class = ExpeditionForm
    success_url=reverse_lazy('listclass')
