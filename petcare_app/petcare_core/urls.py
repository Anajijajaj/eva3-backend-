from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from clinica.auth_api import registro_usuario, perfil_usuario, rbac_info, listar_usuarios, detalle_usuario
from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from clinica.views import (
    home_view,
    agendar_cita,
    TutorViewSet,
    MascotaViewSet,
    VeterinarioViewSet,
    CitaMedicaViewSet,
    FichaClinicaViewSet,
    RecordatorioViewSet,
    EspecialidadViewSet,
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

# Configuración del Router para la API (6 entidades con CRUD completo)
router = DefaultRouter()
router.register(r'tutores', TutorViewSet)
router.register(r'mascotas', MascotaViewSet)
router.register(r'veterinarios', VeterinarioViewSet)
router.register(r'citas', CitaMedicaViewSet)
router.register(r'fichas', FichaClinicaViewSet)
router.register(r'recordatorios', RecordatorioViewSet)
router.register(r'especialidades', EspecialidadViewSet)

urlpatterns = [
    path("api/auth/registro/", registro_usuario),
    path("api/auth/perfil/", perfil_usuario),
    path("api/auth/rbac/", rbac_info),
    path("api/auth/usuarios/", listar_usuarios),
    path("api/auth/usuarios/<int:user_id>/", detalle_usuario),
    path('api/token/', csrf_exempt(TokenObtainPairView.as_view()), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    path("", lambda r: JsonResponse({"service": "PetCare API Backend", "status": "online"})),
    path('agendar/', agendar_cita, name='agendar'),
    
    # Rutas de la API
    path('api/', include(router.urls)),
]