"""Ordena 'Cantidad de Leyes Sancionadas 1983-2026.xlsx' y genera leyes.json para los gráficos.

Uso: python procesar_leyes.py data/leyes.xlsx salida/leyes.json [AAAA-MM-DD fecha de corte]
Lee Hoja1 (leyes por año y numeración) y Hoja 6 (mandatos y vetos por presidencia).
"""
import json, re, sys
from datetime import date, datetime
import openpyxl

src, dst = sys.argv[1], sys.argv[2]
corte = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else date.today()
wb = openpyxl.load_workbook(src, data_only=True)

# --- Hoja1: una fila por año (o por tramo de año cuando cambia la presidencia)
filas = []
for r in wb['Hoja1'].iter_rows(min_row=3, values_only=True):
    anio, leyes, ini, fin = r[2], r[3], r[4], r[5]
    if isinstance(anio, (int, float)) and leyes is not None:
        filas.append({'anio': int(anio), 'leyes': int(leyes), 'desde': int(ini), 'hasta': int(fin)})

# --- Hoja 6: presidencias, mandato, subtotales de leyes y vetos, y valores anuales
pres, anual6 = [], []
actual = None
for r in wb['Hoja 6'].iter_rows(min_row=2, values_only=True):
    nombre, periodo, anio, leyes, vt, vp = r[1], r[2], r[3], r[4], r[5], r[6]
    if isinstance(nombre, str) and nombre.strip().startswith('Subtotal'):
        actual.update(leyes_subtotal=int(leyes), vt=int(vt or 0), vp=int(vp or 0))
        continue
    if isinstance(nombre, str) and nombre.strip():
        fechas = re.findall(r'\d{2}/\d{2}/\d{4}', periodo or '')
        actual = {'nombre': nombre.strip(), 'inicio': None, 'fin': None, 'vt': None, 'vp': None, 'leyes_subtotal': None}
        if fechas:
            actual['inicio'] = datetime.strptime(fechas[0], '%d/%m/%Y').date().isoformat()
            actual['fin'] = datetime.strptime(fechas[1], '%d/%m/%Y').date().isoformat() if len(fechas) > 1 else None
        pres.append(actual)
        if leyes == 'N/D':
            actual['leyes_subtotal'] = 0
    if anio is not None and actual is not None:
        anual6.append({'presidencia': actual['nombre'], 'anio': str(int(anio)) if isinstance(anio, (int, float)) else str(anio), 'leyes': leyes, 'vt': vt, 'vp': vp})

def num(v):
    return v if isinstance(v, (int, float)) else 0

# Presidencias de un solo renglón (sin fila de subtotal): toman los valores de su fila
for p in pres:
    rows = [a for a in anual6 if a['presidencia'] == p['nombre']]
    if p['leyes_subtotal'] is None:
        p['leyes_subtotal'] = sum(int(a['leyes']) for a in rows if isinstance(a['leyes'], (int, float)))
    if p['vt'] is None:
        p['vt'] = int(sum(num(a['vt']) for a in rows)); p['vp'] = int(sum(num(a['vp']) for a in rows))
    p['vt_suma_anual'] = int(sum(num(a['vt']) for a in rows)); p['vp_suma_anual'] = int(sum(num(a['vp']) for a in rows))
    p['anios_sin_dato_vetos'] = [a['anio'] for a in rows if not isinstance(a['vt'], (int, float)) and a['anio'] != '2027']

CORTO = {'Alfonsín': 'Alfonsín', 'Menem': 'Menem', 'De La Rúa': 'De la Rúa', 'Saá': 'Rodríguez Saá', 'Duhalde': 'Duhalde',
         'Néstor': 'N. Kirchner', 'Cristina': 'C. F. de Kirchner', 'Macri': 'Macri', 'Fernández': 'A. Fernández', 'Milei': 'Milei'}
pres = [p for p in pres if p['leyes_subtotal']]  # descarta presidentes transitorios sin leyes
for p in pres:
    p['corto'] = next(v for k, v in CORTO.items() if k in p['nombre'])

# Asigna cada fila de Hoja1 a una presidencia, en orden, hasta completar su subtotal de leyes
i, avisos = 0, []
for p in pres:
    acum = 0
    while acum < p['leyes_subtotal'] and i < len(filas):
        filas[i]['presidencia'] = p['corto']; acum += filas[i]['leyes']; i += 1
    if acum != p['leyes_subtotal']:
        avisos.append(f"{p['corto']}: las filas de Hoja1 suman {acum} leyes y el subtotal de Hoja 6 dice {p['leyes_subtotal']}")
    ini = date.fromisoformat(p['inicio']); fin = date.fromisoformat(p['fin']) if p['fin'] else corte
    p['anios_mandato'] = round((fin - ini).days / 365.25, 2)
    p['en_curso'] = p['fin'] is None

# Validaciones
for k, f in enumerate(filas):
    if f['hasta'] - f['desde'] + 1 != f['leyes']:
        avisos.append(f"{f['anio']}: de la ley {f['desde']} a la {f['hasta']} hay {f['hasta'] - f['desde'] + 1}, no {f['leyes']}")
    if k and f['desde'] != filas[k - 1]['hasta'] + 1:
        avisos.append(f"{f['anio']}: la numeración no sigue a la del tramo anterior")
h1 = {}
for f in filas:
    h1[f['anio']] = h1.get(f['anio'], 0) + f['leyes']
h6 = {}
for a in anual6:
    m = re.match(r'(\d{4})', a['anio'])
    if m and isinstance(a['leyes'], (int, float)):
        h6[int(m.group(1))] = h6.get(int(m.group(1)), 0) + int(a['leyes'])
dif_anual = [{'anio': y, 'hoja1': h1[y], 'hoja6': h6[y]} for y in sorted(h1) if y in h6 and h1[y] != h6[y]]
dif_vetos = [{'presidencia': p['corto'], 'vt': p['vt'], 'vp': p['vp'], 'vt_anual': p['vt_suma_anual'], 'vp_anual': p['vp_suma_anual']}
             for p in pres if (p['vt'], p['vp']) != (p['vt_suma_anual'], p['vp_suma_anual'])]

out = {
    'meta': {'fuente': 'Cantidad de Leyes Sancionadas - 1983-2026.xlsx', 'corte': corte.isoformat(),
             'total_leyes': sum(f['leyes'] for f in filas), 'primera': filas[0]['desde'], 'ultima': filas[-1]['hasta']},
    'anual': filas,
    'presidencias': [{k: p[k] for k in ('corto', 'nombre', 'inicio', 'fin', 'en_curso', 'anios_mandato', 'leyes_subtotal', 'vt', 'vp', 'anios_sin_dato_vetos')} for p in pres],
    'insistencias': [{'anio': 2025, 'leyes': 3, 'nota': 'Hoja1: 3 leyes insistidas por el Congreso'}],
    'avisos': avisos, 'diferencias_hoja1_hoja6': dif_anual, 'diferencias_vetos': dif_vetos,
}
json.dump(out, open(dst, 'w'), ensure_ascii=False, indent=1)
print(len(filas), 'tramos;', out['meta']['total_leyes'], 'leyes;', len(avisos), 'avisos')
for a in avisos: print(' -', a)
