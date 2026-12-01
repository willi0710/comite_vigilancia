from django.contrib import admin
from .models import Estacion, Cuadrante, Delito, AnalistaCIEPS

admin.site.register(Estacion)
admin.site.register(Cuadrante)
admin.site.register(Delito)
admin.site.register(AnalistaCIEPS)