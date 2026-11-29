# Procedimiento de pruebas

Usa `python scripts/smoke.py` con la aplicación levantada. Corre Pytest con PostgreSQL 16 y los flujos Playwright. Para carga, utiliza únicamente el puerto local con datos ficticios.

```powershell
python -m pip install -r loadtest/requirements.txt
python -m locust -f loadtest/locustfile.py --headless --host http://localhost:8080 -u 25 -r 5 -t 1m --csv .local/locust --only-summary
```

El protocolo de referencia es 200 usuarios virtuales durante diez minutos, con rampa gradual. En un equipo de desarrollo puede hacerse un ensayo menor para obtener p95, RPS y proporción de errores. Detén el ensayo si aparece saturación o afecta otros procesos. Mide contra datos aislados y conserva parámetros y resultados. Los 25 000 usuarios pertenecen solo al [incidente simulado](../../incidente_simulado.md).

Para simular una falla local, ejecuta `powershell -NoProfile -File scripts/failure_local.ps1`. Inicia el ejercicio con health 200. El script detiene únicamente la API del proyecto, observa el estado del proxy y restaura el servicio. En AWS se necesita autorización para detener una tarea del servicio y comprobar el reemplazo y la continuidad.
