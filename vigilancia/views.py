# --- Librerías estándar ---
import random
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation

# --- Librerías de terceros ---
import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Sum
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.core.mail import send_mail
from django.conf import settings

# --- Módulos locales ---
from .models import Delito, Estacion, Cuadrante, TIPO_DELITO_CHOICES
from .forms import RegistroAnalistaForm


def index(request):
    estaciones = Estacion.objects.all()
    return render(request, 'vigilancia/index.html', {
        'estaciones': estaciones,
    })
@login_required
def cargar_excel(request):
    semanas_disponibles = (
        Delito.objects.values_list('semana', flat=True)
        .distinct()
        .order_by('semana')
    )
    estaciones_disponibles = Estacion.objects.filter(
        cuadrantes__delitos__isnull=False
    ).distinct()

    contexto = {
        'semanas': semanas_disponibles,
        'estaciones': estaciones_disponibles,
    }

    if request.method != 'POST' or not request.FILES.get('archivo'):
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    archivo = request.FILES['archivo']
    semana = request.POST.get('semana')

    if not semana or not semana.isdigit() or not (1 <= int(semana) <= 52):
        messages.error(request, "Número de semana inválido.")
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    semana = int(semana)

    mapeo_tipos = {
        'Homicidio': 'homicidio',
        'Lesiones': 'lesiones',
        'Personas': 'hurto_personas',
        'Automotores': 'hurto_automotores',
        'Motocicletas': 'hurto_motocicletas',
        'Residencias': 'hurto_residencias',
        'Comercio': 'hurto_comercio',
    }
    columnas_requeridas = {'ESTACION', 'CUADRANTE', 'CODIGO_CUADRANTE'}

    try:
        df = pd.read_excel(archivo, dtype={'CODIGO_CUADRANTE': 'string'})
    except Exception as error:
        messages.error(request, f"Error leyendo el archivo: {error}")
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    faltantes = columnas_requeridas - set(df.columns)
    if faltantes:
        messages.error(request, f"Faltan columnas: {', '.join(sorted(faltantes))}.")
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    codigos = df['CODIGO_CUADRANTE'].str.strip()

    if codigos.isna().any() or codigos.eq('').any():
        messages.error(request, "El Excel contiene códigos de cuadrante vacíos.")
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    if codigos.str.len().gt(50).any():
        messages.error(request, "Hay códigos de cuadrante de más de 50 caracteres.")
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    duplicados = codigos[codigos.duplicated()].unique()
    if len(duplicados):
        messages.error(request, f"Códigos repetidos: {', '.join(duplicados)}.")
        return render(request, 'vigilancia/cargar_excel.html', contexto)

    df['CODIGO_CUADRANTE'] = codigos

    hubo_errores = False
    
    for numero_fila, (_, fila) in enumerate(df.iterrows(), start=2):
        for columna in df.columns:
            if columna in columnas_requeridas:
                continue

            cantidad = fila[columna]
            if pd.isna(cantidad):
                continue

            try:
                numero = Decimal(str(cantidad).strip())
            except InvalidOperation:
                numero = Decimal('NaN')

            if (
                not numero.is_finite()
                or numero < 0
                or numero != numero.to_integral_value()
            ):
                messages.error(
                    request,
                    f"Fila {numero_fila}, columna «{columna}»: "
                    f"«{cantidad}» no es un número entero mayor o igual a cero.",
                )
                return render(request, 'vigilancia/cargar_excel.html', contexto)
        
    for _, fila in df.iterrows():
        estacion_nombre = str(fila['ESTACION']).strip()
        cuadrante_nombre = str(fila['CUADRANTE']).strip()

        estacion, _ = Estacion.objects.get_or_create(nombre=estacion_nombre)
        cuadrante, _ = Cuadrante.objects.update_or_create(
            codigo=fila['CODIGO_CUADRANTE'],
            defaults={
                'nombre': cuadrante_nombre,
                'estacion': estacion,
            },
        )

        for columna in df.columns:
            if columna in columnas_requeridas:
                continue

            try:
                tipo_excel, anio = columna.rsplit(' ', 1)
                cantidad = fila[columna]

                if pd.isna(cantidad):
                    continue

                tipo_excel = tipo_excel.strip().lower()
                tipo = next(
                    (
                        valor
                        for nombre, valor in mapeo_tipos.items()
                        if nombre.lower() in tipo_excel
                    ),
                    None,
                )

                if tipo is None:
                    hubo_errores = True
                    messages.warning(
                        request,
                        f"Tipo de delito no reconocido en la columna '{columna}'.",
                    )
                    continue

                Delito.objects.update_or_create(
                    tipo=tipo,
                    fecha=date(int(anio), 7, 1),
                    cuadrante=cuadrante,
                    semana=semana,
                    defaults={
                        'descripcion': 'Cargado desde Excel',
                        'cantidad': int(cantidad),
                    },
                )
            except Exception as error:
                hubo_errores = True
                messages.error(
                    request,
                    f"Error procesando la columna '{columna}': {error}",
                )

    if hubo_errores:
        messages.warning(request, "La carga terminó con incidencias. Revisa los avisos.")
    else:
        messages.success(request, "Archivo procesado y delitos cargados correctamente.")

    return redirect('vigilancia:cargar_excel')

    semanas_disponibles = Delito.objects.values_list('semana', flat=True).distinct().order_by('semana')
    estaciones_disponibles = Estacion.objects.filter(cuadrantes__delitos__isnull=False).distinct()

    if request.method == 'POST' and request.FILES.get('archivo'):
        excel_file = request.FILES['archivo']
        semana = request.POST.get('semana')

        if not semana or not semana.isdigit() or not (1 <= int(semana) <= 52):
            messages.error(request, "Número de semana inválido.")
            return render(request, 'vigilancia/cargar_excel.html', {
                'semanas': semanas_disponibles,
                'estaciones': estaciones_disponibles
            })

        semana = int(semana)

        # ✅ Mapeo actualizado según tu especificación
        MAPEO_TIPOS = {
            'Homicidio': 'homicidio',
            'Lesiones': 'lesiones',
            'Personas': 'hurto_personas',
            'Automotores': 'hurto_automotores',
            'Motocicletas': 'hurto_motocicletas',
            'Residencias': 'hurto_residencias',
            'Comercio': 'hurto_comercio',
        }

        TIPOS_VALIDOS = ', '.join(MAPEO_TIPOS.keys())

        try:
            df = pd.read_excel(excel_file)
        except Exception as e:
            messages.error(request, f"Error leyendo el archivo: {e}")
            return render(request, 'vigilancia/cargar_excel.html', {
                'semanas': semanas_disponibles,
                'estaciones': estaciones_disponibles
            })

        
        for _, row in df.iterrows():
            estacion_nombre = str(row['ESTACION']).strip()
            cuadrante_nombre = str(row['CUADRANTE']).strip()

            # Crear estación y cuadrante si no existen
            estacion, _ = Estacion.objects.get_or_create(nombre=estacion_nombre)
            cuadrante, _ = Cuadrante.objects.get_or_create(nombre=cuadrante_nombre, estacion=estacion)

            for col in df.columns:
                if col in ['ESTACION', 'CUADRANTE']:
                    continue

                try:
                    tipo_raw, anio = col.rsplit(' ', 1)
                    tipo_raw = tipo_raw.strip()
                    cantidad = row[col]

                    if pd.isna(cantidad) or int(cantidad) == 0:
                        continue

                    tipo_match = next((v for k, v in MAPEO_TIPOS.items() if k.lower() in tipo_raw.lower()), None)
                    if not tipo_match:
                        messages.warning(request, f"Tipo de delito no reconocido: '{tipo_raw}'. Debe coincidir con: {TIPOS_VALIDOS}")
                        continue

                    Delito.objects.create(
                        tipo=tipo_match,
                        fecha=date(int(anio), 7, 1),
                        cuadrante=cuadrante,
                        descripcion='Cargado desde Excel',
                        cantidad=int(cantidad),
                        semana=semana
                    )
                except Exception as e:
                    messages.error(request, f"Error procesando columna '{col}': {e}")

        messages.success(request, "Archivo procesado y delitos cargados correctamente.")
        return redirect('vigilancia:cargar_excel')

    return render(request, 'vigilancia/cargar_excel.html', {
        'semanas': semanas_disponibles,
        'estaciones': estaciones_disponibles
    })
    
