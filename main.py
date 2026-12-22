from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from filtros import evaluar_aviso, normalizar

BASE_URL = "https://www.boletinoficial.gob.ar"
DATA_DIR = Path("data")
TZ_AR = timezone(timedelta(hours=-3))

SECCIONES = {
    "primera": "https://www.boletinoficial.gob.ar/seccion/primera",
    "tercera": "https://www.boletinoficial.gob.ar/seccion/tercera",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
}

HEADINGS_IGNORAR_EXACTO = {
    "secciones",
    "busqueda",
    "cantidad de resultados",
    "sin resultados",
    "contrataciones",
    "legislacion y avisos oficiales",
    "ediciones anteriores",
    "primera seccion",
    "tercera seccion",
    "seguinos",
    "avisos",
    "aviso",
}

HEADINGS_IGNORAR_PREFIJO = (
    "cantidad de resultados",
    "contrataciones tercera seccion",
    "legislacion y avisos oficiales primera seccion",
    "busqueda avanzada",
)


@dataclass
class AvisoRaw:
    id_aviso: str
    seccion: str
    subseccion_bora: str
    organismo_emisor: str
    titulo: str
    url_oficial: str
    fecha_edicion: str = ""
    cuerpo: str = ""
    url_anexo_pdf: str | None = None


def _es_rubro_valido(tag) -> str | None:
    if tag.find_parent(["nav", "header", "footer", "aside"]):
        return None
    if tag.find(id="counterBusquedaRapTotal") or tag.find(id="sinResultados"):
        return None

    txt = re.sub(r"\s+", " ", tag.get_text(" ", strip=True)).strip()
    if len(txt) < 3:
        return None

    txt_n = normalizar(txt)
    if txt_n in HEADINGS_IGNORAR_EXACTO:
        return None
    if any(txt_n.startswith(p) for p in HEADINGS_IGNORAR_PREFIJO):
        return None
    return txt


def obtener_avisos_seccion(client: httpx.Client, seccion: str, url: str) -> list[AvisoRaw]:
    resp = client.get(url, timeout=30.0)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    avisos: list[AvisoRaw] = []
    vistos_en_pagina: set[str] = set()
    rubro_actual = ""
    patron_href = re.compile(rf"(?:^|boletinoficial\.gob\.ar)/detalleAviso/{seccion}/(\d+)/(\d{{8}})")

    for tag in soup.find_all(["h2", "h3", "h4", "h5", "a"]):
        if tag.name in ("h2", "h3", "h4", "h5"):
            nuevo_rubro = _es_rubro_valido(tag)
            if nuevo_rubro:
                rubro_actual = nuevo_rubro
            continue

        href = tag.get("href", "")
        match = patron_href.search(href)
        if not match:
            continue

        num_id, f_comp = match.group(1), match.group(2)
        id_aviso = f"{seccion}_{num_id}_{f_comp}"
        if id_aviso in vistos_en_pagina:
            continue
        vistos_en_pagina.add(id_aviso)

        partes = [t.strip() for t in tag.stripped_strings if t.strip()]
        if not partes:
            continue

        organismo = partes[0] if len(partes) > 1 else ""
        titulo = " — ".join(partes[1:]) if len(partes) > 1 else partes[0]
        fecha_iso = f"{f_comp[:4]}-{f_comp[4:6]}-{f_comp[6:]}"

        avisos.append(
            AvisoRaw(
                id_aviso=id_aviso,
                seccion=seccion,
                subseccion_bora=rubro_actual,
                organismo_emisor=organismo,
                titulo=titulo,
                url_oficial=urljoin(BASE_URL, href),
                fecha_edicion=fecha_iso,
            )
        )

    return avisos


def enriquecer_con_detalle(client: httpx.Client, aviso: AvisoRaw) -> None:
    time.sleep(0.15)
    try:
        resp = client.get(aviso.url_oficial, timeout=20.0)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"  [!] Sin detalle para {aviso.id_aviso}: {exc}")
        return

    soup = BeautifulSoup(resp.text, "html.parser")
    cont = (
        soup.select_one("#cuerpoDetalleAviso")
        or soup.select_one(".detalle-aviso")
        or soup.select_one("article")
        or soup.body
        or soup
    )

    for bad in cont.find_all(["script", "style", "noscript", "nav", "header", "footer", "aside"]):
        bad.decompose()

    for a in cont.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("#", "javascript:")):
            continue
        if urlparse(href).path.lower().endswith(".pdf"):
            aviso.url_anexo_pdf = urljoin(BASE_URL, href)
            break

    parrafos = [
        re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        for p in cont.find_all("p")
    ]
    parrafos = [p for p in parrafos if len(p) >= 15]
    texto = " ".join(parrafos) if parrafos else re.sub(r"\s+", " ", cont.get_text(" ", strip=True))
    if len(texto) >= 25:
        aviso.cuerpo = texto[:15000]


