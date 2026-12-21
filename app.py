from pathlib import Path
import json
import time
import urllib.parse
import urllib.request
import streamlit as st
import streamlit.components.v1 as components

TITULO_PORTAL = "FORMACIÓN AZENTIS LA RED"
LOGO_FILENAME = "AZENTIS-SIN-FONDO.png"

DEFAULT_GOOGLE_SCRIPT_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbymSsID4eT_e-1cJRtDOHk6LOYww7HdLkjQU02ie6npsLWh9p7KqPBVuW03kHNJVbwOXA/exec"
)
try:
    GOOGLE_SCRIPT_URL = st.secrets.get("GOOGLE_SCRIPT_URL", DEFAULT_GOOGLE_SCRIPT_URL)
except Exception:
    GOOGLE_SCRIPT_URL = DEFAULT_GOOGLE_SCRIPT_URL

COMPANEROS = [
    "Carlos Alías",
    "Raúl",
    "Carlos Díaz",
    "M. José",
    "David",
    "Daniel Rivas",
    "Álvaro",
    "Andreu",
    "J.A. Lara",
    "J.A. Vega",
    "Samuel",
    "Sergio",
]
OPCION_OTRO = "Otro (escribir nombre)"

_logo_file = Path(LOGO_FILENAME)
_page_icon = str(_logo_file) if _logo_file.exists() else "📦"

st.set_page_config(
    page_title=TITULO_PORTAL,
    page_icon=_page_icon,
    layout="wide",
    initial_sidebar_state="collapsed",
)

MODULOS = [
    {
        "id": "registro_actividad",
        "codigo": "MOD-01",
        "titulo": "VIDEOTUTORIAL APP REGISTRO DE ACTIVIDAD",
        "subtitulo": "Lanzaderas · Clientes · Producción · Reubicaciones/Compactaciones/NCT's · Preparación · Correo · Incidencias",
        "estado": "Activo",
        "lecciones": [
            {"id": "1", "titulo": "1. Registro de Lanzaderas", "tipo": "vimeo", "url": "1257129683"},
            {"id": "2", "titulo": "2. Registro Cargas de Cliente", "tipo": "vimeo", "url": "1257129667"},
            {"id": "3", "titulo": "3. Registro Producción", "tipo": "vimeo", "url": "1257129684"},
            {"id": "4", "titulo": "4. Registro Reubicaciones, compactaciones y NCT’s", "tipo": "vimeo", "url": "1257129694"},
            {"id": "5", "titulo": "5. Registro Preparación de cargas", "tipo": "vimeo", "url": "1257129668"},
            {"id": "6", "titulo": "6. Enviar Correo", "tipo": "vimeo", "url": "1257129669"},
            {"id": "7", "titulo": "7. Incidencias", "tipo": "vimeo", "url": "1257129671"},
        ],
    },
    {
        "id": "reubicaciones_sap",
        "codigo": "MOD-02",
        "titulo": "VIDEOTUTORIAL CONSULTAR REUBICACIONES EN SAP",
        "subtitulo": "Consulta · Monitor · Filtros · Recuento y Excel · Envío por correo",
        "estado": "Activo",
        "lecciones": [
            {"id": "1", "titulo": "1. Consultar reubicaciones", "tipo": "vimeo", "url": "1257130102"},
            {"id": "2", "titulo": "2. Seleccionar Monitor", "tipo": "vimeo", "url": "1257130137"},
            {"id": "3", "titulo": "3. Aplicar Filtros", "tipo": "vimeo", "url": "1257130100"},
            {"id": "4", "titulo": "4. Recuento, copiar y pegar en Excel", "tipo": "vimeo", "url": "1257130099"},
            {"id": "5", "titulo": "5. Enviar Excel por Correo", "tipo": "vimeo", "url": "1257130101"},
        ],
    },
]


