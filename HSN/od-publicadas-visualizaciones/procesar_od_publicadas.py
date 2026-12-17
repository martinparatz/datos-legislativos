"""Convierte 'OD PUBLICADAS - 2026.docx' (una OD por párrafo, texto libre) en od_publicadas.json.

Cada OD figura como:
  OD n/26. DICTAMEN EN EL <PROYECTO|MENSAJE> ... (S-123/25) (INGRESO DE DICTAMEN DE LA COMISIÓN DE X: d/m)
  APROBADO EN SESIÓN ORDINARIA DEL d/m/aaaa
  [MEDIA SANCIÓN DEL HSN] [SANCIÓN DEFINITIVA HCDN d/m/aaaa] [LEY nnnnn]

Uso: python procesar_od_publicadas.py data/od_publicadas.docx salida/od_publicadas.json [data/od.csv] [data/sesiones.csv]
El tercer argumento (export CSV de la hoja 'OD 2020-2026') activa el cruce con esa hoja; el cuarto (export de
'SESIONES TOTALES') compara las fechas de sesión del documento con las de la hoja de sesiones.
Requiere python-docx.
"""
import csv, json, re, sys
from collections import Counter
from datetime import date
import docx

src, dst = sys.argv[1], sys.argv[2]
sheet = sys.argv[3] if len(sys.argv) > 3 else None
sesiones_csv = sys.argv[4] if len(sys.argv) > 4 else None
ANIO = 2026
doc = docx.Document(src)
full = '\n'.join(p.text.replace('\xa0', ' ') for p in doc.paragraphs)
blocks = [b.strip() for b in re.split(r'\n\s*(?=OD\s*\d+/\d+)', '\n' + full) if re.match(r'OD\s*\d+/\d+', b.strip())]

COMISIONES = ['ACUERDOS', 'EDUCACIÓN Y CULTURA', 'DEPORTE', 'ASUNTOS ADMINISTRATIVOS Y MUNICIPALES', 'POBLACIÓN Y DESARROLLO HUMANO',
    'ASUNTOS CONSTITUCIONALES', 'RELACIONES EXTERIORES Y CULTO', 'DEFENSA NACIONAL', 'INFRAESTRUCTURA, VIVIENDA Y TRANSPORTE',
    'CIENCIA Y TECNOLOGÍA', 'SISTEMAS, MEDIOS DE COMUNICACIÓN Y LIBERTAD DE EXPRESIÓN', 'SEGURIDAD INTERIOR Y NARCOTRÁFICO',
    'ECONOMÍAS REGIONALES, ECONOMÍA SOCIAL, MICRO, PEQUEÑA Y MEDIANA EMPRESA', 'JUSTICIA Y ASUNTOS PENALES', 'PRESUPUESTO Y HACIENDA',
    'LEGISLACIÓN GENERAL', 'ECONOMÍA NACIONAL E INVERSIÓN', 'TURISMO', 'INDUSTRIA Y COMERCIO', 'AMBIENTE Y DESARROLLO SUSTENTABLE',
    'MINERÍA, ENERGÍA Y COMBUSTIBLES', 'SALUD', 'BICAMERAL PERMANENTE DE LA DEFENSORÍA DEL PUEBLO', 'PARLAMENTARIA MIXTA REVISORA DE CUENTAS']

def fecha(d, m, y=None):
    return date(int(y) if y else ANIO, int(m), int(d))

def anio4(y):
    y = int(y); return y + 2000 if y < 100 else y

def tipo_y_subtipo(t):
    u = t.upper()
    if 'SOLICITANDO ACUERDO' in u or 'SOLICITA ACUERDO' in u:
        if re.search(r'EMBAJADOR|MINISTRO PLENIPOTENCIARIO|CATEGORÍA', u): return 'Acuerdo (pliegos)', 'Diplomáticos'
        if re.search(r'GRADO INMEDIATO|PERSONAL MILITAR|TENIENTE|CORONEL|BRIGADIER|CAPIT[ÁA]N|ALMIRANTE|FUERZA|COMODORO|MAYOR', u): return 'Acuerdo (pliegos)', 'Ascensos militares'
        if re.search(r'JUEZ|VOCAL|FISCAL|DEFENSOR|CÁMARA|TRIBUNAL|JUZGADO|MAGISTRAD', u): return 'Acuerdo (pliegos)', 'Magistrados y fiscales'
        return 'Acuerdo (pliegos)', 'Otros acuerdos'
    if re.search(r'PROYECTOS? DE LEY|MENSAJE Y PROYECTO', u):
        if re.search(r'APRUEBA.*(CONVENIO|TRATADO|ACUERDO|PROTOCOLO|MEMOR|ENMIENDA|CONVENCI)', u): return 'Ley', 'Convenios y tratados internacionales'
        return 'Ley', 'Otras leyes'
    if re.search(r'PROYECTOS? DE DECLARACI', u): return 'Declaración', 'Declaración'
    if re.search(r'PROYECTOS? DE COMUNICACI', u): return 'Comunicación', 'Comunicación'
    if re.search(r'PROYECTOS? DE RESOLUCI', u): return 'Resolución', 'Resolución'
    if 'NOTA' in u: return 'Otros', 'Notas y presentaciones'
    return 'Otros', 'Otros'

