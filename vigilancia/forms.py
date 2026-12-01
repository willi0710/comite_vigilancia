from django import forms
from .models import AnalistaCIEPS
from django.contrib.auth.forms import UserCreationForm

class RegistroAnalistaForm(UserCreationForm):
    class Meta:
        model = AnalistaCIEPS
        fields = ['nombre', 'apellidos', 'cedula', 'correo_institucional', 'telefono', 'password1', 'password2']
