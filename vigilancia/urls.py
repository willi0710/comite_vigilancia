# vigilancia/urls.py
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

app_name = 'vigilancia'

urlpatterns = [
    path('', views.index, name='index'),
    path('estaciones/', views.lista_estaciones, name='lista_estaciones'),
    path('estacion/<int:estacion_id>/', views.estacion, name='estacion'),
    path('cargar_excel/', views.cargar_excel, name='cargar_excel'),
    path('eliminar_semana/', views.eliminar_semana, name='eliminar_semana'),
    path('cuadrante-interactivo/', views.cuadrante_dinamico, name='cuadrante_dinamico'),
    path('ajax/cargar-cuadrantes/', views.cargar_cuadrantes, name='cargar_cuadrantes'),
    path('ajax/cargar-datos-cuadrante/', views.cargar_datos_cuadrante, name='cargar_datos_cuadrante'),
    path('ajax/cargar-semanas-cuadrante/', views.cargar_semanas_cuadrante, name='cargar_semanas_cuadrante'),
    path('ajax/cargar-semanas-estacion/', views.cargar_semanas_cuadrante, name='cargar_semanas_por_estacion'),
    path('metropolitana/', views.metropolitana, name='metropolitana'),

    # Login / Logout
    path('login/', auth_views.LoginView.as_view(template_name='vigilancia/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Registro de analista
    path('registrar/', views.registrar_analista, name='registrar'),
    
    

]
