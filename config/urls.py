"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
1. Add an import:  from my_app import views
2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
1. Add an import:  from other_app.views import Home
2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
1. Import the include() function: from django.urls import include, path
2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import include, path
from config.admin import admin_site
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from ExpeditionApp.api_view import ExpeditionViewSet
from VehiculeApp.api_view import VehiculeViewSet

from EntrepriseApp.api_view import EntrepriseViewSet
from OffreApp.api_view import OffreViewSet

router = DefaultRouter()
router.register('entreprises', EntrepriseViewSet)
router.register('offres', OffreViewSet, basename='offre')
router.register('expeditions', ExpeditionViewSet)
router.register('vehicules', VehiculeViewSet)

urlpatterns = [
    path('admin/', admin_site.urls),
    path('expedition/', include('ExpeditionApp.urls')),
    path('entreprises/', include('EntrepriseApp.urls')),
    path('offres/', include('OffreApp.urls')),
    path('api/', include(router.urls)),
    path('api/auth/token/', obtain_auth_token, name='api-token'),
    path('api/auth/jwt/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/jwt/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('vehicules/', include('VehiculeApp.urls')),
]
