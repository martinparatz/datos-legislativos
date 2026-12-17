# datos-legislativos

Visualizaciones de datos legislativos, generadas a partir de las planillas y documentos de la carpeta de Drive "DATOS LEGISLATIVOS".

| Carpeta | Contenido |
|---|---|
| `Congreso/leyes-visualizaciones` | Leyes sancionadas 1983-2026 y vetos |
| `Congreso/trazabilidad-visualizaciones` | Trazabilidad de publicación de leyes |
| `HSN/od-visualizaciones` | Órdenes del Día 2020-2026 |
| `HSN/sesiones-visualizaciones` | Sesiones del Senado desde 2019 |
| `HSN/od-publicadas-visualizaciones` | Órdenes del Día publicadas en 2026 |
| `HCDN` | Reservada para Diputados |

Cada carpeta tiene `procesar_*.py` (limpia la fuente y genera el JSON), el JSON y un `index.html` que lo dibuja.

## Actualización automática

Hoy la actualización es a pedido: cuando cambian los archivos en Drive se regeneran los JSON y se suben a este repo. El flujo `.github/workflows/actualizar.yml` permite automatizarlo (corre a demanda desde Actions → "Run workflow"; la ejecución cada 3 horas está comentada hasta configurar el secreto). Descarga las fuentes de Drive con una cuenta de servicio de solo lectura, regenera los JSON y los sube si cambiaron. Los archivos descargados no se guardan en el repositorio.

Configuración única:
1. En Google Cloud, crear una cuenta de servicio y activar las APIs de Drive y de Sheets.
2. Compartir con el correo de esa cuenta, como lector, los cinco archivos que figuran en `scripts/fuentes.json`.
3. En GitHub: Settings → Secrets and variables → Actions → New repository secret, con el nombre `GOOGLE_SERVICE_ACCOUNT_JSON` y como valor el contenido de la clave JSON.

Para probarlo en tu computadora: `pip install -r scripts/requirements.txt`, definir la variable `GOOGLE_SERVICE_ACCOUNT_JSON` y ejecutar `python scripts/actualizar.py`.

## Aviso de datos actualizados

`scripts/registrar_actualizacion.py` compara cada JSON con la corrida anterior y guarda en `actualizaciones.json` la fecha de lo que cambió (lo llama `actualizar.py`; si actualizás a mano, correlo después de regenerar los JSON y subí `actualizaciones.json`). `aviso-actualizacion.js` lee ese archivo y muestra arriba de cada página una franja con la fecha; lo cambiado en los últimos 7 días se marca como «Actualizado» en el índice. Para sumarlo a una página nueva: `<script src="../../aviso-actualizacion.js" data-doc="clave" defer></script>` y agregar la clave en `DOCS` del script.

## Privacidad

El archivo de trazabilidad tiene columnas con nombres del personal que hizo los controles. El script no los vuelca al JSON; no los agregues a ninguna salida.
