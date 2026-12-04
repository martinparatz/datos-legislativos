"""Limpia la hoja 'OD 2020-2026' (export CSV) y genera od_agregado.json para los gráficos.

Uso: python procesar_od.py data/od.csv salida/od_agregado.json
"""
import json, re, sys
import pandas as pd

src, dst = sys.argv[1], sys.argv[2]
d = pd.read_csv(src, dtype=str)
d = d.apply(lambda s: s.str.replace(' ', ' ').str.strip().str.upper())
d = d.dropna(how='all')

def anio_od(v):
    if not isinstance(v, str):
        return None
    m = re.search(r'/(\d{2,4})\b', v) or re.search(r'(\d{4})', v)
    if not m:
        return None
    y = int(m.group(1))
    return y + (1900 if y > 50 else 2000) if y < 100 else y

TIPOS = {
    'DECLARACIÓN': 'Declaración', 'LEY': 'Ley', 'ACUERDO': 'Acuerdo (pliegos)',
    'MIXTA REVISORA CTAS': 'Mixta Revisora de Cuentas', 'MIXTA REVISORA DE CUENTAS': 'Mixta Revisora de Cuentas',
    'COMUNICACIÓN': 'Comunicación', 'RESOLUCIÓN': 'Resolución',
    'DNU': 'Decretos del PE', 'FACULTADES DELEGADAS': 'Decretos del PE',
    'PROMULGACIÓN PARCIAL': 'Decretos del PE', 'DECRETO': 'Decretos del PE',
}
def tipo(v):
    return TIPOS.get(v, 'Otros')

def resultado(estado, sancion):
    s = sancion if isinstance(sancion, str) else ''
    if estado == 'PENDIENTE':
        return 'Con sanción de Diputados, sin tratar' if s == 'SANCIÓN DIPUTADOS' else 'Sin tratar'
    if estado == 'VUELTA A COMISIÓN':
        return 'Vuelve a comisión'
    if estado == 'RECHAZADO':
        return 'Rechazado / invalidez'
    if estado != 'APROBADO':
        return 'Sin dato'
    return {
        'SANCIÓN DEFINITIVA': 'Sanción definitiva (ley)',
        'SANCIÓN SENADO': 'Media sanción, pasa a Diputados',
        'PRESTA ACUERDO': 'Presta acuerdo',
        'DECLARA VALIDEZ': 'Validez de DNU', 'APRUEBA DNU': 'Validez de DNU',
        '': 'Aprobado (sin trámite posterior)',
    }.get(s, 'Otros resultados')

ESTADOS = {'APROBADO': 'Aprobado', 'PENDIENTE': 'Pendiente', 'RECHAZADO': 'Rechazado',
           'VUELTA A COMISIÓN': 'Vuelta a comisión'}

ALIAS_BLOQUE = {
    'HFA': 'HAY FUTURO ARGENTINA', 'HAY FUTURO': 'HAY FUTURO ARGENTINA',
    'PARL.FED': 'PARLAMENTARIO FEDERAL', 'PARL FED': 'PARLAMENTARIO FEDERAL',
    'FDT': 'FRENTE DE TODOS (FDT)', 'JXC': 'JUNTOS POR EL CAMBIO (JXC)',
    'FTD': 'FDT', 'FD': 'FDT', 'JXCX': 'JXC', 'CF': 'CÓRDOBA FEDERAL', 'CÓRDOBA FEDERA': 'CÓRDOBA FEDERAL',
    'CORDOBA FEDERAL': 'CÓRDOBA FEDERAL', 'FPV PJ': 'FPV', 'FTE. CONCORDIA MISIONERO': 'FRENTE DE LA CONCORDIA MISIONERO',
    'MULTIPLES': 'VARIOS', 'VARIOS': 'VARIOS',
}
ALIAS_BLOQUE['FDT'] = 'FRENTE DE TODOS (FDT)'; ALIAS_BLOQUE['JXC'] = 'JUNTOS POR EL CAMBIO (JXC)'
def nombre_bloque(b):
    if re.search(r'\s*-\s*', b) or b in ('MULTIPLES', 'VARIOS'):
        return 'Varios bloques (conjunto)'
    b = ALIAS_BLOQUE.get(b, b)
    b = ALIAS_BLOQUE.get(b, b)
    if b in ('PRO', 'UCR', 'PF', 'FPV', 'JSRN', 'FIAD', 'PJ', 'FUNA'):
        return b
    return b.title().replace('(Fdt)', '(FDT)').replace('(Jxc)', '(JxC)').replace(' De ', ' de ').replace(' Por ', ' por ').replace(' El ', ' el ').replace(' La ', ' la ').replace(' Los ', ' los ').replace(' Y ', ' y ')
