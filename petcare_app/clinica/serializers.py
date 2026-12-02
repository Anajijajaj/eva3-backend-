from django.utils import timezone
from rest_framework import serializers
from .models import Tutor, Mascota, Veterinario, CitaMedica, FichaClinica, Recordatorio, Especialidad
from .rbac import get_user_role


class TutorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tutor
        fields = '__all__'

    def validate_rut(self, value):
        if len(value.strip()) < 8:
            raise serializers.ValidationError("El RUT ingresado no es válido.")
        return value


class MascotaSerializer(serializers.ModelSerializer):
    tutor_nombre = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Mascota
        fields = ['id', 'tutor', 'tutor_nombre', 'nombre', 'especie', 'raza', 'peso_kg']
        extra_kwargs = {'tutor': {'required': False}}

    def get_tutor_nombre(self, obj):
        return f"{obj.tutor.nombre} {obj.tutor.apellido}" if obj.tutor_id else ""

    def validate_peso_kg(self, value):
        if value <= 0:
            raise serializers.ValidationError("El peso de la mascota debe ser mayor a 0 kg.")
        return value


class VeterinarioSerializer(serializers.ModelSerializer):
    nombre_completo = serializers.SerializerMethodField(read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Veterinario
        fields = ['id', 'user', 'username', 'nombre_completo', 'especialidad']

    def get_nombre_completo(self, obj):
        full = obj.user.get_full_name().strip()
        return full if full else obj.user.username


class CitaMedicaSerializer(serializers.ModelSerializer):
    mascota_nombre = serializers.CharField(source='mascota.nombre', read_only=True)
    mascota_especie = serializers.CharField(source='mascota.especie', read_only=True)
    mascota_peso = serializers.DecimalField(source='mascota.peso_kg', max_digits=5, decimal_places=2, read_only=True)
    tutor_nombre = serializers.SerializerMethodField(read_only=True)
    veterinario_nombre = serializers.SerializerMethodField(read_only=True)
    veterinario_especialidad = serializers.CharField(source='veterinario.especialidad', read_only=True)
    tiene_ficha = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CitaMedica
        fields = [
            'id', 'mascota', 'mascota_nombre', 'mascota_especie', 'mascota_peso',
            'tutor_nombre', 'veterinario', 'veterinario_nombre', 'veterinario_especialidad',
            'fecha_hora', 'motivo', 'estado', 'tiene_ficha'
        ]

    def get_tutor_nombre(self, obj):
        t = obj.mascota.tutor
        return f"{t.nombre} {t.apellido}"

    def get_veterinario_nombre(self, obj):
        full = obj.veterinario.user.get_full_name().strip()
        return full if full else obj.veterinario.user.username

    def get_tiene_ficha(self, obj):
        return hasattr(obj, 'fichaclinica')

    def validate_fecha_hora(self, value):
        if self.instance is None:
            now = timezone.now() if timezone.is_aware(value) else timezone.now().replace(tzinfo=None)
            if value < now:
                raise serializers.ValidationError("No se pueden agendar citas en una fecha u hora pasada.")
        return value

    def validate(self, attrs):
        if self.instance is not None and self.instance.estado == 'Completada':
            request = self.context.get('request')
            role = get_user_role(request.user) if request else ""
            if role != 'Admin':
                raise serializers.ValidationError("Una cita ya completada no puede modificarse (integridad clínica).")
        return attrs


class FichaClinicaSerializer(serializers.ModelSerializer):
    mascota_nombre = serializers.CharField(source='cita.mascota.nombre', read_only=True)
    veterinario_nombre = serializers.SerializerMethodField(read_only=True)
    fecha_cita = serializers.DateTimeField(source='cita.fecha_hora', read_only=True)

    class Meta:
        model = FichaClinica
        fields = ['id', 'cita', 'mascota_nombre', 'veterinario_nombre', 'fecha_cita', 'diagnostico', 'tratamiento']

    def get_veterinario_nombre(self, obj):
        full = obj.cita.veterinario.user.get_full_name().strip()
        return full if full else obj.cita.veterinario.user.username


class RecordatorioSerializer(serializers.ModelSerializer):
    mascota_nombre = serializers.CharField(source='mascota.nombre', read_only=True)
    tutor_nombre = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Recordatorio
        fields = ['id', 'mascota', 'mascota_nombre', 'tutor_nombre', 'descripcion', 'fecha_programada', 'completado']

    def get_tutor_nombre(self, obj):
        t = obj.mascota.tutor
        return f"{t.nombre} {t.apellido}"


class EspecialidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Especialidad
        fields = ["id", "nombre", "descripcion", "activa"]
