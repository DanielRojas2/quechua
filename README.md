# Verificador IPELC — Demo con datos JSON

Este proyecto replica la pantalla de consulta del verificador (`index.html`) usando datos de prueba locales, sin Livewire ni backend.

## Archivos

| Archivo | Descripción |
|---|---|
| `index.html` | Verificador funcional: formulario, búsqueda, resultado y protecciones. |
| `certificados.json` | Datos de prueba (5 certificados de ejemplo). |
| `assets/` | CSS y logos descargados para que la demo funcione sin conexión. |
| `verifica.html` | Página original de referencia. No se modificó. |
| `README.md` | Este archivo. |

## Cómo probarlo

### Opción 1: abrir directamente

Haga doble clic en `index.html`. Funciona sin servidor porque incluye un respaldo del JSON dentro del propio HTML.

> Si edita `certificados.json`, esos cambios **no** se verán al abrir con `file://`. Para eso use la opción 2.

### Opción 2: servidor local (recomendado si va a editar el JSON)

Desde la carpeta del proyecto:

```bash
python -m http.server 8000
```

Luego abra:

```text
http://localhost:8000/index.html
```

También puede probar una búsqueda directa por URL:

```text
http://localhost:8000/index.html?codigo=2695208315844
```

## Códigos de prueba

| Código | Resultado esperado |
|---|---|
| `2695208315844` | Válido, certificado de hablante, solo nivel oral. |
| `1002003004005` | Válido, certificado de curso, oral y escrito. |
| `5556667778889` | No vigente. |
| `1112223334445` | Anulado / no válido. |
| `7778889990001` | Válido, solo nivel escrito. |
| Cualquier otro | Mensaje de “no encontrado”. |

También se puede buscar por número de documento (C.I.).

## Protecciones incluidas

- Bloqueo de clic derecho.
- Bloqueo de `F12`, `Ctrl+Shift+I/J/C/K/E/M`, `Ctrl+U`, `Ctrl+S`, `Ctrl+P`.
- Bloqueo de copia, corte, arrastre y selección fuera de los campos de texto.
- Aviso al intentar imprimir y hoja de impresión con mensaje de “copia no autorizada”.
- Desenfoque de la página al perder el foco de la ventana.
- Detección heurística de DevTools acopladas (overlay de acceso restringido).
- Comprobación del dominio oficial (`verifica.ipelc.gob.bo`).

### Importante

Estas protecciones son **disuasorias y del lado del cliente**. No sustituyen la seguridad real:

- Un usuario con conocimientos puede desactivar JavaScript, modificar el HTML o capturar la pantalla.
- Para producción, el backend debe validar el certificado y firmar la respuesta; el frontend solo debe mostrar el resultado.
- Para impedir capturas o inspección real se necesitan controles del sistema operativo/navegador, no solo CSS/JS.

## Configuración rápida

Dentro de `index.html`, en el bloque `SECURITY`, puede activar o desactivar cada protección:

```js
const SECURITY = {
    blockContextMenu: true,
    blockDevtoolsKeys: true,
    detectDevtools: true,
    blurOnFocusLoss: true,
    blockCopy: true,
    printProtection: true
};
```

## Formato del JSON

```json
{
  "certificados": [
    {
      "codigo": "2695208315844",
      "success": true,
      "veredicto": "VALIDO",
      "tipo": "CERTIFICADO COMO HABLANTE DEL IDIOMA ORIGINARIO",
      "es_curso": false,
      "es_vigente": true,
      "mensaje_vigencia": null,
      "firma": "Y5wpBavp8OiA",
      "data": {
        "nombre": "NOMBRE COMPLETO",
        "nrodocumento": "7372771",
        "codigocertificado": "2695208315844",
        "idioma": "QUECHUA - TOMÁS KATARI-KURUSA LLAWI",
        "oral": "Intermedio",
        "escrito": "",
        "fechacertificado": "06-05-2026"
      }
    }
  ]
}
```

## Consulta real (web scraping)

Ejecute `python servidor.py` y abra http://localhost:8000/index.html. El buscador consulta primero el verificador oficial (verifica.ipelc.gob.bo) a traves de `/api/verificar?codigo=...` y, si no hay servidor o no hay resultado, usa los datos de prueba de `certificados.json`. Cada resultado indica su fuente (Oficial / Datos de prueba). Con doble clic en index.html (file://) solo funcionan los datos de prueba.

## Despliegue en Vercel

Subir la carpeta a Vercel (`vercel` o importar el repo). `api/verificar.py` es la funcion serverless (usa `api/_scraper.py`); `servidor.py` solo es para uso local. Limite por IP: 10 consultas/minuto (editar `LIMITE` y `VENTANA` en `api/_scraper.py`); el contador vive en memoria de cada instancia, por lo que es un limite de mejor esfuerzo.
