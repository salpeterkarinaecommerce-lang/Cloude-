"""Carga manual de datos de Meta Ads (mientras la cuenta del cliente no está conectada por API).

Se completa un archivo YAML con lo que se ve en el Administrador de anuncios (ver
clientes/manual/ejemplo.yaml) y se genera el mismo panel y PDF que con la conexión automática.
Todo dato que no se cargue se muestra como "—" (nunca como 0).

El archivo se convierte al mismo formato crudo que devuelve la API de Meta, así el resto del
sistema (métricas, diagnóstico y plan de acción) funciona exactamente igual.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml

from . import periodos
from .config import Cliente, cargar_clientes
from .metricas import ACCIONES

CAMPOS = {  # clave en el YAML → campo de la API de Meta
    "gasto": "spend", "impresiones": "impressions", "alcance": "reach",
    "clics_link": "inline_link_clicks", "clics": "clicks", "frecuencia": "frequency",
}


def _raw(d: dict, cliente: Cliente) -> dict:
    """Convierte una fila manual ({gasto, resultados, alcance…}) en una fila tipo API de Meta."""
    fila = {api: str(d[k]) for k, api in CAMPOS.items() if d.get(k) is not None}
    fila.setdefault("spend", "0")
    acciones, valores = [], []
    tipo = (ACCIONES[cliente.objetivo] or [None])[0]
    if tipo and d.get("resultados") is not None:
        acciones.append({"action_type": tipo, "value": str(d["resultados"])})
    if d.get("video_3s") is not None:
        acciones.append({"action_type": "video_view", "value": str(d["video_3s"])})
    if d.get("carritos") is not None:
        acciones.append({"action_type": "add_to_cart", "value": str(d["carritos"])})
    if d.get("valor") is not None:
        valores.append({"action_type": "omni_purchase", "value": str(d["valor"])})
    fila["actions"], fila["action_values"] = acciones, valores
    if d.get("thruplays") is not None:
        fila["video_thruplay_watched_actions"] = [{"action_type": "video_view", "value": str(d["thruplays"])}]
    return fila


def _desgloses(datos: dict, cliente: Cliente) -> dict:
    """Ubicaciones, sexo y edad en el mismo formato que la API (breakdowns)."""
    tipo = (ACCIONES[cliente.objetivo] or [None])[0]

    def fila(extra: dict, resultados, gasto=None, alcance=None):
        f = {"spend": str(gasto or 0), "actions": [{"action_type": tipo, "value": str(resultados)}] if tipo else []}
        if alcance is not None:
            f["reach"] = str(alcance)
        f.update(extra)
        return f

    ubic = [fila({"publisher_platform": u["nombre"]}, u.get("resultados", 0), u.get("gasto"), u.get("alcance"))
            for u in datos.get("ubicaciones") or []]

    costo_sexo = {s["nombre"].lower(): s.get("costo_por_resultado") for s in datos.get("sexo") or []}
    claves = {"mujeres": "female", "hombres": "male", "sin_categorizar": "unknown"}
    edad_sexo = []
    for e in datos.get("edad") or []:
        for k, api in claves.items():
            if e.get(k) is None:
                continue
            nombre = {"female": "mujeres", "male": "hombres", "unknown": "sin categorizar"}[api]
            costo = costo_sexo.get(nombre)
            edad_sexo.append(fila({"age": str(e["rango"]), "gender": api}, e[k],
                                  gasto=(costo * e[k]) if costo is not None else None))
    # Si solo se cargó el total por sexo (sin edades)
    if not edad_sexo:
        for s in datos.get("sexo") or []:
            api = {"mujeres": "female", "hombres": "male"}.get(s["nombre"].lower(), "unknown")
            costo = s.get("costo_por_resultado")
            edad_sexo.append(fila({"age": "Todas", "gender": api}, s.get("resultados", 0),
                                  gasto=(costo * s.get("resultados", 0)) if costo is not None else None))
    return {"ubicacion": ubic, "edad_sexo": edad_sexo}


def _sumar_hijos(padre: dict, hijos: list[dict]):
    """Completa impresiones y clics de una campaña o conjunto sumando sus hijos (si todos los tienen)."""
    for k in ("impresiones", "clics_link", "clics"):
        if padre.get(k) is None and hijos and all(h.get(k) is not None for h in hijos if h.get("gasto")):
            valores = [h[k] for h in hijos if h.get(k) is not None]
            if valores:
                padre[k] = sum(valores)


def cargar(ruta: Path) -> tuple[Cliente, periodos.Periodo, dict]:
    datos = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    slug = datos.get("cliente")
    if isinstance(slug, dict):  # datos del cliente dentro del mismo archivo
        cliente = Cliente.desde_dict(slug)
    else:
        cliente = next((c for c in cargar_clientes(solo_activos=False, incluir_ejemplos=True) if c.slug == slug), None)
        if not cliente:
            raise SystemExit(f"No encontré el cliente '{slug}' en clientes/. Crealo primero (formulario o nuevo-cliente).")
    desde, hasta = date.fromisoformat(str(datos["desde"])), date.fromisoformat(str(datos["hasta"]))
    p = periodos.personalizado(desde, hasta)

    campanas, conjuntos, anuncios, objetos = [], [], [], {"campanas": {}, "conjuntos": {}, "anuncios": {}}
    for c in datos.get("campanas") or []:
        for cj in c.get("conjuntos") or []:
            _sumar_hijos(cj, cj.get("anuncios") or [])
        _sumar_hijos(c, c.get("conjuntos") or [])
    for i, c in enumerate(datos.get("campanas") or []):
        cid = f"m{i}"
        fc = _raw(c, cliente)
        fc.update({"campaign_id": cid, "campaign_name": c["nombre"]})
        campanas.append(fc)
        obj = {"id": cid, "name": c["nombre"], "effective_status": c.get("estado", "ACTIVE")}
        if c.get("presupuesto_diario") is not None:
            obj["daily_budget"] = str(round(c["presupuesto_diario"] * 100))
        if c.get("presupuesto_total") is not None:
            obj["lifetime_budget"] = str(round(c["presupuesto_total"] * 100))
        if c.get("presupuesto_restante") is not None:
            obj["budget_remaining"] = str(round(c["presupuesto_restante"] * 100))
        objetos["campanas"][cid] = obj
        for j, cj in enumerate(c.get("conjuntos") or []):
            sid = f"{cid}-{j}"
            fcj = _raw(cj, cliente)
            fcj.update({"adset_id": sid, "adset_name": cj["nombre"], "campaign_id": cid, "campaign_name": c["nombre"]})
            conjuntos.append(fcj)
            ocj = {"id": sid, "name": cj["nombre"], "effective_status": cj.get("estado", "ACTIVE")}
            if cj.get("presupuesto_diario") is not None:
                ocj["daily_budget"] = str(round(cj["presupuesto_diario"] * 100))
            if cj.get("aprendizaje"):
                ocj["learning_stage_info"] = {"status": {"completo": "SUCCESS", "aprendiendo": "LEARNING",
                                                         "limitado": "FAIL"}.get(cj["aprendizaje"], cj["aprendizaje"])}
            objetos["conjuntos"][sid] = ocj
            for k, a in enumerate(cj.get("anuncios") or []):
                aid = f"{sid}-{k}"
                fa = _raw(a, cliente)
                fa.update({"ad_id": aid, "ad_name": a["nombre"], "adset_id": sid, "adset_name": cj["nombre"],
                           "campaign_id": cid, "campaign_name": c["nombre"], "formato": a.get("formato"),
                           "quality_ranking": a.get("calidad"), "engagement_rate_ranking": a.get("interaccion"),
                           "conversion_rate_ranking": a.get("conversion")})
                anuncios.append(fa)
                objetos["anuncios"][aid] = {"id": aid, "effective_status": a.get("estado", "ACTIVE"),
                                            "creative": {"body": a.get("texto"), "call_to_action_type": a.get("cta")}}

    diario = []
    for d in datos.get("diario") or []:
        f = _raw(d, cliente)
        f["date_start"] = f["date_stop"] = str(d["fecha"])
        diario.append(f)

    ant = datos.get("anterior") or {}
    ads = {
        "cuenta": {"name": cliente.nombre, "currency": cliente.moneda},
        "objetos": objetos,
        "actual": {"totales": _raw(datos["totales"], cliente), "campanas": campanas, "conjuntos": conjuntos,
                   "anuncios": anuncios, "diario": diario, "desgloses": _desgloses(datos, cliente)},
        "anterior": {"totales": _raw(ant, cliente) if ant else {}, "campanas": [], "conjuntos": [], "anuncios": []},
    }
    nota = datos.get("nota") or "Datos cargados a mano desde el Administrador de anuncios."
    return cliente, p, {
        "ads": ads, "facebook": None, "instagram": None,
        "ventas": datos.get("ventas"),
        "avisos": [nota], "manual": {"nota": nota, "acciones_extra": datos.get("acciones_extra") or []},
    }
