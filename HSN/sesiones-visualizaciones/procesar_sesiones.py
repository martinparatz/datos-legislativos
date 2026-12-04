"""Limpia la hoja 'SESIONES TOTALES' (export CSV de 'Q de SESIONES HSN 10-12-2019 en adelante')
y genera sesiones.json para los gráficos. También calcula los totales por tipo y período que hoy
se cargan a mano en las otras hojas y en el documento 'SENADO - CANTIDAD DE SESIONES HSN'.

Uso: python procesar_sesiones.py data/sesiones.csv salida/sesiones.json
"""
import csv, json, re, sys
from datetime import date

src, dst = sys.argv[1], sys.argv[2]
TIPOS = {'ORDINARIA': 'Ordinaria', 'ESPECIAL': 'Especial', 'EXTRAORDINARIA': 'Extraordinaria', 'ASAMBLEA': 'Asamblea',
         'PREPARATORIA': 'Preparatoria', 'ESPECIAL INFORMATIVA JGM': 'Informativa JGM',
         'ESPECIAL EN MINORÍA': 'En minoría', 'EN MINORÍA': 'En minoría'}
PERSONAS = {'CFK': 'CFK', 'ABDALA': 'Abdala', 'LEDESMA ABDALA': 'Ledesma Abdala', 'ABDALA, BARTOLOME': 'Bartolomé Abdala', 'LOSADA': 'Losada',
            'VILLARUEL': 'Villarruel', 'VILLARRUEL': 'Villarruel', 'SAPAG': 'Sapag'}
avisos, sesiones = [], []
prev = None
for r in csv.DictReader(open(src, encoding='utf-8')):
    vals = list(r.values())
    n, crudo, tipo, modo, ap, ci = (v.strip() if isinstance(v, str) else '' for v in vals[:6])
    extra = [v.strip() for v in vals[6:] if isinstance(v, str) and v.strip()]
    if not n:
        continue
    m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{4,5})', crudo) or re.fullmatch(r'(\d{1,2})/(\d{1,2})(\d{4})', crudo)
    d = None
    if m:
        dd, mm, yy = int(m.group(1)), int(m.group(2)), m.group(3)
        y = int(yy)
        if not 2019 <= y <= date.today().year + 1:
            y = prev.year if prev else 2019
            for cand in (int(yy[:4]), int(yy[0] + yy[2:]), int(yy[-4:])):
                if 2019 <= cand <= date.today().year + 1 and (not prev or date(cand, mm, dd) >= prev):
                    y = cand; break
        d = date(y, mm, dd)
        if d.isoformat() != f'{y}-{mm:02d}-{dd:02d}' or crudo != f'{dd}/{mm}/{y}':
            avisos.append(f'Reunión {n}: fecha «{crudo}» corregida a {dd}/{mm}/{y}')
    if d is None:
        avisos.append(f'Reunión {n}: fecha «{crudo}» ilegible, se omite'); continue
    if prev and d < prev:
        avisos.append(f'Reunión {n}: la fecha {d} es anterior a la reunión previa')
    prev = d
    t = TIPOS.get(tipo.upper())
    if not t:
        avisos.append(f'Reunión {n}: tipo «{tipo}» desconocido'); t = tipo.title()
    pa, pc = PERSONAS.get(ap.upper(), ap.title()), PERSONAS.get(ci.upper(), ci.title())
    if ci.lower().startswith('continua'):
        pc = ''; extra.append('continuación')
    sesiones.append({
        'n': int(n), 'fecha': d.isoformat(), 'tipo': t,
        'modalidad': 'Remota' if 'remot' in modo.lower() or 'virtual' in modo.lower() else 'Presencial',
        'presidencia': pc or pa, 'apertura': pa, 'cierre': pc,
        'periodo': '2019-2020' if d.year <= 2020 else str(d.year),
        'nota': ', '.join(extra),
    })

if any(s['nota'] == 'continuación' for s in sesiones):
    avisos.append('La reunión con «continuación» tiene ese texto en la columna de presidencia de cierre')
if any(s['apertura'] and not s['cierre'] for s in sesiones):
    avisos.append('Desde la reunión 75 la presidencia se carga en la columna «apertura» y no en «cierre»; se toma la que esté cargada')

totales = {}
for s in sesiones:
    totales.setdefault(s['periodo'], {}).setdefault(s['tipo'], 0)
    totales[s['periodo']][s['tipo']] += 1
json.dump({'meta': {'fuente': 'Q de SESIONES HSN 10-12-2019 en adelante / SESIONES TOTALES', 'sesiones': len(sesiones)},
           'sesiones': sesiones, 'totales_por_periodo': totales, 'avisos': avisos},
          open(dst, 'w'), ensure_ascii=False, indent=1)
print(len(sesiones), 'sesiones'); [print(' -', a) for a in avisos]
for p, t in totales.items(): print(p, sum(t.values()), t)
