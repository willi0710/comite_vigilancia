from django.db import models
from django.contrib.auth.models import AbstractUser
class Estacion(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.TextField()

    def __str__(self):
        return self.nombre

class Cuadrante(models.Model):
    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=50)
    estacion = models.ForeignKey(
        Estacion,
        on_delete=models.CASCADE,
        related_name='cuadrantes',
    )

    def __str__(self):
        return f"{self.nombre} - {self.estacion.nombre}"


TIPO_DELITO_CHOICES = [
    ('homicidio', 'Homicidio'),
    ('lesiones', 'Lesiones personales'),
    ('hurto_personas', 'Hurto a Personas'),
    ('hurto_automotores', 'Hurto de Automotores'),
    ('hurto_motocicletas', 'Hurto de Motocicletas'),
    ('hurto_residencias', 'Hurto a Residencias'),
    ('hurto_comercio', 'Hurto a Comercio'),
]

class Delito(models.Model):
    tipo = models.CharField(max_length=30, choices=TIPO_DELITO_CHOICES)
    fecha = models.DateField()  # Ej: 01-07-2023 para representar el año
    cuadrante = models.ForeignKey(Cuadrante, on_delete=models.CASCADE, related_name='delitos')
    descripcion = models.TextField(blank=True)
    semana = models.PositiveIntegerField(null=True, blank=True)
    cantidad = models.PositiveIntegerField(default=1)  # 👈 NUEVO campo
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
            fields=['cuadrante', 'tipo', 'fecha', 'semana'],
            name='delito_unico_por_cuadrante_tipo_fecha_semana',
        ),
    ]
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.fecha.year} - {self.cantidad}"

class AnalistaCIEPS(AbstractUser):
    nombre = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=150)
    cedula = models.CharField(max_length=20, unique=True)
    correo_institucional = models.EmailField(unique=True)
    telefono = models.CharField(max_length=15)
    
    USERNAME_FIELD = 'correo_institucional'
    REQUIRED_FIELDS = ['nombre', 'apellidos', 'cedula', 'telefono', 'username']

    def __str__(self):
        return f"{self.nombre} {self.apellidos}"
