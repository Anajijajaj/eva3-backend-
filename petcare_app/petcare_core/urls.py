from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from clinica.views import home_view, TutorViewSet, MascotaViewSet, CitaMedicaViewSet, agendar_cita

# Configuración del Router para la API
router = DefaultRouter()
router.register(r'tutores', TutorViewSet)
router.register(r'mascotas', MascotaViewSet)
router.register(r'citas', CitaMedicaViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('agendar/', agendar_cita, name='agendar'),
    
    # Rutas de la API
    path('api/', include(router.urls)),
]