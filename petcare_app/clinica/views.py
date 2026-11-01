from django.shortcuts import render, redirect
from django.contrib import messages
from rest_framework import viewsets, permissions
from .models import Mascota, CitaMedica, Recordatorio, Tutor, Veterinario
from .serializers import TutorSerializer, MascotaSerializer, CitaMedicaSerializer

# 1. Vista de la página principal (HTML)
def home_view(request):
    # Definimos unos servicios ficticios para darle más vida al frontend
    servicios = [
        {'icono': '🩺', 'titulo': 'Consulta General', 'desc': 'Revisión completa de tu mascota.'},
        {'icono': '💉', 'titulo': 'Vacunación', 'desc': 'Mantén su calendario al día.'},
        {'icono': '✂️', 'titulo': 'Peluquería', 'desc': 'Baño y corte estético.'},
        {'icono': '🦷', 'titulo': 'Odontología', 'desc': 'Limpieza y cuidado dental.'},
    ]

    context = {
        'total_mascotas': Mascota.objects.count(),
        'total_citas': CitaMedica.objects.count(),
        'recordatorios': Recordatorio.objects.filter(completado=False).order_by('fecha_programada')[:5],
        'servicios': servicios, # Añadimos los servicios al contexto
    }
    return render(request, 'index.html', context)

# 2. Vistas de la API REST
class TutorViewSet(viewsets.ModelViewSet):
    queryset = Tutor.objects.all()
    serializer_class = TutorSerializer
    permission_classes = [permissions.IsAuthenticated]

class MascotaViewSet(viewsets.ModelViewSet):
    queryset = Mascota.objects.all()
    serializer_class = MascotaSerializer
    permission_classes = [permissions.IsAuthenticated]

class CitaMedicaViewSet(viewsets.ModelViewSet):
    queryset = CitaMedica.objects.all()
    serializer_class = CitaMedicaSerializer
    permission_classes = [permissions.IsAuthenticated]


# NUEVA FUNCIÓN PARA EL PÚBLICO
def agendar_cita(request):
    veterinarios = Veterinario.objects.all()
    
    if request.method == 'POST':
        # 1. Capturar datos del Tutor
        rut = request.POST.get('rut')
        tutor, created = Tutor.objects.get_or_create(
            rut=rut,
            defaults={
                'nombre': request.POST.get('nombre_tutor'),
                'apellido': request.POST.get('apellido'),
                'telefono': request.POST.get('telefono'),
                'email': request.POST.get('email')
            }
        )
        
        # 2. Crear Mascota asociada al Tutor
        mascota = Mascota.objects.create(
            tutor=tutor,
            nombre=request.POST.get('nombre_mascota'),
            especie=request.POST.get('especie'),
            raza=request.POST.get('raza'),
            peso_kg=request.POST.get('peso')
        )
        
        # 3. Crear Cita Médica
        vet_id = request.POST.get('veterinario')
        veterinario = Veterinario.objects.get(id=vet_id)
        
        CitaMedica.objects.create(
            mascota=mascota,
            veterinario=veterinario,
            fecha_hora=request.POST.get('fecha_hora'),
            motivo=request.POST.get('motivo')
        )
        
        # Enviar mensaje de éxito y volver al inicio
        messages.success(request, '🐾 ¡Cita agendada con éxito! Te esperamos en la clínica.')
        return redirect('home')

    return render(request, 'agendar.html', {'veterinarios': veterinarios})