"""Lógica compartida de scraping del verificador oficial (Livewire 3).
Usada por api/verificar.py (Vercel) y servidor.py (local). Solo biblioteca estándar.
"""
import html
import http.cookiejar
import json
import re
import threading
import time
import urllib.request

BASE = "https://verifica.ipelc.gob.bo"
UA = "Mozilla/5.0 (compatible; VerificadorDemo/1.0)"
TIMEOUT = 8  # Vercel Hobby corta funciones a ~10 s
CACHE_TTL = 300

# Límite por IP: LIMITE consultas cada VENTANA segundos.
LIMITE = 10
VENTANA = 60

_cache = {}
_hits = {}
_lock = threading.Lock()


def limite_excedido(ip):
    """True si la IP superó el límite. Memoria por instancia (mejor esfuerzo en serverless)."""
    ahora = time.time()
    with _lock:
        recientes = [t for t in _hits.get(ip, []) if ahora - t < VENTANA]
        if len(recientes) >= LIMITE:
            _hits[ip] = recientes
            return True
        recientes.append(ahora)
        _hits[ip] = recientes
        if len(_hits) > 5000:  # evita crecimiento sin fin
            for k in [k for k, v in _hits.items() if not v or ahora - v[-1] >= VENTANA]:
                _hits.pop(k, None)
        return False


def _unwrap(v):
    if isinstance(v, list):
        if len(v) == 2 and isinstance(v[1], dict) and "s" in v[1]:
            return _unwrap(v[0])
        return [_unwrap(x) for x in v]
    if isinstance(v, dict):
        return {k: _unwrap(x) for k, x in v.items() if k != "s"}
    return v


def consultar_oficial(codigo):
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", UA)]
    pagina = opener.open(BASE + "/", timeout=TIMEOUT).read().decode("utf-8", "replace")
    csrf = re.search(r'data-csrf="([^"]+)"', pagina)
    update_uri = re.search(r'data-update-uri="([^"]+)"', pagina)
    snapshot = None
    for s in re.findall(r'wire:snapshot="([^"]+)"', pagina):
        s = html.unescape(s)
        if '"certificate-verifier"' in s:
            snapshot = s
            break
    if not (csrf and snapshot):
        raise RuntimeError("No se pudo interpretar la página oficial (¿cambió su estructura?).")
    payload = {
        "_token": csrf.group(1),
        "components": [{
            "snapshot": snapshot,
            "updates": {"codigo": codigo},
            "calls": [{"path": "", "method": "buscar", "params": []}],
        }],
    }
    req = urllib.request.Request(
        BASE + (update_uri.group(1) if update_uri else "/livewire/update"),
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Livewire": "true",
            "X-CSRF-TOKEN": csrf.group(1),
            "Accept": "application/json",
            "Referer": BASE + "/",
            "User-Agent": UA,
        },
    )
    resp = json.loads(opener.open(req, timeout=TIMEOUT).read().decode("utf-8"))
    return _unwrap(json.loads(resp["components"][0]["snapshot"])["data"])


def normalizar(data, codigo):
    resultados = data.get("resultado") or []
    if isinstance(resultados, dict):
        resultados = [resultados]
    certs = []
    for r in resultados:
        if not isinstance(r, dict):
            continue
        d = r.get("data") or {}
        if isinstance(d, list):
            d = d[0] if d else {}
        certs.append({
            "codigo": d.get("codigocertificado") or codigo,
            "success": bool(r.get("success")),
            "veredicto": r.get("veredicto"),
            "tipo": r.get("tipo"),
            "es_curso": bool(r.get("es_curso")),
            "es_vigente": bool(r.get("es_vigente")),
            "mensaje_vigencia": r.get("mensaje_vigencia"),
            "firma": (data.get("token") or "")[:12] or None,
            "data": d,
            "origen": "oficial",
        })
    return {
        "ok": bool(certs),
        "certificados": certs,
        "error": data.get("error"),
        "errorTecnico": bool(data.get("errorTecnico")),
    }


def verificar(codigo):
    ahora = time.time()
    with _lock:
        hit = _cache.get(codigo)
        if hit and ahora - hit[0] < CACHE_TTL:
            return hit[1]
    out = normalizar(consultar_oficial(codigo), codigo)
    if not out["errorTecnico"]:
        with _lock:
            _cache[codigo] = (ahora, out)
    return out


def procesar(codigo, ip):
    """Devuelve (status_http, cuerpo_dict). Valida, limita por IP y consulta."""
    if not re.fullmatch(r"[\d\s\-]{3,30}", codigo or ""):
        return 400, {"ok": False, "error": "Código inválido."}
    if limite_excedido(ip):
        return 429, {"ok": False, "error": "Demasiadas consultas. Espere un minuto e inténtelo de nuevo."}
    try:
        return 200, verificar(codigo.strip())
    except Exception as e:  # noqa: BLE001
        return 502, {"ok": False, "error": "No se pudo contactar al verificador oficial: %s" % e}
