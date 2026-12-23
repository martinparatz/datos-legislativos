"""Registra qué datos cambiaron: compara el hash de cada JSON con el de la corrida anterior y,
si cambió, guarda la fecha en actualizaciones.json (lo lee aviso-actualizacion.js).

Uso: python scripts/registrar_actualizacion.py      (lo llama scripts/actualizar.py; también se puede correr a mano)
"""
import hashlib, json
from datetime import datetime, timezone, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'actualizaciones.json'
DOCS = {
    'leyes': ('Leyes sancionadas', 'Congreso/leyes-visualizaciones/leyes.json'),
    'trazabilidad': ('Trazabilidad de publicación', 'Congreso/trazabilidad-visualizaciones/traz_leyes.json'),
    'od': ('Órdenes del Día 2020-2026', 'HSN/od-visualizaciones/od_agregado.json'),
    'sesiones': ('Sesiones', 'HSN/sesiones-visualizaciones/sesiones.json'),
    'od_publicadas': ('OD publicadas 2026', 'HSN/od-publicadas-visualizaciones/od_publicadas.json'),
}
ART = timezone(timedelta(hours=-3))
ahora = datetime.now(ART).isoformat(timespec='minutes')
previo = json.loads(SALIDA.read_text(encoding='utf-8')) if SALIDA.exists() else {}
docs_prev = previo.get('documentos', {})
docs, cambios = {}, []
for clave, (titulo, ruta) in DOCS.items():
    h = hashlib.sha256((RAIZ / ruta).read_bytes()).hexdigest()
    p = docs_prev.get(clave, {})
    cambio = p.get('sha256') != h
    docs[clave] = {'titulo': titulo, 'sha256': h, 'actualizado': ahora if cambio else p.get('actualizado', ahora)}
    if cambio and p:
        cambios.append(clave)
if not cambios and docs == docs_prev:
    print('Sin cambios en los datos; actualizaciones.json queda igual')
else:
    historial = previo.get('historial', [])
    if cambios:
        historial = ([{'fecha': ahora, 'documentos': cambios}] + historial)[:20]
    salida = {'ultima': max(d['actualizado'] for d in docs.values()), 'documentos': docs, 'historial': historial}
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('Registrado:', ', '.join(cambios) or 'primer registro')
