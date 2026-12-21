"""Ordena 'TRAZABILIDAD DE PUBLICACIÓN DE LEYES SANCIONADAS 1983-2026.xlsx' (hoja COMPLETO)
y genera traz_leyes.json, una ley por fila, para el buscador y los gráficos.

No publica los nombres de quienes hicieron los controles: solo si la ley tiene los tres
controles cargados (texto, datos y revisión).

Uso: python procesar_trazabilidad.py data/traz.xlsx salida/traz_leyes.json
"""
import json, re, sys
from datetime import date
from statistics import median
import openpyxl

src, dst = sys.argv[1], sys.argv[2]
ws = openpyxl.load_workbook(src, read_only=True, data_only=True)['COMPLETO']
it = ws.iter_rows(values_only=True)
cols = [str(c).strip() for c in next(it)]
FECHA = re.compile(r'(\d{1,2})/(\d{1,2})/(\d{2,4})')

def limpio(v):
    return re.sub(r'\s+', ' ', str(v)).strip() if v not in (None, '') else ''

def fechas(t, anio):
    """Fechas del texto; los años de 2 cifras toman el siglo más cercano al año de sanción.
    Se descartan fechas posteriores al año siguiente a la sanción o más de 30 años anteriores (errores de carga)."""
    out, malas = [], []
    for dd, mm, yy in FECHA.findall(t):
        y = int(yy)
        if len(yy) == 2:
            y = min((1900 + y, 2000 + y), key=lambda c: abs(c - anio))
        try:
            f = date(y, int(mm), int(dd))
        except ValueError:
            malas.append(f'{dd}/{mm}/{yy}'); continue
        (out if anio - 30 <= f.year <= anio + 1 else malas).append(f if anio - 30 <= f.year <= anio + 1 else f'{dd}/{mm}/{yy}')
    return out, malas

def tipo_autor(a):
    u = a.upper()
    if re.match(r'P[O0]R?DER EJECUTIVO', u):
        return 'Poder Ejecutivo'
    if re.search(r'\(.+\)', u) or ',' in u or ' Y OTR' in u:
        return 'Legisladores'
    return 'Comisiones y otros'

def via(t):
    u = t.upper()
    if 'TABLAS' in u: return 'Sobre tablas'
    if re.search(r'\bO\.?D\.?\b', u): return 'Orden del Día'
    if 'SIN N' in u: return 'Dictamen sin número'
    return 'Sin dato'

leyes, avisos = [], []
for r in it:
    x = dict(zip(cols, r))
    if not any(v not in (None, '') for v in r):
        continue
    v = x['ley']
    num = str(int(v)) if isinstance(v, (int, float)) else re.sub(r'\D', '', str(v or ''))
    if not num:
        avisos.append(f'Fila sin número de ley: {limpio(x.get("extracto"))[:60]}'); continue
    so, sr, s3 = limpio(x['sancion_origen']), limpio(x['sancion_revisora']), limpio(x['sancion_tercera_instancia'])
    obs = limpio(x['observaciones'])
    if x['ano_sancion'] in (None, ''):
        # año de sanción sin cargar: se toma el año de la última fecha del texto de sanción
        ys = [int(y) for t in (so, sr, s3) for _, _, y in FECHA.findall(t) if len(y) == 4]
        if not ys:
            avisos.append(f'Ley {num}: sin año de sanción ni fechas; omitida'); continue
        anio = max(ys)
        avisos.append(f'Ley {num}: sin año de sanción en la planilla; se usó {anio} (última fecha de sanción)')
    else:
        anio = int(float(x['ano_sancion']))
    fs, malas = [], []
    for t in (so, sr, s3):
        a, b = fechas(t, anio); fs += a; malas += b
    if malas:
        avisos.append(f'Ley {num} ({anio}): fecha fuera de rango o inválida {", ".join(malas)}')
    dias = (max(fs) - min(fs)).days if len(fs) >= 2 else None
    autoria = limpio(x['autoria'])
    bloque = (re.search(r'\(([^()]+)\)\s*(Y OTR[AOE]S)?\s*$', autoria.upper()) or [None, None])[1]
    veto = 'Total' if 'VETO TOTAL' in obs.upper() else 'Parcial' if 'VETO PARCIAL' in obs.upper() else ''
    controlado = all(limpio(x[c]) for c in ('CONTROL DE TEXTOS', 'CONTROL DE DATOS', 'REVISIÓN'))
    leyes.append([
        int(num), anio, (x['camara_origen'] or '').strip().title(), tipo_autor(autoria),
        autoria.title() if autoria else '', (bloque or '').strip().title(), limpio(x['extracto']),
        via(so), via(sr), 1 if s3 else 0, dias, veto, 1 if controlado else 0, so, sr, s3, obs,
    ])

leyes.sort()
nums = [l[0] for l in leyes]
faltan = sorted(set(range(nums[0], nums[-1] + 1)) - set(nums))
if faltan: avisos.append(f'Números de ley que faltan: {faltan[:20]}')
dup = sorted({n for n in nums if nums.count(n) > 1})
if dup: avisos.append(f'Números de ley repetidos: {dup[:20]}')
campos = ['ley', 'anio', 'camara', 'autor_tipo', 'autoria', 'bloque', 'extracto', 'via_origen', 'via_revisora',
          'tercera', 'dias', 'veto', 'controlado', 'sancion_origen', 'sancion_revisora', 'sancion_tercera', 'observaciones']
meta = {'fuente': 'TRAZABILIDAD DE PUBLICACIÓN DE LEYES SANCIONADAS 1983-2026.xlsx (hoja COMPLETO)', 'leyes': len(leyes),
        'mediana_dias': median([l[10] for l in leyes if l[10] is not None])}
with open(dst, 'w') as f:
    f.write('{"meta":' + json.dumps(meta, ensure_ascii=False) + ',"campos":' + json.dumps(campos) +
            ',"avisos":' + json.dumps(avisos, ensure_ascii=False) + ',"leyes":[\n')
    f.write(',\n'.join(json.dumps(l, ensure_ascii=False) for l in leyes) + '\n]}')
print(len(leyes), 'leyes;', meta); [print(' -', a) for a in avisos[:30]]