ods, avisos = [], []
for b in blocks:
    t = re.sub(r'\s+', ' ', b)
    lines = [l.strip() for l in b.split('\n') if l.strip()]
    n, yy = re.match(r'OD\s*(\d+)/(\d+)', t).groups()
    cuerpo = re.sub(r'^OD\s*\d+/\d+\.?\s*', '', lines[0])
    m = re.search(r'\(\s*INGRESO\s+(?:DEL?\s+)?DICTAMEN(?:ES)?\s*(.*?)\s*[:\s]\s*(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\s*\)', t)
    com_txt = m.group(1) if m else ''
    coms = [c for c in COMISIONES if c in com_txt.replace('DE DE ', 'DE ')]
    coms.sort(key=lambda c: com_txt.find(c))
    if not coms:
        avisos.append(f'OD {n}/{yy}: el ingreso de dictamen no indica comisión')
    ing = None
    if m:
        d_, m_, y_ = m.group(2), m.group(3), m.group(4)
        try: ing = fecha(d_, m_, anio4(y_) if y_ else None)
        except ValueError: avisos.append(f'OD {n}/{yy}: fecha de ingreso inválida {d_}/{m_}')
    else:
        avisos.append(f'OD {n}/{yy}: sin fecha de ingreso de dictamen')
    exps = [f'{a}-{b2}' for a, b2 in re.findall(r'\b(S|PE|CD|OV)-\s*(\d+/\d+)', cuerpo)]
    origen = {'PE': 'Poder Ejecutivo', 'S': 'Senado', 'CD': 'Diputados', 'OV': 'Oficiales varios'}.get(exps[0].split('-')[0] if exps else '', 'Sin dato')
    tipo, sub = tipo_y_subtipo(cuerpo)
    # autoría (proyectos de senadores)
    aut = ''
    ma = re.search(r'SE[ÑN]OR(?:A|ES|AS)?\s+SENADOR(?:A|ES|AS)?\s+([A-ZÁÉÍÓÚÑ\' ]+?)(?:,|\s+Y\s+OTR|\s+Y\s+DE\b|\s+Y\s+DEL\b|\.|\s+DECLAR|\s+SOLICIT|\s+\(|\s+MODIFIC|\s+PROYECT|\s+CREA|\s+RINDIENDO|\s+EXPRES|\s+MANIFIEST|\s+EN\s+|\s+POR\s+|\s+SOBRE|$)', cuerpo.upper())
    if ma: aut = ma.group(1).strip().title()
    # estado
    resto = '\n'.join(lines[1:]) if len(lines) > 1 else ''
    ru = re.sub(r'\s+', ' ', resto.upper() + ' ' + (lines[0].upper() if len(lines) == 1 else ''))
    ses = re.search(r'(?:APROBADO[^0-9]*|RETIRADO[^0-9]*?)(\d{1,2})/(\d{1,2})/(\d{4})', ru)
    f_ses = fecha(*ses.groups()[:2], ses.group(3)) if ses else None
    f_def = re.search(r'SANCIÓN DEFINITIVA HCDN\s*(\d{1,2})/(\d{1,2})/(\d{4})', ru)
    f_def = fecha(f_def.group(1), f_def.group(2), f_def.group(3)) if f_def else None
    ley = re.search(r'\bLEY\s+(\d{4,5})\b', ru)
    media = 'MEDIA SANCI' in ru
    retirado = 'RETIRADO' in ru
    ver = re.search(r'VER OD-?\s*(\d+)', ru)
    if ley or f_def: res = 'Ley'
    elif media: res = 'Media sanción del Senado'
    elif retirado: res = 'Retirada del temario'
    elif ses: res = 'Aprobada por el Senado'
    elif ver: res = 'Remitida a otra OD'
    else: res = 'Sin tratar'
    if ing and f_ses and ing > f_ses:
        ing = date(ing.year - 1, ing.month, ing.day)
    if ing and not f_ses and ing > date(2026, 12, 3):
        ing = date(ing.year - 1, ing.month, ing.day)
    exp_anio = [int(e.split('/')[1]) for e in exps]
    ods.append({
        'od': int(n), 'tipo': tipo, 'subtipo': sub, 'origen': origen, 'expedientes': exps, 'autor': aut,
        'comisiones': coms, 'ingreso': ing.isoformat() if ing else '', 'sesion': f_ses.isoformat() if f_ses else '',
        'resultado': res, 'sancion_def': f_def.isoformat() if f_def else '', 'ley': ley.group(1) if ley else '',
        'dias': (f_ses - ing).days if (f_ses and ing and not retirado) else None,
        'anio_expediente': min(exp_anio) if exp_anio else None, 'titulo': cuerpo.split(' (INGRESO')[0][:400],
    })

