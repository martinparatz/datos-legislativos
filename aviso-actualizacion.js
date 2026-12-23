/* Aviso de datos actualizados. Uso en cada página:
   <script src="../../aviso-actualizacion.js" data-doc="leyes" defer></script>
   data-doc = clave en actualizaciones.json (leyes, trazabilidad, od, sesiones, od_publicadas) o "todos" para el índice.
   Muestra una franja con la fecha de actualización; resalta como "nuevo" lo cambiado en los últimos 7 días
   (en el índice, agrega una etiqueta a cada tarjeta). */
(function () {
  var s = document.currentScript, doc = s.dataset.doc, base = new URL('actualizaciones.json', s.src).href;
  var DIAS_NUEVO = 7;
  var fmt = function (iso) {
    return new Date(iso).toLocaleString('es-AR', { dateStyle: 'long', timeStyle: 'short', timeZone: 'America/Argentina/Buenos_Aires' });
  };
  var reciente = function (iso) { return Date.now() - new Date(iso) < DIAS_NUEVO * 864e5; };
  var css = document.createElement('style');
  css.textContent = '.aviso-act{font:14px/1.4 Manrope,system-ui,sans-serif;padding:8px max(5vw,16px);background:#ffd84a;color:#101418;display:flex;gap:8px;flex-wrap:wrap;align-items:center}' +
    '.aviso-act.viejo{background:transparent;color:inherit;border-bottom:1px solid #8884;opacity:.8}.aviso-act b{font-weight:800}' +
    '.aviso-act small{opacity:.8}.etiqueta-act{display:inline-block;margin-left:8px;padding:0 6px;border-radius:4px;background:#ffd84a;color:#101418;font-size:12px;font-weight:800}';
  document.head.appendChild(css);
  fetch(base, { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(function (m) {
    var barra = document.createElement('div');
    barra.className = 'aviso-act'; barra.setAttribute('role', 'status');
    if (doc === 'todos') {
      barra.className += reciente(m.ultima) ? '' : ' viejo';
      var ult = (m.historial || [])[0], nombres = ult ? ult.documentos.map(function (k) { return m.documentos[k].titulo; }).join(', ') : '';
      barra.innerHTML = '<b>Datos actualizados el ' + fmt(m.ultima) + '</b>' + (nombres ? '<small>Cambiaron: ' + nombres + '</small>' : '');
      Object.keys(m.documentos).forEach(function (k) {
        var d = m.documentos[k], a = document.querySelector('a.card[data-doc="' + k + '"]');
        if (a && reciente(d.actualizado)) { var e = document.createElement('span'); e.className = 'etiqueta-act'; e.textContent = 'Actualizado'; a.querySelector('b').appendChild(e); }
      });
    } else {
      var d = m.documentos[doc]; if (!d) return;
      barra.className += reciente(d.actualizado) ? '' : ' viejo';
      barra.innerHTML = '<b>' + (reciente(d.actualizado) ? 'Datos actualizados' : 'Última actualización') + ': ' + fmt(d.actualizado) + '</b>';
    }
    document.body.insertBefore(barra, document.body.firstChild);
  }).catch(function () { /* sin registro: no se muestra nada */ });
})();