def origen(row):
    a, b = row['AUTORÍA'], row['BLOQUE']
    if a == 'PODER EJECUTIVO':
        return 'Poder Ejecutivo', 'Poder Ejecutivo', 'Poder Ejecutivo'
    if a == 'OFICIALES VARIOS':
        return 'Oficiales varios', 'Oficiales varios', 'Oficiales varios'
    if a == 'PRESIDENCIA SENADO':
        return 'Presidencia del Senado', 'Presidencia del Senado', 'Presidencia del Senado'
    if isinstance(b, str) and b:
        return 'Legisladores', nombre_bloque(b), (a or 'Sin autor').title()
    if isinstance(a, str) and a:
        return 'Legisladores', 'Sin bloque registrado', a.title()
    return 'Sin autoría registrada', 'Sin autoría registrada', 'Sin autoría registrada'

out = pd.DataFrame({
    'anio': d['ORDEN DEL DÍA'].map(anio_od),
    'camara': d['CÁMARA DE ORIGEN'].map({'SENADO': 'Senado', 'DIPUTADOS': 'Diputados'}).fillna('Sin dato'),
    'tipo': d['TIPO DE PROYECTO'].map(tipo),
    'estado': d['ESTADO EN SENADO'].map(ESTADOS).fillna('Sin dato'),
    'resultado': [resultado(e, s) for e, s in zip(d['ESTADO EN SENADO'], d['SANCIÓN'])],
    'mes': pd.to_datetime(d['FECHA TRATAMIENTO EN HSN'], dayfirst=True, errors='coerce').dt.strftime('%Y-%m'),
})
o = d.apply(origen, axis=1, result_type='expand')
out['grupo'], out['bloque'], out['autor'] = o[0], o[1], o[2]
# Unifica variantes con y sin tilde (Gimenez / Giménez) usando la grafía más frecuente
import unicodedata
sin_tilde = lambda t: ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn')
clave = out['autor'].map(sin_tilde)
preferida = out.groupby(clave)['autor'].agg(lambda s: s.value_counts().index[0])
out['autor'] = clave.map(preferida)
fa = out['anio']
out['anio'] = fa.where(fa >= 2020, 0).fillna(0).astype(int)  # 0 = OD de años anteriores o sin número
out['mes'] = out['mes'].fillna('')
cols = ['anio', 'camara', 'tipo', 'estado', 'resultado', 'mes', 'grupo', 'bloque', 'autor']
agg = out.groupby(cols, dropna=False).size().reset_index(name='n')
dicts = {c: sorted(agg[c].astype(str).unique()) for c in cols if c != 'anio'}
rows = [[int(r.anio)] + [dicts[c].index(str(getattr(r, c))) for c in cols[1:]] + [int(r.n)] for r in agg.itertuples()]
meta = {'fuente': 'OD 2020-2026 (Google Sheets)', 'filas_origen': int(len(d))}
json.dump({'meta': meta, 'cols': cols + ['n'], 'dict': dicts, 'rows': rows}, open(dst, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(d), 'filas ->', len(rows), 'combinaciones')