def estacion(request, estacion_id):
    estacion = get_object_or_404(Estacion, id=estacion_id)
    semana = request.GET.get('semana')

    delitos_estacion = Delito.objects.filter(cuadrante__estacion=estacion)
    delitos_periodo = Delito.objects.all()

    if semana:
        delitos_periodo = delitos_periodo.filter(semana=semana)

    anios = list(
        delitos_periodo.order_by('-fecha__year')
        .values_list('fecha__year', flat=True)
        .distinct()[:2]
    )
    anio_actual = anios[0] if anios else None
    anio_anterior = anios[1] if len(anios) == 2 else None

    delitos = delitos_estacion.filter(fecha__year__in=anios)
    if semana:
        delitos = delitos.filter(semana=semana)

    resumen = defaultdict(lambda: defaultdict(int))
    for delito in delitos:
        tipo = delito.tipo.strip().lower()
        resumen[tipo][delito.fecha.year] += delito.cantidad

    tabla = []
    if anio_actual is not None:
        for tipo_codigo, tipo_legible in TIPO_DELITO_CHOICES:
            conteo = resumen[tipo_codigo.strip().lower()]
            valor_actual = conteo[anio_actual]
            valor_anterior = None
            variacion = None
            porcentaje = None

            if anio_anterior is not None:
                valor_anterior = conteo[anio_anterior]
                variacion = valor_actual - valor_anterior

                if valor_anterior > 0:
                    porcentaje = variacion / valor_anterior * 100
                else:
                    porcentaje = None

            tabla.append({
                'tipo': tipo_legible,
                'valor_anterior': valor_anterior,
                'valor_actual': valor_actual,
                'variacion': variacion,
                'porcentaje': porcentaje,
            })

    semanas_disponibles = (
        delitos_estacion.values_list('semana', flat=True)
        .distinct()
        .order_by('semana')
    )

    return render(request, 'vigilancia/estacion.html', {
        'estacion': estacion,
        'tabla': tabla,
        'semanas': semanas_disponibles,
        'semana_seleccionada': semana,
        'anio_anterior': anio_anterior,
        'anio_actual': anio_actual,
    })