def avisos_demo(fecha_compacta: str) -> list[AvisoRaw]:
    fecha_iso = f"{fecha_compacta[:4]}-{fecha_compacta[4:6]}-{fecha_compacta[6:]}"
    return [
        AvisoRaw(
            id_aviso=f"primera_900001_{fecha_compacta}",
            seccion="primera",
            subseccion_bora="DECRETOS",
            organismo_emisor="MINISTERIO DE DEFENSA",
            titulo="Decreto 000/2026 — Aprobación de convenio técnico para Fuerza Aérea Argentina",
            cuerpo="Expediente EX-2026-00000001-APN-MD. Mejoras de infraestructura en Córdoba y El Palomar.",
            url_oficial=f"{BASE_URL}/seccion/primera",
            fecha_edicion=fecha_iso,
        ),
        AvisoRaw(
            id_aviso=f"primera_900002_{fecha_compacta}",
            seccion="primera",
            subseccion_bora="RESOLUCIONES SINTETIZADAS",
            organismo_emisor="CONAE",
            titulo="Resolución Sintetizada 000/2026 — Mantenimiento de estación terrena",
            cuerpo="Servicio vinculado a satélites de observación de la Tierra en Falda del Cañete.",
            url_oficial=f"{BASE_URL}/seccion/primera",
            fecha_edicion=fecha_iso,
        ),
        AvisoRaw(
            id_aviso=f"tercera_900005_{fecha_compacta}",
            seccion="tercera",
            subseccion_bora="SUMINISTROS - EFECTOS VARIOS",
            organismo_emisor="ESTADO MAYOR GENERAL DE LA ARMADA",
            titulo="Licitación Pública 000/2026 — Llamado para adquisición de repuestos navales",
            cuerpo="EX-2026-00000002-APN-ARA. Apertura de ofertas en Puerto Belgrano.",
            url_oficial=f"{BASE_URL}/seccion/tercera",
            fecha_edicion=fecha_iso,
        ),
    ]


def construir_registro(item: AvisoRaw, resultado: dict) -> dict:
    return {
        "id": item.id_aviso,
        "seccion": item.seccion,
        "subseccion_bora": item.subseccion_bora or (
            "Legislación" if item.seccion == "primera" else "Contrataciones"
        ),
        "organismo_emisor": item.organismo_emisor,
        "titulo": item.titulo,
        "url_oficial": item.url_oficial,
        "url_anexo_pdf": item.url_anexo_pdf,
        **resultado,
    }


def guardar_edicion(fecha_iso: str, total_escaneados: int, avisos_nuevos: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ruta_dia = DATA_DIR / f"{fecha_iso}.json"
    ruta_ultimo = DATA_DIR / "ultimo.json"
    ruta_fechas = DATA_DIR / "fechas.json"

    por_id: dict[str, dict] = {}
    if ruta_dia.exists():
        previo = json.loads(ruta_dia.read_text(encoding="utf-8"))
        for a in previo.get("avisos", []):
            por_id[a["id"]] = a

    for a in avisos_nuevos:
        por_id[a["id"]] = a

    payload = {
        "fecha": fecha_iso,
        "actualizado_en": datetime.now(TZ_AR).isoformat(timespec="seconds"),
        "total_escaneados": total_escaneados,
        "avisos": list(por_id.values()),
    }

    contenido = json.dumps(payload, ensure_ascii=False, indent=2)
    ruta_dia.write_text(contenido, encoding="utf-8")
    ruta_ultimo.write_text(contenido, encoding="utf-8")

    fechas = json.loads(ruta_fechas.read_text(encoding="utf-8")) if ruta_fechas.exists() else []
    if fecha_iso not in fechas:
        fechas.append(fecha_iso)
    fechas = sorted(set(fechas), reverse=True)
    ruta_fechas.write_text(json.dumps(fechas, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    ahora = datetime.now(TZ_AR)
    fecha_fallback = ahora.strftime("%Y-%m-%d")

    if "--demo" in sys.argv:
        raws = avisos_demo(ahora.strftime("%Y%m%d"))
        filtrados = []
        for item in raws:
            res = evaluar_aviso(
                item.seccion, item.subseccion_bora, item.organismo_emisor, item.titulo, item.cuerpo
            )
            if res:
                filtrados.append(construir_registro(item, res))
        guardar_edicion(fecha_fallback, len(raws), filtrados)
        print(f"[DEMO] Escaneados: {len(raws)} | Filtrados: {len(filtrados)} -> data/ultimo.json")
        return

    raws: list[AvisoRaw] = []
    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        for seccion, url in SECCIONES.items():
            items = obtener_avisos_seccion(client, seccion, url)
            print(f"[{seccion}] encontrados: {len(items)}")
            raws.extend(items)

        if not raws:
            print("AVISO: 0 avisos totales descargados. No se sobrescribe data/ultimo.json.")
            return

        fechas_encontradas = [a.fecha_edicion for a in raws if a.fecha_edicion]
        fecha_iso = Counter(fechas_encontradas).most_common(1)[0][0] if fechas_encontradas else fecha_fallback

        candidatos: list[tuple[AvisoRaw, dict]] = []
        for item in raws:
            res = evaluar_aviso(
                item.seccion, item.subseccion_bora, item.organismo_emisor, item.titulo, item.cuerpo
            )
            if res:
                candidatos.append((item, res))

        print(f"Descargando detalle de {len(candidatos)} avisos filtrados (edición {fecha_iso})...")
        filtrados: list[dict] = []
        for item, res_inicial in candidatos:
            enriquecer_con_detalle(client, item)
            res_final = (
                evaluar_aviso(
                    item.seccion, item.subseccion_bora, item.organismo_emisor, item.titulo, item.cuerpo
                )
                or res_inicial
            )
            filtrados.append(construir_registro(item, res_final))

    guardar_edicion(fecha_iso, len(raws), filtrados)
    print(f"Escaneados: {len(raws)} | Filtrados: {len(filtrados)} -> data/{fecha_iso}.json")


if __name__ == "__main__":
    main()