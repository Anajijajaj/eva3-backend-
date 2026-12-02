from django.db import models
from django.contrib.auth.models import User

# 1. TUTOR (Dueños de las mascotas)
class Tutor(models.Model):
    rut = models.CharField(max_length=12, unique=True)
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20)
    email = models.EmailField()

    def __str__(self):
        return f"{self.nombre} {self.apellido}"

# 2. MASCOTA
class Mascota(models.Model):
    ESPECIES = [('Perro', 'Perro'), ('Gato', 'Gato'), ('Otro', 'Otro')]
    tutor = models.ForeignKey(Tutor, on_delete=models.CASCADE, related_name='mascotas')
    nombre = models.CharField(max_length=50)
    especie = models.CharField(max_length=20, choices=ESPECIES)
    raza = models.CharField(max_length=50)
    peso_kg = models.DecimalField(max_digits=5, decimal_places=2)

    def __str__(self):
        return f"{self.nombre} ({self.especie})"

# 3. VETERINARIO
class Veterinario(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    especialidad = models.CharField(max_length=100, default="General")

    def __str__(self):
        return f"Dr(a). {self.user.username}"

# 4. CITA MÉDICA
class CitaMedica(models.Model):
    ESTADOS = [('Pendiente', 'Pendiente'), ('Confirmada', 'Confirmada'), ('Completada', 'Completada')]
    # Cambiamos CASCADE por PROTECT
    mascota = models.ForeignKey(Mascota, on_delete=models.PROTECT)
    veterinario = models.ForeignKey(Veterinario, on_delete=models.PROTECT)
    fecha_hora = models.DateTimeField()
    motivo = models.TextField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Pendiente')
    
    class Meta:
        unique_together = ('veterinario', 'fecha_hora')
        verbose_name = "Cita Médica"
        verbose_name_plural = "Citas Médicas"

    def __str__(self):
        return f"Cita: {self.mascota.nombre} - {self.fecha_hora}"

# 5. FICHA CLÍNICA
class FichaClinica(models.Model):
    cita = models.OneToOneField(CitaMedica, on_delete=models.CASCADE)
    diagnostico = models.TextField()
    tratamiento = models.TextField()
    class Meta:
        verbose_name = "Ficha Clínica"
        verbose_name_plural = "Fichas Clínicas"

    def __str__(self):
        return f"Ficha Médica de {self.cita.mascota.nombre}"

# 6. RECORDATORIO
class Recordatorio(models.Model):
    mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE)
    descripcion = models.CharField(max_length=200)
    fecha_programada = models.DateField()
    completado = models.BooleanField(default=False)

    def __str__(self):
        return f"Recordatorio: {self.descripcion} ({self.mascota.nombre})"

# 7. ESPECIALIDAD (Catálogo administrable con desactivación lógica)
class Especialidad(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, default="")
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