def cuadrante_dinamico(request):
    estaciones = Estacion.objects.all()
    return render(request, 'vigilancia/cuadrante_dinamico.html', {'estaciones': estaciones})

def cargar_cuadrantes(request):
    estacion_id = request.GET.get('estacion_id')
    cuadrantes = Cuadrante.objects.filter(estacion_id=estacion_id).values('id', 'nombre', 'codigo')
    return JsonResponse(list(cuadrantes), safe=False)

def cargar_datos_cuadrante(request):
    cuadrante_id = request.GET.get('cuadrante_id')
    semana = request.GET.get('semana')
    cuadrante = get_object_or_404(Cuadrante, id=cuadrante_id)

    delitos_periodo = Delito.objects.all()
    if semana:
        delitos_periodo = delitos_periodo.filter(semana=semana)

    anios = list(
        delitos_periodo.order_by('-fecha__year')
        .values_list('fecha__year', flat=True)
        .distinct()[:2]
    )
    anio_actual = anios[0] if anios else None
    anio_anterior = anios[1] if len(anios) == 2 else None

    delitos_agrupados = (
        delitos_periodo.filter(cuadrante=cuadrante, fecha__year__in=anios)
        .values('tipo', 'fecha__year')
        .annotate(total=Sum('cantidad'))
    )
    totales = {
        (fila['tipo'], fila['fecha__year']): fila['total']
        for fila in delitos_agrupados
    }

    tabla = []
    if anio_actual is not None:
        for tipo_codigo, tipo_nombre in TIPO_DELITO_CHOICES:
            valor_actual = totales.get((tipo_codigo, anio_actual), 0)
            valor_anterior = None
            variacion = None
            porcentaje = None

            if anio_anterior is not None:
                valor_anterior = totales.get((tipo_codigo, anio_anterior), 0)
                variacion = valor_actual - valor_anterior
                if valor_anterior:
                    porcentaje = round(variacion / valor_anterior * 100, 2)
                else:
                    porcentaje = None

            tabla.append({
                'tipo': tipo_nombre,
                'valor_anterior': valor_anterior,
                'valor_actual': valor_actual,
                'variacion': variacion,
                'porcentaje': porcentaje,
            })

    return JsonResponse({
        'anio_anterior': anio_anterior,
        'anio_actual': anio_actual,
        'tabla': tabla,
    })

