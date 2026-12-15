from contextlib import ExitStack
from unittest.mock import patch

import pandas as pd
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.contrib.auth import get_user_model

from .models import Cuadrante, Delito, Estacion
from .views import cargar_excel


class CargaExcelTest(TestCase):
    def test_revierte_toda_la_carga_si_falla_despues_de_guardar(self):
        datos = pd.DataFrame([
            {
                "ESTACION": "Estación de prueba",
                "CUADRANTE": "Cuadrante de prueba",
                "CODIGO_CUADRANTE": "PRUEBA-001",
                "Homicidio 2025": 5,
                "Homicidio 2026": 3,
            }
        ])
        estacion = Estacion.objects.create(nombre="Estación de prueba")
        cuadrante = Cuadrante.objects.create(
            nombre="Cuadrante de prueba",
            codigo="PRUEBA-001",
            estacion=estacion,
        )
        solicitud = RequestFactory().post(
            "/",
            {
                "semana": "3",
                "archivo": SimpleUploadedFile(
                    "base_delitos_semana03.xlsx",
                    b"contenido de prueba",
                ),
            },
        )
        solicitud.user = get_user_model()(is_active=True, is_superuser=True)

        guardar_delito = Delito.objects.update_or_create

        def guardar_y_fallar(**campos):
            delito, _ = guardar_delito(**campos)
            self.assertTrue(Delito.objects.filter(pk=delito.pk).exists())
            raise DatabaseError("Fallo simulado después de guardar")

        with ExitStack() as pila:
            pila.enter_context(
                patch("vigilancia.views.pd.read_excel", return_value=datos)
            )
            pila.enter_context(
                patch.object(
                    Delito.objects,
                    "update_or_create",
                    side_effect=guardar_y_fallar,
                )
            )
            mensaje_error = pila.enter_context(
                patch("vigilancia.views.messages.error")
            )
            pila.enter_context(
                patch("vigilancia.views.render", return_value=HttpResponse())
            )

            cargar_excel(solicitud)

        mensaje_error.assert_called_once()
        self.assertIn(
            "Se revirtieron los cambios",
            mensaje_error.call_args.args[1],
        )
        self.assertFalse(
            Delito.objects.filter(cuadrante=cuadrante).exists()
        )
        self.assertTrue(
            Cuadrante.objects.filter(pk=cuadrante.pk).exists()
        )
        self.assertTrue(
            Estacion.objects.filter(pk=estacion.pk).exists()
        )
        