nums = [o['od'] for o in ods]
hueco = sorted(set(range(1, max(nums) + 1)) - set(nums))
if hueco: avisos.append(f'Números de OD que faltan: {hueco}')
if any(a >= b for a, b in zip(nums, nums[1:])): avisos.append('Las OD no están en orden creciente')
neg = [o['od'] for o in ods if o['dias'] is not None and o['dias'] < 0]
if neg: avisos.append(f'OD con sesión anterior al ingreso del dictamen: {neg}')

# cruce con la hoja 'OD 2020-2026'
cruce = None
if sheet:
    hoja = {}
    for r in csv.DictReader(open(sheet, encoding='utf-8')):
        mm = re.match(r'\s*(\d+)/2026', r.get('ORDEN DEL DÍA', ''))
        if mm: hoja[int(mm.group(1))] = r
    en_doc = {o['od'] for o in ods}
    solo_doc = sorted(en_doc - hoja.keys()); solo_hoja = sorted(hoja.keys() - en_doc)
    dif_estado, dif_ley = [], []
    for o in ods:
        h = hoja.get(o['od'])
        if not h: continue
        est = (h.get('ESTADO EN SENADO') or '').strip().upper()
        trat = o['resultado'] != 'Sin tratar'
        if (est == 'APROBADO') != trat and est in ('APROBADO', 'PENDIENTE'):
            dif_estado.append({'od': o['od'], 'doc': o['resultado'], 'hoja': est.title()})
        lh = re.sub(r'\D', '', h.get('LEY') or '')
        if o['ley'] and lh and o['ley'] != lh: dif_ley.append({'od': o['od'], 'doc': o['ley'], 'hoja': lh})
        elif o['ley'] and not lh: dif_ley.append({'od': o['od'], 'doc': o['ley'], 'hoja': ''})
    cruce = {'en_hoja': len(hoja), 'en_doc': len(en_doc), 'solo_doc': solo_doc, 'solo_hoja': solo_hoja,
             'estado_distinto': dif_estado, 'ley_distinta': dif_ley}

sesiones = None
if sesiones_csv:
    hoja_ses = set()
    for r in csv.DictReader(open(sesiones_csv, encoding='utf-8')):
        mm = re.match(r'\s*(\d{1,2})/(\d{1,2})/?(\d{4})\s*$', r.get('Fecha', ''))
        if mm and mm.group(3) == str(ANIO): hoja_ses.add(date(ANIO, int(mm.group(2)), int(mm.group(1))).isoformat())
    en_doc_ses = Counter(o['sesion'] for o in ods if o['sesion'])
    sesiones = {'doc_no_en_hoja': [{'fecha': f, 'ods': n} for f, n in sorted(en_doc_ses.items()) if f not in hoja_ses],
                'hoja_sin_od_en_doc': sorted(f for f in hoja_ses if f not in en_doc_ses and f > '2026-03-01')}

out = {'meta': {'fuente': 'OD PUBLICADAS - 2026.docx', 'total': len(ods), 'anio': ANIO}, 'ods': ods, 'avisos': avisos, 'cruce': cruce, 'sesiones': sesiones}
json.dump(out, open(dst, 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(ods), 'OD'); print(Counter(o['resultado'] for o in ods)); print(Counter(o['tipo'] for o in ods)); print(Counter(o['subtipo'] for o in ods))
print(Counter(o['origen'] for o in ods)); [print(' -', a) for a in avisos[:25]]
if sesiones: print(sesiones)
if cruce: print({k: (v if not isinstance(v, list) else (len(v), v[:12])) for k, v in cruce.items()})