def cargar_semanas_cuadrante(request):
    cuadrante_id = request.GET.get('cuadrante_id')

    semanas = (
        Delito.objects
        .filter(cuadrante_id=cuadrante_id)
        .exclude(semana__isnull=True)
        .values_list('semana', flat=True)
        .distinct()
        .order_by('semana')
    )

    return JsonResponse(list(semanas), safe=False)

def cargar_semanas_por_estacion(request):
    estacion_id = request.GET.get("estacion_id")
    semanas = (
        Delito.objects
        .filter(cuadrante__estacion_id=estacion_id)
        .exclude(semana__isnull=True)
        .values_list('semana', flat=True)
        .distinct()
        .order_by('semana')
    )
    return JsonResponse(list(semanas), safe=False)

def metropolitana(request):
    semana = request.GET.get('semana')
    delitos = Delito.objects.all()

    if semana:
        delitos = delitos.filter(semana=semana)

    tipos_delito = dict(Delito._meta.get_field('tipo').choices)
    tabla = defaultdict(lambda: defaultdict(int))
    anios_disponibles = set()

    for delito in delitos:
        anio = delito.fecha.year
        tipo = tipos_delito.get(delito.tipo, delito.tipo)
        tabla[tipo][anio] += delito.cantidad
        anios_disponibles.add(anio)

    anios = sorted(anios_disponibles)[-2:]
    anio_actual = anios[-1] if anios else None
    anio_anterior = anios[0] if len(anios) == 2 else None

    resultado = []
    for tipo, conteo in tabla.items():
        valor_actual = conteo.get(anio_actual, 0)
        valor_anterior = None
        variacion = None
        porcentaje = None

        if anio_anterior is not None:
            valor_anterior = conteo.get(anio_anterior, 0)
            variacion = valor_actual - valor_anterior

            if valor_anterior:
                porcentaje = variacion / valor_anterior * 100
            else:
                porcentaje = None

        resultado.append({
            'tipo': tipo,
            'valor_anterior': valor_anterior,
            'valor_actual': valor_actual,
            'variacion': variacion,
            'porcentaje': porcentaje,
        })

    semanas = (
        Delito.objects.values_list('semana', flat=True)
        .distinct()
        .order_by('semana')
    )

    context = {
        'tabla': resultado,
        'semana_seleccionada': semana,
        'semanas': semanas,
        'anio_anterior': anio_anterior,
        'anio_actual': anio_actual,
    }
    return render(request, 'vigilancia/metropolitana.html', context)

@require_POST
def eliminar_semana(request):
    semana = request.POST.get('semana')

    if not semana or not semana.isdigit():
        messages.error(request, "Número de semana inválido.")
        return redirect('vigilancia:cargar_excel')

    semana = int(semana)
    delitos_a_eliminar = Delito.objects.filter(semana=semana)
    cantidad = delitos_a_eliminar.count()
    delitos_a_eliminar.delete()

    messages.success(request, f"Se eliminaron {cantidad} delitos registrados en la semana {semana}.")
    return redirect('vigilancia:cargar_excel')

def lista_estaciones(request):
    estaciones = Estacion.objects.all()
    return render(request, 'vigilancia/lista_estaciones.html', {'estaciones': estaciones})

def registrar_analista(request):
    if request.method == 'POST':
        form = RegistroAnalistaForm(request.POST)
        if form.is_valid():
            user = form.save(commit=True)  # Guarda y activa al usuario
            messages.success(request, 'Usuario registrado correctamente. Ya puedes iniciar sesión.')
            return redirect('vigilancia:login')
    else:
        form = RegistroAnalistaForm()
    return render(request, 'vigilancia/registrar.html', {'form': form})