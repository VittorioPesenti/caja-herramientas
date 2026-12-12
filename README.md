# Caja de herramientas

Plantillas genéricas de automatización: un coordinador que reparte trabajo en una matriz de workers y un reporte periódico que resume resultados.

## Qué incluye

- `scripts/worker.py`: ejemplo de worker que procesa un objetivo y escribe un resultado.
- `scripts/report.py`: ejemplo de reporte periódico.
- `.github/workflows/worker-matrix.yml`: matriz de 100 intentos con 15 en paralelo.
- `.github/workflows/report.yml`: reporte cada 10 minutos.
- `config/targets.example.json`: formato de configuración, sin datos reales.

## Qué NO incluye

- Credenciales, tokens, contraseñas ni estados.
- Nombres, IDs o datos de usuarios reales.
- Endpoints reales: se configuran con `BASE_URL` y `API_TOKEN`.

## Configuración

Definí en GitHub Actions:

- `API_TOKEN` como secret.
- `BASE_URL` como variable o secret.
- `TARGETS_JSON` o un archivo de configuración privado.

El repo está pensado como plantilla pública. No subas estados, tokens ni resultados con datos personales.
