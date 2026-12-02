from django.shortcuts import render, redirect
from django.contrib import messages
from django.db.models.deletion import ProtectedError
from rest_framework import viewsets, permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .models import Mascota, CitaMedica, Recordatorio, Especialidad, Tutor, Veterinario, FichaClinica
from .rbac import PetCareRBACPermission, get_user_role
from .serializers import (
    TutorSerializer,
    MascotaSerializer,
    VeterinarioSerializer,
    CitaMedicaSerializer,
    FichaClinicaSerializer,
    RecordatorioSerializer, EspecialidadSerializer,
)


def home_view(request):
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
        'servicios': servicios,
    }
    return render(request, 'index.html', context)


class TutorViewSet(viewsets.ModelViewSet):
    queryset = Tutor.objects.all().order_by('id')
    serializer_class = TutorSerializer
    permission_classes = [permissions.IsAuthenticated, PetCareRBACPermission]


class MascotaViewSet(viewsets.ModelViewSet):
    queryset = Mascota.objects.select_related('tutor').all().order_by('id')
    serializer_class = MascotaSerializer
    permission_classes = [permissions.IsAuthenticated, PetCareRBACPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        if get_user_role(self.request.user) == "Usuario":
            return qs.filter(tutor__email__iexact=self.request.user.email)
        return qs

    def perform_create(self, serializer):
        role = get_user_role(self.request.user)
        if role == "Usuario":
            tutor = Tutor.objects.filter(email__iexact=self.request.user.email).first()
            if not tutor:
                raise ValidationError({"tutor": "Tu usuario no tiene un perfil de tutor asociado por correo."})
            serializer.save(tutor=tutor)
        else:
            if not serializer.validated_data.get('tutor'):
                raise ValidationError({"tutor": "Debes seleccionar un tutor para la mascota."})
            serializer.save()

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "No se puede eliminar la mascota porque posee citas médicas registradas (integridad clínica)."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class VeterinarioViewSet(viewsets.ModelViewSet):
    queryset = Veterinario.objects.select_related('user').all().order_by('id')
    serializer_class = VeterinarioSerializer
    permission_classes = [permissions.IsAuthenticated, PetCareRBACPermission]

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response(
                {"detail": "No se puede eliminar el veterinario porque posee citas médicas asociadas."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class CitaMedicaViewSet(viewsets.ModelViewSet):
    queryset = CitaMedica.objects.select_related('mascota__tutor', 'veterinario__user').all().order_by('-fecha_hora')
    serializer_class = CitaMedicaSerializer
    permission_classes = [permissions.IsAuthenticated, PetCareRBACPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        if get_user_role(self.request.user) == "Usuario":
            return qs.filter(mascota__tutor__email__iexact=self.request.user.email)
        return qs

    def perform_create(self, serializer):
        role = get_user_role(self.request.user)
        mascota = serializer.validated_data['mascota']
        if role == "Usuario" and mascota.tutor.email.lower() != (self.request.user.email or "").lower():
            raise PermissionDenied("Solo puedes agendar citas para tus propias mascotas.")
        serializer.save(estado='Pendiente' if role == "Usuario" else serializer.validated_data.get('estado', 'Pendiente'))


class FichaClinicaViewSet(viewsets.ModelViewSet):
    queryset = FichaClinica.objects.select_related('cita__mascota', 'cita__veterinario__user').all().order_by('-id')
    serializer_class = FichaClinicaSerializer
    permission_classes = [permissions.IsAuthenticated, PetCareRBACPermission]

    def perform_create(self, serializer):
        ficha = serializer.save()
        if ficha.cita.estado != 'Completada':
            ficha.cita.estado = 'Completada'
            ficha.cita.save(update_fields=['estado'])


class RecordatorioViewSet(viewsets.ModelViewSet):
    queryset = Recordatorio.objects.select_related('mascota__tutor').all().order_by('fecha_programada')
    serializer_class = RecordatorioSerializer
    permission_classes = [permissions.IsAuthenticated, PetCareRBACPermission]

    def get_queryset(self):
        qs = super().get_queryset()
        if get_user_role(self.request.user) == "Usuario":
            return qs.filter(mascota__tutor__email__iexact=self.request.user.email)
        return qs


def agendar_cita(request):
    veterinarios = Veterinario.objects.all()
    if request.method == 'POST':
        rut = request.POST.get('rut')
        tutor, _ = Tutor.objects.get_or_create(
            rut=rut,
            defaults={
                'nombre': request.POST.get('nombre_tutor'),
                'apellido': request.POST.get('apellido'),
                'telefono': request.POST.get('telefono'),
                'email': request.POST.get('email'),
            },
        )
        mascota = Mascota.objects.create(
            tutor=tutor,
            nombre=request.POST.get('nombre_mascota'),
            especie=request.POST.get('especie'),
            raza=request.POST.get('raza'),
            peso_kg=request.POST.get('peso'),
        )
        veterinario = Veterinario.objects.get(id=request.POST.get('veterinario'))
        CitaMedica.objects.create(
            mascota=mascota,
            veterinario=veterinario,
            fecha_hora=request.POST.get('fecha_hora'),
            motivo=request.POST.get('motivo'),
        )
        messages.success(request, '🐾 ¡Cita agendada con éxito! Te esperamos en la clínica.')
        return redirect('home')
    return render(request, 'agendar.html', {'veterinarios': veterinarios})


class EspecialidadViewSet(viewsets.ModelViewSet):
    queryset = Especialidad.objects.all().order_by("nombre")
    serializer_class = EspecialidadSerializer
    permission_classes = [PetCareRBACPermission]

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.activa = False
        obj.save(update_fields=["activa"])
        return Response({"detail": f"Especialidad '{obj.nombre}' desactivada.", "id": obj.id, "activa": False})
