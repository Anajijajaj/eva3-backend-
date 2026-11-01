from django.contrib import admin
from .models import Tutor, Mascota, Veterinario, CitaMedica, FichaClinica, Recordatorio

# Personalización del panel para que se vea más ordenado
@admin.register(Tutor)
class TutorAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'apellido', 'rut', 'telefono')
    search_fields = ('rut', 'nombre', 'apellido')

@admin.register(Mascota)
class MascotaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'especie', 'raza', 'tutor', 'peso_kg')
    list_filter = ('especie',)
    search_fields = ('nombre',)

@admin.register(CitaMedica)
class CitaMedicaAdmin(admin.ModelAdmin):
    list_display = ('mascota', 'veterinario', 'fecha_hora', 'estado')
    list_filter = ('estado', 'fecha_hora')

# Registros simples
admin.site.register(Veterinario)
admin.site.register(FichaClinica)
admin.site.register(Recordatorio)
admin.site.site_header = "🐾 Panel de Administración PetCare"
admin.site.site_title = "PetCare Admin"
admin.site.index_title = "Gestión de la Clínica Veterinaria"