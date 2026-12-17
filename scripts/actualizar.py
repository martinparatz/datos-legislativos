"""Descarga las fuentes desde Google Drive y regenera los JSON de las visualizaciones.

Uso: python scripts/actualizar.py
Necesita la variable de entorno GOOGLE_SERVICE_ACCOUNT_JSON (clave de una cuenta de servicio con acceso de
lectura a los archivos). Los archivos descargados quedan en data/ (ignorado por git, no se publican).
Las fuentes y sus IDs están en scripts/fuentes.json.
"""
import csv, io, json, os, subprocess, sys
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

RAIZ = Path(__file__).resolve().parent.parent
SCOPES = ['https://www.googleapis.com/auth/drive.readonly', 'https://www.googleapis.com/auth/spreadsheets.readonly']
fuentes = json.loads((RAIZ / 'scripts' / 'fuentes.json').read_text())

cred = service_account.Credentials.from_service_account_info(json.loads(os.environ['GOOGLE_SERVICE_ACCOUNT_JSON']), scopes=SCOPES)
drive = build('drive', 'v3', credentials=cred, cache_discovery=False)
sheets = build('sheets', 'v4', credentials=cred, cache_discovery=False)
(RAIZ / 'data').mkdir(exist_ok=True)

for nombre, f in fuentes.items():
    destino = RAIZ / f['destino']
    if f['tipo'] == 'archivo':
        buf = io.BytesIO()
        dl = MediaIoBaseDownload(buf, drive.files().get_media(fileId=f['id'], supportsAllDrives=True))
        listo = False
        while not listo:
            _, listo = dl.next_chunk()
        destino.write_bytes(buf.getvalue())
    else:
        pest = f.get('pestana')
        if not pest:
            pest = sheets.spreadsheets().get(spreadsheetId=f['id']).execute()['sheets'][0]['properties']['title']
        vals = sheets.spreadsheets().values().get(spreadsheetId=f['id'], range=f"'{pest}'", valueRenderOption='FORMATTED_VALUE').execute().get('values', [])
        with destino.open('w', newline='', encoding='utf-8') as fh:
            csv.writer(fh).writerows(vals)
    print('descargado', nombre, '->', f['destino'])

d = lambda p: str(RAIZ / p)
trabajos = [
    ['Congreso/leyes-visualizaciones/procesar_leyes.py', d('data/leyes.xlsx'), d('Congreso/leyes-visualizaciones/leyes.json')],
    ['Congreso/trazabilidad-visualizaciones/procesar_trazabilidad.py', d('data/traz.xlsx'), d('Congreso/trazabilidad-visualizaciones/traz_leyes.json')],
    ['HSN/od-visualizaciones/procesar_od.py', d('data/od.csv'), d('HSN/od-visualizaciones/od_agregado.json')],
    ['HSN/sesiones-visualizaciones/procesar_sesiones.py', d('data/sesiones.csv'), d('HSN/sesiones-visualizaciones/sesiones.json')],
    ['HSN/od-publicadas-visualizaciones/procesar_od_publicadas.py', d('data/od_publicadas.docx'), d('HSN/od-publicadas-visualizaciones/od_publicadas.json'), d('data/od.csv'), d('data/sesiones.csv')],
]
fallos = 0
for t in trabajos:
    r = subprocess.run([sys.executable, '-I', str(RAIZ / t[0]), *t[1:]], capture_output=True, text=True)
    print('OK ' if r.returncode == 0 else 'ERROR', t[0])
    if r.returncode:
        fallos += 1
        print(r.stderr[-1500:])
if not fallos:
    r = subprocess.run([sys.executable, '-I', str(RAIZ / 'scripts' / 'registrar_actualizacion.py')], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr[-500:])
    fallos += r.returncode != 0
sys.exit(1 if fallos else 0)