def _post_sheets(payload: dict) -> bool:
    if not GOOGLE_SCRIPT_URL:
        return False
    data_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        GOOGLE_SCRIPT_URL,
        data=data_bytes,
        headers={"Content-Type": "text/plain;charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
            return resp.status in (200, 201, 204) and ("false" not in body.lower() or "ok" in body.lower())
    except Exception:
        return False


def _registrar_en_sheets(evento: str, modulo: str = "", leccion: str = "", segundos: float = 0) -> None:
    usuario = st.session_state.get("usuario", "").strip()
    seg = round(max(segundos, 0), 1)
    if not usuario or seg < 2:
        return
    _post_sheets({
        "nombre": usuario,
        "evento": evento,
        "modulo": modulo,
        "leccion": leccion,
        "segundos": seg,
    })


def _cargar_progreso_sheets(usuario: str) -> set[str]:
    if not GOOGLE_SCRIPT_URL or not usuario:
        return set()
    url = f"{GOOGLE_SCRIPT_URL}?nombre={urllib.parse.quote(usuario)}"
    try:
        with urllib.request.urlopen(url, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("ok"):
                return {str(x).strip() for x in data.get("completadas", []) if str(x).strip()}
    except Exception:
        pass
    return set()


def _guardar_progreso_sheets(usuario: str, completadas: set[str]) -> None:
    usuario = (usuario or "").strip()
    if not usuario:
        return
    _post_sheets({
        "tipo": "PROGRESO",
        "nombre": usuario,
        "completadas": sorted(completadas),
    })


def _marcar_leccion_completada(usuario: str, clave: str) -> None:
    usuario = (usuario or "").strip()
    clave = (clave or "").strip()
    if not clave:
        return
    st.session_state.completadas.add(clave)
    st.session_state.aviso_completada = clave
    if usuario:
        _guardar_progreso_sheets(usuario, st.session_state.completadas)


def _cerrar_tiempo_leccion_actual(evento: str = "TIEMPO_LECCION") -> None:
    inicio_lec = st.session_state.get("inicio_leccion_ts")
    info_lec = st.session_state.get("leccion_activa_info")
    if inicio_lec and info_lec:
        elapsed = time.time() - inicio_lec
        if elapsed >= 2:
            _registrar_en_sheets(evento, info_lec[0], info_lec[1], elapsed)
    st.session_state.inicio_leccion_ts = None
    st.session_state.leccion_activa_info = None


def _instalar_tracker_navegador(
    usuario: str,
    vista: str,
    modulo_titulo: str,
    leccion_titulo: str,
    completadas: set[str],
) -> None:
    if not usuario or not GOOGLE_SCRIPT_URL:
        return
    payload_base = json.dumps({
        "usuario": usuario,
        "url": GOOGLE_SCRIPT_URL,
        "vista": vista,
        "modulo": modulo_titulo,
        "leccion": leccion_titulo,
        "completadas": sorted(completadas),
    })
    components.html(
        f"""
        <script>
            (function() {{
                const cfg = {payload_base};
                const parentWin = window.parent;
                const doc = parentWin.document;
                const STORAGE_KEY = "azentis_tracker_state";

                function progKey(nombre) {{
                    return "azentis_prog_" + encodeURIComponent(nombre);
                }}

                try {{
                    const prevLocal = JSON.parse(parentWin.localStorage.getItem(progKey(cfg.usuario)) || "[]");
                    const merged = Array.from(new Set([
                        ...(Array.isArray(prevLocal) ? prevLocal : []),
                        ...(Array.isArray(cfg.completadas) ? cfg.completadas : [])
                    ])).sort();
                    parentWin.localStorage.setItem(progKey(cfg.usuario), JSON.stringify(merged));
                }} catch (e) {{}}

                function loadState() {{
                    try {{
                        return JSON.parse(parentWin.sessionStorage.getItem(STORAGE_KEY) || "null");
                    }} catch (e) {{ return null; }}
                }}
                function saveState(st) {{
                    try {{
                        parentWin.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(st));
                    }} catch (e) {{}}
                }}

                const now = Date.now();
                let state = loadState();
                if (!state || state.usuario !== cfg.usuario) {{
                    state = {{
                        usuario: cfg.usuario,
                        lastTick: now,
                        accumSec: 0,
                        vista: cfg.vista,
                        modulo: cfg.modulo,
                        leccion: cfg.leccion
                    }};
                }} else {{
                    const delta = doc.hidden ? 0 : Math.max(0, (now - state.lastTick) / 1000);
                    state.accumSec += delta;
                    state.vista = cfg.vista;
                    state.modulo = cfg.modulo;
                    state.leccion = cfg.leccion;
                    state.lastTick = now;
                }}
                saveState(state);

                function enviar(nombre, evento, modulo, leccion, segundos) {{
                    if (segundos < 2) return;
                    const body = JSON.stringify({{
                        nombre: nombre,
                        evento: evento,
                        modulo: modulo || "",
                        leccion: leccion || "",
                        segundos: Math.round(segundos * 10) / 10
                    }});
                    try {{
                        fetch(cfg.url, {{
                            method: "POST",
                            mode: "no-cors",
                            keepalive: true,
                            headers: {{ "Content-Type": "text/plain;charset=UTF-8" }},
                            body: body
                        }}).catch(function() {{}});
                    }} catch (e) {{}}
                }}

                function guardarProgresoBackup(nombre, clave) {{
                    try {{
                        const key = progKey(nombre);
                        const prev = JSON.parse(parentWin.localStorage.getItem(key) || "[]");
                        const setProg = new Set(Array.isArray(prev) ? prev : []);
                        setProg.add(clave);
                        const arr = Array.from(setProg).sort();
                        parentWin.localStorage.setItem(key, JSON.stringify(arr));
                        fetch(cfg.url, {{
                            method: "POST",
                            mode: "no-cors",
                            keepalive: true,
                            headers: {{ "Content-Type": "text/plain;charset=UTF-8" }},
                            body: JSON.stringify({{
                                tipo: "PROGRESO",
                                nombre: nombre,
                                completadas: arr
                            }})
                        }}).catch(function() {{}});
                    }} catch (e) {{}}
                }}

                function dispararRerunStreamlit(activeUser, clave) {{
                    try {{
                        const btns = Array.from(doc.querySelectorAll("button"));
                        const syncBtn = btns.find(function(b) {{
                            return (b.innerText || "").indexOf("__SYNC_ENDED__") !== -1;
                        }});
                        if (syncBtn) {{
                            parentWin.__azentisPendingEndedKey = clave;
                            syncBtn.click();
                            return;
                        }}
                    }} catch (e) {{}}

                    try {{
                        const u = new URL(parentWin.location.href);
                        u.searchParams.set("u", activeUser);
                        u.searchParams.set("ended_lesson", clave);
                        parentWin.location.replace(u.toString());
                    }} catch (e) {{}}
                }}

                function flush(evento) {{
                    const cur = loadState();
                    if (!cur || !cur.usuario) return;
                    const t = Date.now();
                    const delta = doc.hidden ? 0 : Math.max(0, (t - cur.lastTick) / 1000);
                    const total = cur.accumSec + delta;
                    cur.lastTick = t;
                    cur.accumSec = 0;
                    saveState(cur);
                    if (total >= 2) {{
                        enviar(cur.usuario, evento, cur.modulo, cur.leccion, total);
                    }}
                }}

                parentWin.__azentisCurrentUser = cfg.usuario;

                if (!parentWin.__azentisTrackerBound) {{
                    parentWin.__azentisTrackerBound = true;

                    parentWin.addEventListener("message", function(ev) {{
                        const d = ev && ev.data;
                        if (!d || d.type !== "AZENTIS_VIMEO_ENDED" || !d.clave) return;
                        const activeUser = parentWin.__azentisCurrentUser || cfg.usuario;
                        const guardKey = "azentis_ended_sent_" + activeUser + "_" + d.clave;
                        try {{
                            if (parentWin.sessionStorage.getItem(guardKey) === "1") return;
                            parentWin.sessionStorage.setItem(guardKey, "1");
                        }} catch (e) {{}}

                        guardarProgresoBackup(activeUser, d.clave);
                        dispararRerunStreamlit(activeUser, d.clave);
                    }});

                    doc.addEventListener("visibilitychange", function() {{
                        if (doc.hidden) {{
                            flush("OCULTA_O_SALIO_APP");
                        }} else {{
                            const cur = loadState();
                            if (cur) {{
                                cur.lastTick = Date.now();
                                saveState(cur);
                            }}
                        }}
                    }});

                    parentWin.addEventListener("pagehide", function() {{
                        flush("CIERRE_O_SALIDA_NAVEGADOR");
                    }});
                    parentWin.addEventListener("beforeunload", function() {{
                        flush("CIERRE_O_SALIDA_NAVEGADOR");
                    }});

                    setInterval(function() {{
                        if (doc.hidden) return;
                        const cur = loadState();
                        if (!cur || !cur.usuario) return;
                        const t = Date.now();
                        const delta = Math.max(0, (t - cur.lastTick) / 1000);
                        cur.accumSec += delta;
                        cur.lastTick = t;
                        if (cur.accumSec >= 30) {{
                            const seg = cur.accumSec;
                            cur.accumSec = 0;
                            saveState(cur);
                            enviar(cur.usuario, "HEARTBEAT_30S", cur.modulo, cur.leccion, seg);
                        }} else {{
                            saveState(cur);
                        }}
                    }}, 30000);
                }}
            }})();
        </script>
        """,
        height=0,
    )


st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', system-ui, -apple-system, sans-serif;
            -webkit-tap-highlight-color: transparent;
        }

        [data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapseButton"] {
            display: none !important;
        }

        .stApp {
            background:
                radial-gradient(circle at 10% 6%, rgba(14, 165, 233, 0.14), transparent 36%),
                radial-gradient(circle at 90% 15%, rgba(2, 132, 199, 0.10), transparent 34%),
                linear-gradient(180deg, #eef2f7 0%, #e4ebf3 55%, #edf2f7 100%);
            color: #0f172a;
        }

        .block-container {
            max-width: 1180px;
            padding-top: 5.5rem;
            padding-bottom: 8.5rem;
        }

        [data-testid="stHorizontalBlock"] {
            gap: 1.15rem;
            margin-bottom: 0.9rem;
        }

        .fixed-nav-bar {
            position: fixed;
            top: 3.85rem;
            left: 1rem;
            z-index: 999999;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(255, 255, 255, 0.98);
            backdrop-filter: blur(12px);
            border: 1.5px solid #0284c7;
            border-radius: 14px;
            padding: 6px 10px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.16);
        }
        .fixed-nav-btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
            min-height: 36px;
            padding: 0 12px;
            border-radius: 10px;
            font-size: 0.9rem;
            font-weight: 700;
            text-decoration: none !important;
            color: #0f172a !important;
            background: #f0f9ff;
            border: 1px solid #bae6fd;
            transition: background 0.15s ease, transform 0.15s ease;
        }
        .fixed-nav-btn:hover {
            background: #0284c7;
            color: #ffffff !important;
            transform: translateY(-1px);
        }

        .portal-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 22px;
            padding: 20px 26px;
            border-radius: 22px;
            background: rgba(255, 255, 255, 0.92);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(15, 23, 42, 0.10);
            box-shadow: 0 16px 36px rgba(15, 23, 42, 0.08);
            margin-bottom: 2.0rem;
        }
        .portal-eyebrow {
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            color: #0284c7;
            margin-bottom: 5px;
        }
        .portal-title {
            font-size: clamp(1.35rem, 3.0vw, 2.25rem);
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #0f172a;
            margin: 0;
            line-height: 1.12;
        }
        .portal-chip {
            padding: 7px 13px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            color: #0369a1;
            background: #e0f2fe;
            border: 1px solid #bae6fd;
            white-space: nowrap;
        }

        .access-shell {
            background: rgba(255, 255, 255, 0.90);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(15, 23, 42, 0.10);
            border-radius: 24px;
            padding: 26px;
            box-shadow: 0 18px 42px rgba(15, 23, 42, 0.08);
            margin-bottom: 1.6rem;
        }
        .login-card {
            max-width: 460px;
            margin: 1.25rem auto 1.15rem auto;
            background: rgba(255, 255, 255, 0.94);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(15, 23, 42, 0.10);
            border-radius: 24px;
            padding: 26px 26px 24px 26px;
            box-shadow: 0 18px 42px rgba(15, 23, 42, 0.08);
        }
        .access-top {
            display: flex;
            flex-wrap: wrap;
            align-items: flex-end;
            justify-content: space-between;
            gap: 12px;
            padding-bottom: 16px;
            margin-bottom: 20px;
            border-bottom: 1px solid rgba(15, 23, 42, 0.10);
        }
        .access-heading {
            font-size: 1.5rem;
            font-weight: 800;
            color: #0f172a;
            margin: 0;
        }
        .access-desc {
            color: #475569;
            font-size: 0.93rem;
            margin: 4px 0 0 0;
        }

        .section-card {
            background: #ffffff;
            border: 1px solid rgba(2, 132, 199, 0.22);
            border-radius: 20px;
            padding: 22px 24px;
            margin-bottom: 1.0rem;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
            transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
        }
        .section-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 18px 34px rgba(15, 23, 42, 0.11);
            border-color: rgba(2, 132, 199, 0.45);
        }
        .section-meta {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 10px;
        }
        .section-code {
            font-size: 0.74rem;
            font-weight: 800;
            letter-spacing: 0.1em;
            color: #0284c7;
        }
        .section-badge {
            font-size: 0.72rem;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: 999px;
            background: #dcfce7;
            color: #15803d;
            border: 1px solid #86efac;
        }
        .section-title {
            font-size: 1.18rem;
            font-weight: 800;
            color: #0f172a;
            margin: 0 0 6px 0;
        }
        .section-sub {
            font-size: 0.88rem;
            color: #475569;
            margin: 0 0 12px 0;
        }

        .lesson-row {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 14px;
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 15px;
            padding: 14px 18px;
            margin-bottom: 0.75rem;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
        }
        .lesson-row.done {
            border-color: #4ade80;
            background: #f0fdf4;
        }
        .lesson-title {
            font-weight: 600;
            color: #0f172a;
            font-size: 0.96rem;
        }
        .lesson-tag {
            font-size: 0.78rem;
            color: #475569;
            white-space: nowrap;
        }

        .status-done-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 12px 16px;
            border-radius: 14px;
            background: #f0fdf4;
            border: 1px solid #86efac;
            color: #166534;
            font-size: 0.9rem;
            font-weight: 700;
            margin-bottom: 1rem;
        }
        .status-pending-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            padding: 12px 16px;
            border-radius: 14px;
            background: #f8fafc;
            border: 1px solid #cbd5e1;
            color: #334155;
            font-size: 0.89rem;
            font-weight: 600;
            margin-bottom: 1rem;
        }

        .player-shell {
            background: #ffffff;
            border: 1px solid #cbd5e1;
            border-radius: 20px;
            padding: 16px;
            box-shadow: 0 12px 28px rgba(15, 23, 42, 0.08);
            margin-bottom: 0.85rem;
        }

        .rotate-tip {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 11px 15px;
            border-radius: 14px;
            background: #f0f9ff;
            border: 1px solid #bae6fd;
            color: #0369a1;
            font-size: 0.88rem;
            font-weight: 600;
            margin-bottom: 1.15rem;
        }
        .rotate-icon {
            font-size: 1.15rem;
            line-height: 1;
            flex-shrink: 0;
        }

        .stButton > button,
        .stButton > button:focus,
        .stButton > button:focus-visible,
        .stButton > button:active {
            border-radius: 12px !important;
            font-weight: 700 !important;
            border: 1.5px solid #0284c7 !important;
            background: #ffffff !important;
            color: #0f172a !important;
            outline: none !important;
            box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06) !important;
            min-height: 42px !important;
        }
        .stButton > button[kind="primary"],
        .stButton > button[kind="primary"]:focus,
        .stButton > button[kind="primary"]:focus-visible,
        .stButton > button[kind="primary"]:active {
            background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%) !important;
            border: none !important;
            color: #ffffff !important;
            box-shadow: 0 8px 18px rgba(2, 132, 199, 0.24) !important;
        }

        /* Botón puente oculto para sincronizar fin de vídeo sin recargar toda la página */
        div[data-testid="stElementContainer"]:has(button:contains("__SYNC_ENDED__")),
        .sync-ended-anchor + div button {
            position: fixed !important;
            left: -9999px !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        .btn-flotante-arriba {
            position: fixed;
            bottom: 84px;
            right: 20px;
            width: 52px;
            height: 52px;
            border-radius: 50%;
            background: linear-gradient(135deg, #0284c7 0%, #0369a1 100%);
            color: #ffffff !important;
            text-decoration: none;
            font-size: 22px;
            font-weight: 800;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 10px 24px rgba(2, 132, 199, 0.38);
            border: 2px solid #ffffff;
            z-index: 999999;
            cursor: pointer;
        }

        .btn-flotante-salir {
            position: fixed;
            bottom: 148px;
            right: 20px;
            padding: 10px 14px;
            border-radius: 999px;
            background: #0f172a;
            color: #ffffff !important;
            text-decoration: none !important;
            font-size: 0.82rem;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.32);
            border: 2px solid #ffffff;
            z-index: 999999;
        }
        .btn-flotante-salir:hover {
            background: #dc2626;
        }

        @media (max-width: 680px) {
            .block-container {
                padding-top: 5.5rem;
            }
            .fixed-nav-bar {
                top: 3.75rem;
                left: 0.75rem;
            }
            .portal-banner {
                flex-direction: column;
                align-items: flex-start;
                padding: 18px;
                margin-bottom: 1.5rem;
            }
            .access-shell, .login-card {
                padding: 18px 16px;
                border-radius: 18px;
            }
            .btn-flotante-arriba {
                bottom: 78px;
                right: 16px;
                width: 50px;
                height: 50px;
            }
            .btn-flotante-salir {
                bottom: 140px;
                right: 16px;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def _extraer_vimeo_id(valor: str) -> str:
    valor = valor.strip().split("?")[0].rstrip("/")
    return valor.split("/")[-1]


def _render_logo() -> None:
    if _logo_file.exists():
        st.image(str(_logo_file), width=132)
    else:
        st.markdown(
            """
            <div style="
                padding: 10px 14px;
                border-radius: 12px;
                border: 1px dashed #94a3b8;
                color: #475569;
                font-size: 0.78rem;
            ">
                AZENTIS-SIN-FONDO.png
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_header() -> None:
    st.markdown('<div id="top-portal"></div><div class="portal-banner">', unsafe_allow_html=True)
    col_logo, col_title, col_chip = st.columns([1.3, 5.5, 2], gap="large", vertical_alignment="center")
    with col_logo:
        _render_logo()
    with col_title:
        st.markdown(
            f"""
            <div class="portal-eyebrow">Azentis Logística</div>
            <h1 class="portal-title">{TITULO_PORTAL}</h1>
            """,
            unsafe_allow_html=True,
        )
    with col_chip:
        usuario = st.session_state.get("usuario")
        total_lecciones = sum(len(m["lecciones"]) for m in MODULOS)
        chip_txt = f"👤 {usuario}" if usuario else f"{len(MODULOS)} secciones · {total_lecciones} vídeos"
        st.markdown(
            f'<div style="text-align:right;"><span class="portal-chip">{chip_txt}</span></div>',
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


def _render_botones_flotantes(mostrar_salir: bool) -> None:
    salir_html = ""
    if mostrar_salir:
        usuario_q = urllib.parse.quote(st.session_state.get("usuario", ""))
        salir_href = f"?nav=logout&u={usuario_q}"
        salir_html = (
            f'<a href="{salir_href}" target="_self" class="btn-flotante-salir" '
            f'title="Finalizar sesión">🚪 Finalizar sesión</a>'
        )
    st.markdown(
        f"""
        {salir_html}
        <a href="#top-portal" id="btn-ir-arriba" class="btn-flotante-arriba" title="Volver arriba" aria-label="Volver arriba">↑</a>
        <script>
            (function() {{
                const btn = document.getElementById("btn-ir-arriba");
                if (!btn) return;
                btn.addEventListener("click", function(e) {{
                    e.preventDefault();
                    const targets = [
                        document.querySelector('[data-testid="stAppViewContainer"]'),
                        document.querySelector('section.main'),
                        document.scrollingElement,
                        document.documentElement,
                        document.body
                    ];
                    targets.forEach(function(el) {{
                        if (el && typeof el.scrollTo === "function") {{
                            el.scrollTo({{ top: 0, behavior: "smooth" }});
                        }}
                    }});
                    window.scrollTo({{ top: 0, behavior: "smooth" }});
                }});
            }})();
        </script>
        """,
        unsafe_allow_html=True,
    )


def _render_video_vimeo(url: str, clave_leccion: str) -> None:
    vimeo_id = _extraer_vimeo_id(url)
    if not vimeo_id:
        st.info("Este vídeo aún no tiene enlace configurado.")
        return

    embed_url = f"https://player.vimeo.com/video/{vimeo_id}?api=1&playsinline=1"
    html = f"""
    <div id="vimeo-wrap-{vimeo_id}" style="position:relative;border-radius:12px;overflow:hidden;">
        <iframe
            id="vimeo-frame-{vimeo_id}"
            src="{embed_url}"
            width="100%"
            height="315"
            frameborder="0"
            allow="autoplay; fullscreen; picture-in-picture"
            allowfullscreen
            style="border-radius:12px;"
        ></iframe>
    </div>
    <script src="https://player.vimeo.com/api/player.js"></script>
    <script>
        (function() {{
            const iframe = document.getElementById("vimeo-frame-{vimeo_id}");
            const clave = "{clave_leccion}";
            let notified = false;

            function dispararFin() {{
                if (notified) return;
                notified = true;
                try {{
                    window.parent.postMessage({{ type: "AZENTIS_VIMEO_ENDED", clave: clave }}, "*");
                }} catch (e) {{}}
            }}

            window.addEventListener("message", function(ev) {{
                let data = ev.data;
                if (typeof data === "string") {{
                    try {{ data = JSON.parse(data); }} catch (e) {{ return; }}
                }}
                if (!data) return;
                const evName = data.event || (data.data && data.data.event);
                const pct = data.data && typeof data.data.percent === "number" ? data.data.percent : 0;
                if (evName === "finish" || evName === "ended" || pct >= 0.99) {{
                    dispararFin();
                }}
            }});

            if (iframe && typeof Vimeo !== "undefined") {{
                try {{
                    const player = new Vimeo.Player(iframe);
                    player.ready().then(function() {{
                        player.on("ended", dispararFin);
                        player.on("timeupdate", function(info) {{
                            if (info && typeof info.percent === "number" && info.percent >= 0.99) {{
                                dispararFin();
                            }}
                        }});
                    }}).catch(function() {{}});
                }} catch (e) {{}}
            }}
        }})();
    </script>
    """
    st.markdown('<div class="player-shell">', unsafe_allow_html=True)
    components.html(html, height=330)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="rotate-tip" role="note">
            <span class="rotate-icon" aria-hidden="true">🔄</span>
            <span>Recomendación: activa la rotación automática del teléfono para ver el vídeo en pantalla completa.</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _init_state() -> None:
    st.session_state.setdefault("usuario", "")
    st.session_state.setdefault("progreso_cargado_para", "")
    st.session_state.setdefault("inicio_leccion_ts", None)
    st.session_state.setdefault("leccion_activa_info", None)
    st.session_state.setdefault("vista", "inicio")
    st.session_state.setdefault("modulo_idx", 0)
    st.session_state.setdefault("leccion_idx", 0)
    st.session_state.setdefault("completadas", set())
    st.session_state.setdefault("aviso_completada", "")


def _sincronizar_usuario_y_progreso(usuario: str) -> None:
    usuario = usuario.strip()
    st.session_state.usuario = usuario
    st.query_params["u"] = usuario
    if st.session_state.progreso_cargado_para != usuario:
        cargadas = _cargar_progreso_sheets(usuario)
        st.session_state.completadas = set(st.session_state.completadas) | cargadas
        st.session_state.progreso_cargado_para = usuario


def _consumir_navegacion_y_eventos() -> None:
    u_param = st.query_params.get("u", "").strip()
    if u_param and not st.session_state.get("usuario"):
        _sincronizar_usuario_y_progreso(u_param)

    nav = st.query_params.get("nav")
    if nav in ("back", "home", "logout"):
        if nav == "logout":
            usuario_saliente = st.session_state.get("usuario", "") or u_param
            _cerrar_tiempo_leccion_actual("SALIDA_SESION")
            _guardar_progreso_sheets(usuario_saliente, st.session_state.completadas)
            st.session_state.usuario = ""
            st.session_state.progreso_cargado_para = ""
            st.session_state.vista = "inicio"
            st.session_state.completadas = set()
            st.session_state.aviso_completada = ""
            st.query_params.clear()
            st.rerun()

        if u_param:
            _sincronizar_usuario_y_progreso(u_param)

        vista_actual = st.session_state.get("vista", "inicio")
        if vista_actual == "leccion":
            _cerrar_tiempo_leccion_actual("CAMBIO_VISTA")

        modulo_actual = st.session_state.get("modulo_idx", 0)
        if nav == "home":
            st.session_state.vista = "inicio"
        elif nav == "back":
            st.session_state.vista = "modulo" if vista_actual == "leccion" else "inicio"
            st.session_state.modulo_idx = modulo_actual
        st.query_params.pop("nav", None)
        st.rerun()

    ended_key = st.query_params.get("ended_lesson")
    if ended_key:
        usuario_act = st.session_state.get("usuario", "") or u_param
        if usuario_act:
            _sincronizar_usuario_y_progreso(usuario_act)
        if ":" in ended_key:
            mod_id_ended, lec_id_ended = ended_key.split(":", 1)
            for m_i, mod_item in enumerate(MODULOS):
                if mod_item["id"] == mod_id_ended:
                    st.session_state.modulo_idx = m_i
                    for l_i, lec_item in enumerate(mod_item["lecciones"]):
                        if str(lec_item["id"]) == str(lec_id_ended):
                            st.session_state.leccion_idx = l_i
                            st.session_state.vista = "leccion"
                            break
                    break
        _marcar_leccion_completada(usuario_act, ended_key)
        st.query_params.pop("ended_lesson", None)
        st.rerun()


def _ir_a_vista(vista: str, modulo_idx: int | None = None, leccion_idx: int | None = None) -> None:
    if st.session_state.get("vista") == "leccion":
        _cerrar_tiempo_leccion_actual("CAMBIO_LECCION")
    st.session_state.vista = vista
    if modulo_idx is not None:
        st.session_state.modulo_idx = modulo_idx
    if leccion_idx is not None:
        st.session_state.leccion_idx = leccion_idx
    st.rerun()


def _render_barra_fija_nav(vista_actual: str) -> None:
    if vista_actual == "inicio":
        return

    u_q = urllib.parse.quote(st.session_state.get("usuario", ""))
    back_href = f"?nav=back&u={u_q}"
    home_href = f"?nav=home&u={u_q}"
    st.markdown(
        f"""
        <div class="fixed-nav-bar" role="navigation" aria-label="Navegación fija">
            <a class="fixed-nav-btn" href="{back_href}" target="_self" title="Volver atrás">←</a>
            <a class="fixed-nav-btn" href="{home_href}" target="_self" title="Volver al inicio">🏠 Inicio</a>
        </div>
        """,
        unsafe_allow_html=True,
    )


_init_state()
_consumir_navegacion_y_eventos()

if not st.session_state.usuario:
    _render_header()
    _, col_login, _ = st.columns([1, 1.4, 1])
    with col_login:
        st.markdown(
            """
            <div class="login-card">
                <div class="portal-eyebrow">Registro de asistencia</div>
                <h2 class="access-heading" style="margin-bottom:6px;">Identifícate para acceder</h2>
                <p class="access-desc" style="margin-bottom:0;">
                    Selecciona tu nombre en la lista o escribe el tuyo para registrar tu tiempo y progreso.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)

        opciones = ["-- Selecciona tu nombre --"] + COMPANEROS + [OPCION_OTRO]
        seleccion = st.selectbox("Nombre", opciones, label_visibility="collapsed")
        nombre_final = ""
        if seleccion == OPCION_OTRO:
            nombre_final = st.text_input("Escribe tu nombre y apellido", placeholder="Ej: Juan Pérez").strip()
        elif seleccion != "-- Selecciona tu nombre --":
            nombre_final = seleccion

        if st.button("Entrar a la formación", type="primary", use_container_width=True):
            if nombre_final:
                _sincronizar_usuario_y_progreso(nombre_final)
                st.rerun()
            else:
                st.warning("Por favor, selecciona o escribe tu nombre antes de entrar.")

    _render_botones_flotantes(mostrar_salir=False)
    st.stop()

vista = st.session_state.vista
modulo_idx = min(max(st.session_state.modulo_idx, 0), len(MODULOS) - 1)
modulo = MODULOS[modulo_idx]
lecciones = modulo["lecciones"]
leccion_idx = min(max(st.session_state.leccion_idx, 0), len(lecciones) - 1)

_mod_tracker = "" if vista == "inicio" else modulo["titulo"]
_lec_tracker = lecciones[leccion_idx]["titulo"] if vista == "leccion" else ""
_instalar_tracker_navegador(
    st.session_state.usuario,
    vista,
    _mod_tracker,
    _lec_tracker,
    st.session_state.completadas,
)

# Botón puente oculto para sincronizar cuando el JS detecta fin de vídeo
st.markdown('<span class="sync-ended-anchor"></span>', unsafe_allow_html=True)
if st.button("__SYNC_ENDED__", key="btn_sync_ended"):
    clave_activa = f"{modulo['id']}:{lecciones[leccion_idx]['id']}"
    _marcar_leccion_completada(st.session_state.usuario, clave_activa)
    st.rerun()

total_lecciones = sum(len(m["lecciones"]) for m in MODULOS)
hechas_total = len(st.session_state.completadas)

_render_barra_fija_nav(vista)
_render_header()

if vista == "inicio":
    st.markdown(
        f"""
        <div class="access-shell">
            <div class="access-top">
                <div>
                    <div class="portal-eyebrow">Azentis Logística</div>
                    <h2 class="access-heading">Acceder a la formación</h2>
                    <p class="access-desc">Elige una sección operativa para abrir su temario y reproducir los vídeos.</p>
                </div>
                <span class="portal-chip">Progreso global: {hechas_total}/{total_lecciones}</span>
            </div>
        """,
        unsafe_allow_html=True,
    )

    cols_mod = st.columns(2, gap="large")
    for idx, mod in enumerate(MODULOS):
        hechas_mod = sum(
            1 for lec in mod["lecciones"] if f"{mod['id']}:{lec['id']}" in st.session_state.completadas
        )
        with cols_mod[idx % 2]:
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="section-meta">
                        <span class="section-code">{mod['codigo']}</span>
                        <span class="section-badge">{mod['estado']}</span>
                    </div>
                    <h3 class="section-title">{mod['titulo']}</h3>
                    <p class="section-sub">{mod['subtitulo']}</p>
                    <div style="font-size:0.84rem; color:#334155; font-weight:600; margin-bottom:10px;">
                        {len(mod['lecciones'])} vídeos · {hechas_mod} revisados
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(
                f"Abrir {mod['titulo']}",
                key=f"btn_abrir_{idx}",
                type="primary",
                use_container_width=True,
            ):
                _ir_a_vista("modulo", modulo_idx=idx)

    st.markdown("</div>", unsafe_allow_html=True)

elif vista == "modulo":
    hechas_mod = sum(
        1 for lec in lecciones if f"{modulo['id']}:{lec['id']}" in st.session_state.completadas
    )

    st.progress(hechas_mod / max(len(lecciones), 1), text=f"{modulo['titulo']} · {hechas_mod}/{len(lecciones)} vídeos revisados")

    st.markdown(
        f"""
        <div class="access-shell" style="margin-top:1.1rem;">
            <div class="access-top">
                <div>
                    <div class="portal-eyebrow">{modulo['codigo']} · Temario</div>
                    <h2 class="access-heading">{modulo['titulo']}</h2>
                    <p class="access-desc">{modulo['subtitulo']}</p>
                </div>
                <span class="portal-chip">{len(lecciones)} vídeos</span>
            </div>
        """,
        unsafe_allow_html=True,
    )

    for l_i, lec in enumerate(lecciones):
        clave = f"{modulo['id']}:{lec['id']}"
        hecho = clave in st.session_state.completadas
        row_cls = "lesson-row done" if hecho else "lesson-row"
        col_row, col_go = st.columns([5.8, 1.4], gap="medium", vertical_alignment="center")
        with col_row:
            estado_lbl = "Revisado" if hecho else "Vídeo"
            st.markdown(
                f"""
                <div class="{row_cls}">
                    <span class="lesson-title">{lec['titulo']}</span>
                    <span class="lesson-tag">{estado_lbl}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_go:
            if st.button("Ver", key=f"btn_ver_{l_i}", use_container_width=True):
                _ir_a_vista("leccion", modulo_idx=modulo_idx, leccion_idx=l_i)

    st.markdown("</div>", unsafe_allow_html=True)

elif vista == "leccion":
    leccion = lecciones[leccion_idx]
    clave = f"{modulo['id']}:{leccion['id']}"
    esta_revisado = clave in st.session_state.completadas

    if st.session_state.leccion_activa_info != (modulo["titulo"], leccion["titulo"]):
        st.session_state.inicio_leccion_ts = time.time()
        st.session_state.leccion_activa_info = (modulo["titulo"], leccion["titulo"])

    st.markdown(
        f"""
        <div class="access-shell">
            <div class="portal-eyebrow">{modulo['titulo']} · Vídeo {leccion_idx + 1} de {len(lecciones)}</div>
            <h2 class="access-heading" style="margin-bottom:16px;">{leccion['titulo']}</h2>
        """,
        unsafe_allow_html=True,
    )

    _render_video_vimeo(leccion["url"], clave)

    if esta_revisado:
        detalle = "Guardado en Google Sheets" if st.session_state.aviso_completada == clave else "Completado"
        st.markdown(
            f'<div class="status-done-banner"><span>✓ Vídeo marcado como revisado</span><span>{detalle}</span></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="status-pending-banner"><span>Pendiente de completar</span><span>Se marcará automáticamente al terminar el vídeo</span></div>',
            unsafe_allow_html=True,
        )
        if st.button("Confirmar que he terminado el vídeo", key=f"btn_confirm_{clave}", use_container_width=True):
            _marcar_leccion_completada(st.session_state.usuario, clave)
            st.rerun()

    p_col, n_col = st.columns(2, gap="large")
    with p_col:
        if st.button("← Anterior", key="btn_prev", disabled=(leccion_idx == 0), use_container_width=True):
            _ir_a_vista("leccion", modulo_idx=modulo_idx, leccion_idx=leccion_idx - 1)
    with n_col:
        if st.button(
            "Siguiente →",
            key="btn_next",
            type="primary",
            disabled=(leccion_idx >= len(lecciones) - 1),
            use_container_width=True,
        ):
            _ir_a_vista("leccion", modulo_idx=modulo_idx, leccion_idx=leccion_idx + 1)

    st.markdown("</div>", unsafe_allow_html=True)

_render_botones_flotantes(mostrar_salir=True)
