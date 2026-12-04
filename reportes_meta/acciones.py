"""Plan de acción concreto para Meta Ads.

Para cada cambio recomendado indica:
  · DÓNDE  → campaña › conjunto › anuncio (y el creativo, con miniatura y formato)
  · QUÉ    → el cambio exacto (pausar, subir el presupuesto de $X a $Y, cambiar el gancho del video…)
  · CÓMO   → los pasos en el Administrador de anuncios
  · POR QUÉ → los números que lo justifican, comparados con el objetivo y con el resto de la cuenta
  · IMPACTO → qué se espera ganar o ahorrar
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from . import formato as fmt
from .config import Cliente
from .periodos import Periodo

# Referencias de la industria (ajustables)
HOOK_MIN = 0.25          # ≥25 % de las impresiones deberían pasar los 3 s del video
HOLD_MIN = 0.20          # ≥20 % de quienes pasan los 3 s deberían llegar a ThruPlay
CTR_MIN = 0.008          # CTR de enlace mínimo aceptable (0,8 %)
FREC_ANUNCIO_FATIGA = 4.0
SUBA_PRESUPUESTO = 0.20  # cambios ≤20 % no reinician la fase de aprendizaje
MIN_IMPRESIONES = 1500   # por debajo no hay datos suficientes para juzgar un creativo

PRIORIDAD_ORDEN = {"alta": 0, "media": 1, "baja": 2}
PALABRAS_RMK = ("remarketing", "retargeting", "rmk", "visitantes", "carrito", "compradores", "interacc",
                "mofu", "bofu", "rtg")

IDEAS_GANCHO = [
    "Arrancar mostrando el resultado final o el producto en uso (no el logo).",
    "Una pregunta directa al dolor del cliente: «¿Cansada de…?».",
    "Texto grande en pantalla en el primer segundo con el beneficio o la oferta.",
    "Movimiento o un cambio de plano antes del segundo 1; una persona hablando a cámara (estilo UGC).",
]


@dataclass
class Accion:
    prioridad: str          # alta | media | baja
    tipo: str               # etiqueta corta del cambio
    nivel: str              # anuncio | conjunto | campaña
    campana: str
    que: str
    porque: list[str]
    como: list[str]
    conjunto: str | None = None
    anuncio: str | None = None
    miniatura: str | None = None
    formato: str | None = None
    impacto: str | None = None
    monto: float = 0.0      # dinero involucrado (para ordenar)
    campana_id: str | None = None
    conjunto_id: str | None = None
    categoria: str = "otro" # pausar | escalar | creativo | presupuesto | audiencia | estructura | landing

    @property
    def donde(self) -> str:
        partes = [f"Campaña «{self.campana}»"]
        if self.conjunto:
            partes.append(f"Conjunto «{self.conjunto}»")
        if self.anuncio:
            partes.append(f"Anuncio «{self.anuncio}»")
        return " › ".join(partes)


@dataclass
class Plan:
    acciones: list[Accion] = field(default_factory=list)
    referencias: dict = field(default_factory=dict)

    def agregar(self, a: Accion):
        self.acciones.append(a)

    @property
    def por_campana(self) -> dict:
        d = defaultdict(list)
        for a in self.acciones:
            d[a.campana].append(a)
        return dict(d)


def _ruta(campana, conjunto=None, pestana="Anuncios") -> str:
    r = f"Administrador de anuncios → Campañas → abrí «{campana}»"
    if conjunto:
        r += f" → conjunto «{conjunto}»"
    return r + f" → pestaña {pestana}."


def _es_rmk(nombre: str | None) -> bool:
    return any(p in (nombre or "").lower() for p in PALABRAS_RMK)


def generar(c: Cliente, p: Periodo, m: dict, extras: list | None = None) -> Plan:
    plan = Plan()
    if not m:
        return plan
    obj = c.objetivo
    mon = c.moneda
    act = m["actual"]
    sing, plur = m["resultado_singular"], m["resultado_plural"]
    periodo_txt = {"semanal": "esta semana", "mensual": "este mes"}.get(p.tipo, "en el período")
    por_periodo = {"semanal": "por semana", "mensual": "por mes"}.get(p.tipo, "en el período")
    conv = obj not in ("reconocimiento",)
    ref = (c.cpa_objetivo or act["cpa"]) if conv else None
    ref_txt = (f"el objetivo de {fmt.moneda(c.cpa_objetivo, mon)}" if c.cpa_objetivo
               else f"el promedio de la cuenta ({fmt.moneda(act['cpa'], mon)})")
    ref_del = "d" + ref_txt[1:] if ref_txt.startswith("el ") else ref_txt  # "del objetivo…"

    def res(n) -> str:
        return f"{fmt.numero(n)} {sing if round(n) == 1 else plur}"
    ctr_cta = act["ctr"] or CTR_MIN
    tasa_cta = act["tasa_conversion"]
    frec_lim = 3.5 if p.tipo == "semanal" else 5.0
    limite_aprendizaje = 50 * p.dias / 7

    anuncios = [a for a in m["anuncios"] if a["gasto"] > 0]
    activos = [a for a in anuncios if a["activo"]]

    # Formato que mejor funciona en la cuenta (para recomendar creativos nuevos)
    por_formato = defaultdict(lambda: [0.0, 0.0])
    for a in anuncios:
        por_formato[a["formato"]][0] += a["gasto"]
        por_formato[a["formato"]][1] += a["resultados"]
    mejor_formato = None
    if conv:
        candidatos = {f: g / r for f, (g, r) in por_formato.items() if r >= 2}
        if candidatos:
            mejor_formato = min(candidatos, key=candidatos.get)
    plan.referencias = {"cpa_ref": ref, "ref_txt": ref_txt, "ctr_cuenta": act["ctr"], "mejor_formato": mejor_formato,
                        "hook_min": HOOK_MIN, "hold_min": HOLD_MIN}

    # Mejor anuncio de cada conjunto (para comparar)
    mejor_en_conjunto = {}
    for a in anuncios:
        if conv and a["resultados"] > 0:
            actual = mejor_en_conjunto.get(a["conjunto_id"])
            if not actual or a["cpa"] < actual["cpa"]:
                mejor_en_conjunto[a["conjunto_id"]] = a
    activos_por_conjunto = defaultdict(int)
    for a in activos:
        activos_por_conjunto[a["conjunto_id"]] += 1

    acciones_por_anuncio = defaultdict(int)

    def base_ad(a, **kw):
        return dict(nivel="anuncio", campana=a["campana"], conjunto=a["conjunto"], anuncio=a["nombre"],
                    miniatura=a["miniatura"], formato=a["formato"], campana_id=a["campana_id"],
                    conjunto_id=a["conjunto_id"], **kw)

    def diagnostico_creativo(a) -> tuple[str, str, list[str], list[str]] | None:
        """Devuelve (tipo, qué, por qué, cómo) según dónde se cae el embudo del anuncio."""
        if (a["impresiones"] or 0) < MIN_IMPRESIONES:
            return None
        if a["formato"] == "video" and a["hook_rate"] is not None and a["hook_rate"] < HOOK_MIN:
            return ("Cambiar el gancho del video",
                    "Reemplazar los primeros 3 segundos del video (el resto puede quedar igual).",
                    [f"Solo el {fmt.porcentaje(a['hook_rate'], 0)} de las personas que lo vieron pasó los 3 primeros "
                     f"segundos (referencia: {fmt.porcentaje(HOOK_MIN, 0)} o más). La gente lo pasa de largo antes de "
                     f"entender la propuesta."],
                    [_ruta(a["campana"], a["conjunto"]),
                     f"Marcá «{a['nombre']}» → Duplicar → mismo conjunto.",
                     "En el duplicado, subí el video con un comienzo nuevo. Ideas: " + " / ".join(IDEAS_GANCHO[:3]),
                     "Dejá los dos activos 3-4 días y quedate con el que tenga más «Reproducciones de 3 segundos» "
                     "por impresión (agregá esa columna en Personalizar columnas → Video)."])
        if a["formato"] == "video" and a["hold_rate"] is not None and a["hold_rate"] < HOLD_MIN:
            return ("Acortar / dar ritmo al video",
                    "Editar el video para que sea más corto y dinámico, con el producto antes del segundo 5.",
                    [f"El gancho funciona ({fmt.porcentaje(a['hook_rate'], 0)} pasa los 3 s) pero solo "
                     f"{fmt.porcentaje(a['hold_rate'], 0)} sigue mirando hasta el final (referencia: "
                     f"{fmt.porcentaje(HOLD_MIN, 0)}). Se pierden antes de llegar a la oferta o al CTA."],
                    [_ruta(a["campana"], a["conjunto"]),
                     f"Duplicá «{a['nombre']}» en el mismo conjunto.",
                     "Subí una versión de 15-20 s: cortes cada 2-3 s, subtítulos, producto visible antes del segundo 5, "
                     "oferta y CTA dichos y escritos en los últimos 3 s.",
                     "Compará a los 3-4 días: ThruPlays por reproducción de 3 s y CPA."])
        if a["ctr"] is not None and a["ctr"] < max(CTR_MIN, ctr_cta * 0.7):
            texto_actual = f" Hoy el texto empieza: «{a['texto'][:80]}…»." if a.get("texto") else ""
            cta_sug = {"ventas": "Comprar", "leads": "Registrarte / Obtener oferta",
                       "mensajes": "Enviar mensaje", "trafico": "Más información"}.get(obj, "")
            pasos = [_ruta(a["campana"], a["conjunto"]),
                     f"Duplicá «{a['nombre']}» en el mismo conjunto y en el duplicado cambiá:",
                     "• Texto principal: primera línea con el beneficio concreto o la oferta (precio, % OFF, envío "
                     "gratis, cuotas) y una sola llamada a la acción." + texto_actual,
                     "• Visual: producto en uso o persona real; la oferta escrita sobre la imagen; en formato 4:5 o 9:16."]
            if a.get("cta") and cta_sug and a["cta"] in ("LEARN_MORE", "NO_BUTTON") and obj in ("ventas", "leads", "mensajes"):
                pasos.append(f"• Botón: hoy es «{a['cta']}»; cambialo a «{cta_sug}».")
            pasos.append("Dejá los dos 3-4 días y pausá el que tenga peor CTR y CPA.")
            return ("Cambiar texto / imagen",
                    "Probar una variación con otro mensaje y otro visual: el anuncio no genera interés para hacer clic.",
                    [f"CTR de enlace {fmt.porcentaje(a['ctr'], 2)} vs {fmt.porcentaje(ctr_cta, 2)} del promedio de la cuenta "
                     f"(mínimo sano: {fmt.porcentaje(CTR_MIN, 1)}). De cada 1.000 personas que lo ven, solo "
                     f"{fmt.numero(a['ctr'] * 1000, 0)} hacen clic."],
                    pasos)
        if (conv and tasa_cta and a["tasa_conversion"] is not None and (a["clics_link"] or 0) >= 30
                and a["ctr"] and a["ctr"] >= ctr_cta * 0.9 and a["tasa_conversion"] < tasa_cta * 0.6):
            pasos = {
                "ventas": ["Abrí el link del anuncio desde el celular y verificá: que lleve al producto exacto del anuncio "
                           "(no a la home), que el precio y la promo coincidan, que cargue en menos de 3 s y que haya stock.",
                           "Si el anuncio muestra varios productos, mandá a una colección filtrada.",
                           "Revisá que el costo de envío no aparezca recién en el checkout."],
                "leads": ["Abrí el formulario como usuario: dejalo en 3-4 preguntas como máximo.",
                          "Agregá una pantalla de introducción que repita la oferta del anuncio.",
                          "Si va a una web, verificá que el formulario se vea sin scrollear en el celular."],
                "mensajes": ["Revisá el mensaje de bienvenida y las preguntas frecuentes de WhatsApp/Instagram.",
                             "Medí el tiempo de respuesta: más de 15 minutos hace perder la mayoría de las consultas.",
                             "Que el primer mensaje automático repita la oferta del anuncio."],
                "trafico": ["Verificá velocidad de carga y que la página corresponda al anuncio."],
            }[obj]
            return ("Revisar la página de destino",
                    "El anuncio atrae clics pero esas visitas no se convierten: ajustar lo que pasa después del clic.",
                    [f"CTR {fmt.porcentaje(a['ctr'], 2)} (bien, igual o mejor que la cuenta), pero solo "
                     f"{fmt.porcentaje(a['tasa_conversion'], 1)} de los clics termina en {sing} vs "
                     f"{fmt.porcentaje(tasa_cta, 1)} del promedio. El problema no es el creativo sino la promesa vs lo que encuentran."],
                    pasos)
        return None

    # ------------------------------------------------------------------ ANUNCIOS
    for a in activos:
        if not conv or not ref:
            continue
        mejor = mejor_en_conjunto.get(a["conjunto_id"])
        comparacion = (f" En el mismo conjunto, «{mejor['nombre']}» consigue {plur} a {fmt.moneda(mejor['cpa'], mon)}."
                       if mejor and mejor["id"] != a["id"] else "")
        malo_sin_resultados = a["gasto"] > 2 * ref and a["resultados"] == 0
        malo_caro = a["resultados"] > 0 and a["cpa"] > 2 * ref and a["gasto"] > 1.5 * ref
        if malo_sin_resultados or malo_caro:
            diag = diagnostico_creativo(a)
            porque = [f"Gastó {fmt.moneda(a['gasto'], mon)} {periodo_txt} y consiguió {res(a['resultados'])}"
                      + (f" (CPA {fmt.moneda(a['cpa'], mon)}, {fmt.numero(a['cpa'] / ref, 1)} veces {ref_txt})." if a["resultados"]
                         else f", cuando {ref_txt} indica que con ese gasto deberían haber salido ~{fmt.numero(a['gasto'] / ref)}.")
                      + comparacion]
            if diag:
                porque.append("Diagnóstico del creativo: " + diag[2][0])
            unico = activos_por_conjunto[a["conjunto_id"]] <= 1
            reinv = act["cpa"] or ref  # conservador: CPA promedio de la cuenta
            if unico:
                como = [_ruta(a["campana"], a["conjunto"]),
                        "Es el único anuncio activo del conjunto: primero subí 2-3 creativos nuevos ahí "
                        + (f"(el formato que mejor convierte en la cuenta es {mejor_formato}). " if mejor_formato else ". ")
                        + "Ver «Cambiar texto/imagen» o «Cambiar el gancho» más abajo para saber qué cambiar.",
                        f"Cuando los nuevos estén activos (pasada la revisión), desactivá «{a['nombre']}»."]
                tipo, que = "Reemplazar anuncio", "Subir 2-3 creativos nuevos al conjunto y después apagar este anuncio."
            else:
                como = [_ruta(a["campana"], a["conjunto"]), f"Desactivá el interruptor de «{a['nombre']}».",
                        "No cambies el presupuesto del conjunto ese mismo día: Meta redistribuye solo el gasto "
                        "hacia los anuncios que quedan activos."]
                tipo, que = "Pausar anuncio", "Apagar este anuncio."
            plan.agregar(Accion(prioridad="alta", tipo=tipo, que=que, porque=porque, como=como,
                                impacto=f"Libera ~{fmt.moneda(a['gasto'], mon)} {por_periodo}; reinvertidos al CPA promedio "
                                        f"de la cuenta ({fmt.moneda(reinv, mon)}) serían ≈{res(a['gasto'] / reinv)} más.",
                                monto=a["gasto"], categoria="pausar", **base_ad(a)))
            acciones_por_anuncio[a["id"]] += 1
            continue

        # Ganador → duplicar y crear variaciones
        if a["resultados"] >= (3 if p.tipo == "semanal" else 6) and a["cpa"] < 0.75 * ref:
            prospeccion = not _es_rmk(a["campana"])
            como = [_ruta(a["campana"], a["conjunto"]),
                    f"Marcá «{a['nombre']}» → Duplicar → en «Publicación» elegí «Usar publicación existente» "
                    "(conserva likes y comentarios, que bajan el costo).",
                    ("Ubicalo en un conjunto nuevo de prospección amplia (Público Advantage+) para probarlo con más gente."
                     if prospeccion else "Llevalo también a la campaña de prospección: si funciona en remarketing, "
                     "probalo con público frío."),
                    f"Creá 2 variaciones del mismo concepto en otros formatos (si es {a['formato']}, probá "
                    + ("carrusel e imagen 4:5" if a["formato"] == "video" else "un reel 9:16 de 15 s") + ")."]
            plan.agregar(Accion(prioridad="media", tipo="Duplicar ganador",
                                que="Darle más alcance y crear variaciones de este anuncio.",
                                porque=[f"CPA {fmt.moneda(a['cpa'], mon)}: un {fmt.porcentaje(1 - a['cpa'] / ref, 0)} más barato "
                                        f"que {ref_txt}, con {res(a['resultados'])}."
                                        + (f" CTR {fmt.porcentaje(a['ctr'], 2)}." if a["ctr"] else "")],
                                como=como, impacto="Es el concepto que hoy mejor funciona: replicarlo es la forma más "
                                                   "rápida de bajar el CPA general.",
                                monto=a["gasto"], categoria="escalar", **base_ad(a)))
            acciones_por_anuncio[a["id"]] += 1

        # Fatiga creativa
        if (a["frecuencia"] or 0) > FREC_ANUNCIO_FATIGA and a["gasto"] > act["gasto"] * 0.05 and (a["var_ctr"] or 0) < -0.1:
            plan.agregar(Accion(prioridad="media", tipo="Refrescar creativo (fatiga)",
                                que="Crear una versión nueva del mismo concepto antes de que el CPA se dispare.",
                                porque=[f"Frecuencia {fmt.numero(a['frecuencia'], 1)}: cada persona ya lo vio más de 4 veces, y el "
                                        f"CTR cayó {fmt.variacion(a['var_ctr'])} contra {p.etiqueta_anterior}"
                                        + (f" (y el CPA {fmt.variacion(a['var_cpa'])})." if a["var_cpa"] else ".")],
                                como=[_ruta(a["campana"], a["conjunto"]),
                                      f"Duplicá «{a['nombre']}» y cambiá el gancho/portada y la primera línea del texto "
                                      "(mismo mensaje, otra cara), o pasalo a otro formato (imagen → reel o carrusel).",
                                      "Cuando la versión nueva tenga ~1.000 impresiones con CTR igual o mejor, apagá la original."],
                                impacto="Evita que el costo por resultado siga subiendo por cansancio del público.",
                                monto=a["gasto"], categoria="creativo", **base_ad(a)))
            acciones_por_anuncio[a["id"]] += 1

        # Diagnóstico del creativo para anuncios caros o con poco interés
        if acciones_por_anuncio[a["id"]] == 0 and (a["cpa"] is None or a["cpa"] > 1.15 * ref or (a["ctr"] or 0) < CTR_MIN):
            diag = diagnostico_creativo(a)
            if diag and a["gasto"] > 0.5 * ref:
                tipo, que, porque, como = diag
                if a["cpa"]:
                    porque = porque + [f"Resultado: CPA {fmt.moneda(a['cpa'], mon)} vs {ref_txt}.{comparacion}"]
                plan.agregar(Accion(prioridad="media", tipo=tipo, que=que, porque=porque, como=como,
                                    impacto="Mejorar este paso del embudo baja el CPA del anuncio sin gastar más.",
                                    monto=a["gasto"], categoria="landing" if "destino" in tipo else "creativo",
                                    **base_ad(a)))

    # ------------------------------------------------------------------ CALIDAD SEGÚN META (rankings)
    for a in activos:
        if not (a.get("calidad") or "").startswith("debajo") or a["gasto"] < act["gasto"] * 0.1:
            continue
        cuanto = {"debajo_35": "35 %", "debajo_20": "20 %", "debajo_10": "10 %"}.get(a["calidad"], "")
        porque = [f"Meta ubica la calidad de este anuncio en el {cuanto} inferior frente a los anuncios que compiten por "
                  "el mismo público. Eso encarece la entrega y suele atraer gente menos interesada."]
        if a.get("interaccion") == "encima":
            porque.append("Combinación típica: interacción por encima del promedio + calidad por debajo. El anuncio genera "
                          "reacciones o mensajes, pero Meta detecta que la experiencia decepciona (promesa exagerada, "
                          "pedido de interacción, poca información real): llegan consultas que después no compran.")
        porque.append(f"Se llevó el {fmt.porcentaje(a['gasto'] / act['gasto'], 0)} de la inversión.")
        plan.agregar(Accion(
            prioridad="alta" if a["gasto"] >= act["gasto"] * 0.5 else "media",
            tipo="Mejorar la calidad del creativo", categoria="creativo",
            que="Hacer una versión nueva de este anuncio que muestre producto real, precio o condiciones, sin frases que exageren o pidan interacción.",
            porque=porque,
            como=[_ruta(a["campana"], a["conjunto"]),
                  f"Duplicá «{a['nombre']}» y en la copia cambiá:",
                  "• Mostrá el producto y el local de verdad en los primeros segundos (nada de imágenes de stock ni promesas genéricas).",
                  "• Sumá información que filtre: precio o rango, mínimo de compra, mayorista/minorista, zona de envío.",
                  "• Sacá frases tipo «escribinos y te contamos», «comentá», «¿te pasó?» si no van seguidas de la oferta concreta.",
                  "• Menos texto encima de la imagen y buena resolución.",
                  "Probá la versión nueva contra la original con el mismo presupuesto y comparalas por ventas, no por mensajes."],
            impacto="Mejor calidad = entrega más barata y conversaciones con más intención de compra.",
            monto=a["gasto"] * 1.5, **base_ad(a)))

    # ------------------------------------------------------------------ PRUEBA DE CREATIVOS DESBALANCEADA
    for cj_id in {a["conjunto_id"] for a in anuncios}:
        del_cj = [a for a in m["anuncios"] if a["conjunto_id"] == cj_id]
        con_gasto = [a for a in del_cj if a["gasto"] > 0]
        total_cj = sum(a["gasto"] for a in con_gasto)
        if len(del_cj) < 3 or not total_cj:
            continue
        top = max(con_gasto, key=lambda a: a["gasto"])
        poco = [a for a in del_cj if a is not top and (a["impresiones"] or 0) < MIN_IMPRESIONES]
        if top["gasto"] / total_cj >= 0.8 and poco:
            plan.agregar(Accion(
                prioridad="media", tipo="Rearmar la prueba de creativos", categoria="estructura", nivel="conjunto",
                campana=top["campana"], conjunto=top["conjunto"], campana_id=top["campana_id"], conjunto_id=cj_id,
                que="La prueba no sirvió para comparar: armarla de nuevo con el mismo presupuesto para cada creativo.",
                porque=[f"«{top['nombre']}» se llevó el {fmt.porcentaje(top['gasto'] / total_cj, 0)} del gasto del conjunto. "
                        + "; ".join(f"«{x['nombre']}» tuvo {fmt.numero(x['impresiones'] or 0)} impresiones" for x in poco[:3])
                        + f": con menos de {fmt.numero(MIN_IMPRESIONES)} no hay datos para saber si sirven.",
                        "Cuando todos los anuncios comparten un conjunto, Meta elige un favorito en 1-2 días y deja a los demás sin "
                        "presupuesto: eso no prueba que sean peores."],
                como=["Armá una campaña de prueba con presupuesto por conjunto (sin presupuesto de campaña Advantage+).",
                      "Un conjunto por creativo, todos con el mismo público y el mismo presupuesto diario "
                      "(o usá «Prueba A/B» → variable: Creativo).",
                      "Cada creativo con su mensaje precargado distinto, para saber de cuál vino cada venta.",
                      "Dejala 7 días sin tocar y decidí cuando cada creativo tenga al menos 1.000 impresiones (idealmente 10-15 del costo por resultado)."],
                impacto="Una prueba que de verdad compara creativos: se encuentra el ganador sin adivinar.",
                monto=total_cj * 0.5))

    # ------------------------------------------------------------------ ANUNCIOS SIN ENTREGA
    for a in m["anuncios"]:
        if a["activo"] and a["gasto"] == 0 and not a["impresiones"]:
            plan.agregar(Accion(
                prioridad="baja", tipo="Anuncio sin entrega", categoria="estructura",
                que="Revisar por qué este anuncio no se mostró ni una vez.",
                porque=["Está activo pero no tuvo impresiones en todo el período."],
                como=[_ruta(a["campana"], a["conjunto"]),
                      "Mirá la columna «Entrega»: si dice rechazado o en revisión, corregilo según el motivo que indica Meta.",
                      "Si es casi igual a otro anuncio del mismo conjunto, apagalo: Meta no reparte entre anuncios casi idénticos."],
                **base_ad(a)))

    # Reconocimiento: solo creativos (gancho / CTR)
    if not conv:
        for a in activos:
            diag = diagnostico_creativo(a)
            if diag and diag[0] != "Revisar la página de destino":
                tipo, que, porque, como = diag
                plan.agregar(Accion(prioridad="media", tipo=tipo, que=que, porque=porque, como=como,
                                    monto=a["gasto"], categoria="creativo", **base_ad(a)))

    # ------------------------------------------------------------------ CONJUNTOS
    campanas_escaladas = set()
    camp_por_id = {x["id"]: x for x in m["campanas"]}
    conjuntos_por_camp = defaultdict(list)
    for cj in m["conjuntos"]:
        if cj["activo"] and cj["gasto"] > 0:
            conjuntos_por_camp[cj["campana_id"]].append(cj)

    for cj in m["conjuntos"]:
        if not cj["activo"] or cj["gasto"] == 0:
            continue
        camp = camp_por_id.get(cj["campana_id"], {})
        en_campana = cj.get("presupuesto_en_campana")
        ppto = camp.get("presupuesto") if en_campana else cj["presupuesto"]
        tipo_ppto = camp.get("tipo_presupuesto") if en_campana else cj["tipo_presupuesto"]
        donde_ppto = (f"el presupuesto de la campaña «{cj['campana']}» (está en presupuesto de campaña / Advantage+)"
                      if en_campana else f"el presupuesto del conjunto «{cj['nombre']}»")
        base = dict(nivel="campaña" if en_campana else "conjunto", campana=cj["campana"],
                    conjunto=None if en_campana else cj["nombre"], campana_id=cj["campana_id"],
                    conjunto_id=None if en_campana else cj["id"])
        ids_cj = dict(campana_id=cj["campana_id"], conjunto_id=cj["id"])
        gasto_dia = cj["gasto"] / p.dias

        if conv and ref:
            # Subir presupuesto
            if (cj["resultados"] >= (5 if p.tipo == "semanal" else 15) and cj["cpa"] < 0.8 * ref
                    and (cj["frecuencia"] or 0) < frec_lim and not (en_campana and cj["campana_id"] in campanas_escaladas)):
                nuevo = (ppto or gasto_dia) * (1 + SUBA_PRESUPUESTO)
                extra = (nuevo - (ppto or gasto_dia)) * p.dias / (cj["cpa"] * 1.1)
                monto_txt = (f"de {fmt.moneda(ppto, mon)} a {fmt.moneda(nuevo, mon)} "
                             + ("diarios" if tipo_ppto == "diario" else "(presupuesto total)")) if ppto else \
                            f"un 20 % (hoy gasta ~{fmt.moneda(gasto_dia, mon)} por día → ~{fmt.moneda(nuevo, mon)})"
                aprendiendo = cj.get("aprendizaje") == "LEARNING"
                plan.agregar(Accion(
                    prioridad="alta", tipo="Subir presupuesto", categoria="presupuesto",
                    que=f"Subir {donde_ppto} {monto_txt}.",
                    porque=[f"CPA {fmt.moneda(cj['cpa'], mon)}, un {fmt.porcentaje(1 - cj['cpa'] / ref, 0)} por debajo de {ref_txt}, "
                            f"con {res(cj['resultados'])} y frecuencia {fmt.numero(cj['frecuencia'], 1)} "
                            "(todavía hay público por alcanzar)."]
                           + (["Está en fase de aprendizaje: esperá a que salga antes de tocarlo."] if aprendiendo else []),
                    como=[_ruta(cj["campana"], None if en_campana else cj["nombre"],
                                "Campañas" if en_campana else "Conjuntos de anuncios"),
                          f"Tocá «Editar» → Presupuesto → {monto_txt}.",
                          f"Repetí la suba de 15-20 % cada 3-4 días mientras el CPA siga por debajo de {fmt.moneda(ref, mon)}. "
                          "Subas mayores al 20 % reinician la fase de aprendizaje.",
                          "Si después de 3 días el CPA sube más de 20 %, volvé al presupuesto anterior."],
                    impacto=f"≈{res(extra)} más {por_periodo} si el CPA se mantiene (al escalar suele subir 5-15 %).",
                    monto=cj["gasto"], **base))
                if en_campana:
                    campanas_escaladas.add(cj["campana_id"])
                continue

            # Pausar conjunto
            if (cj["gasto"] > 3 * ref and cj["resultados"] == 0) or (cj["resultados"] and cj["cpa"] > 2.5 * ref and cj["gasto"] > 4 * ref):
                if len(conjuntos_por_camp[cj["campana_id"]]) > 1:
                    plan.agregar(Accion(
                        prioridad="alta", tipo="Pausar conjunto", categoria="pausar",
                        que="Apagar el conjunto completo: ningún anuncio logra resultados con este público.",
                        porque=[f"Gastó {fmt.moneda(cj['gasto'], mon)} con {res(cj['resultados'])}"
                                + (f" (CPA {fmt.moneda(cj['cpa'], mon)}, {fmt.numero(cj['cpa'] / ref, 1)}× {ref_txt})." if cj["resultados"] else ".")
                                + f" CPM {fmt.moneda(cj['cpm'], mon)} y CTR {fmt.porcentaje(cj['ctr'], 2)}."],
                        como=[_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                              f"Desactivá el interruptor de «{cj['nombre']}».",
                              "Si tenía presupuesto propio, sumá ese monto al conjunto con mejor CPA de la campaña "
                              "(en pasos de hasta 20 %)."],
                        impacto=f"Libera ~{fmt.moneda(cj['gasto'], mon)} {por_periodo}.",
                        monto=cj["gasto"], nivel="conjunto", campana=cj["campana"], conjunto=cj["nombre"], **ids_cj))
                    continue

            # Bajar presupuesto
            if cj["resultados"] and 1.3 * ref < cj["cpa"] <= 2.5 * ref and cj["gasto"] > 2 * ref and not en_campana:
                nuevo = (ppto or gasto_dia) * 0.75
                plan.agregar(Accion(
                    prioridad="media", tipo="Bajar presupuesto", categoria="presupuesto",
                    que=f"Bajar el presupuesto del conjunto un 25 %"
                        + (f" (de {fmt.moneda(ppto, mon)} a {fmt.moneda(nuevo, mon)})." if ppto else "."),
                    porque=[f"CPA {fmt.moneda(cj['cpa'], mon)}: {fmt.porcentaje(cj['cpa'] / ref - 1, 0)} por encima {ref_del}, "
                            f"con {fmt.moneda(cj['gasto'], mon)} invertidos."],
                    como=[_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                          f"Editá «{cj['nombre']}» → Presupuesto"
                          + (f" → {fmt.moneda(nuevo, mon)}." if ppto else " → bajalo 25 %."),
                          "Mientras tanto, aplicá los cambios de creativos sugeridos para sus anuncios."],
                    impacto=f"Ahorra ~{fmt.moneda(cj['gasto'] * 0.25, mon)} {por_periodo} mientras se corrige.",
                    monto=cj["gasto"], nivel="conjunto", campana=cj["campana"], conjunto=cj["nombre"], **ids_cj))

        # Ampliar audiencia (frecuencia alta)
        if (cj["frecuencia"] or 0) > frec_lim and ((cj["var_cpm"] or 0) > 0.1 or (cj["var_cpa"] or 0) > 0.1
                                                   or (ref and cj["cpa"] and cj["cpa"] > ref)):
            rmk = _es_rmk(cj["nombre"]) or _es_rmk(cj["campana"])
            como = ([_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                     f"Editá «{cj['nombre']}» → Público: ampliá la ventana de visitantes/interacciones de 30 a 60-90 días "
                     "y sumá las personas que interactuaron con Instagram y Facebook.",
                     "Si la frecuencia sigue por encima de 5, bajá el presupuesto del conjunto un 20-30 %: el público es chico."]
                    if rmk else
                    [_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                     f"Editá «{cj['nombre']}» → Público: activá «Público Advantage+» o ampliá el lookalike de 1 % a 3-5 %.",
                     "Sacá intereses que se superponen y abrí la edad todo lo que el producto permita.",
                     "Excluí a quienes ya compraron en los últimos 30-60 días."])
            plan.agregar(Accion(
                prioridad="media", tipo="Ampliar audiencia", categoria="audiencia",
                que="Ampliar el público: se está mostrando siempre a las mismas personas.",
                porque=[f"Frecuencia {fmt.numero(cj['frecuencia'], 1)} en el período (límite sano: {fmt.numero(frec_lim, 1)})"
                        + (f"; CPM {fmt.variacion(cj['var_cpm'])}" if cj["var_cpm"] else "")
                        + (f"; CPA {fmt.variacion(cj['var_cpa'])} vs {p.etiqueta_anterior}" if cj["var_cpa"] else "") + "."],
                como=como, impacto="Baja la frecuencia y el CPM, y frena la suba del CPA.",
                monto=cj["gasto"], nivel="conjunto", campana=cj["campana"], conjunto=cj["nombre"], **ids_cj))

        # Pocos creativos
        if cj["anuncios_activos"] is not None and cj["anuncios_activos"] < 3 and cj["gasto"] > act["gasto"] * 0.08:
            plan.agregar(Accion(
                prioridad="baja", tipo="Agregar creativos", categoria="creativo",
                que=f"Sumar {3 - cj['anuncios_activos'] + 1} creativos nuevos al conjunto.",
                porque=[f"Tiene solo {cj['anuncios_activos']} anuncio(s) activo(s). Meta necesita 3-5 opciones por conjunto "
                        "para encontrar la combinación más barata, y sin variedad la fatiga llega antes."],
                como=[_ruta(cj["campana"], cj["nombre"]),
                      "Creá anuncios nuevos con ángulos distintos: (1) beneficio principal, (2) testimonio/UGC, (3) oferta o urgencia."
                      + (f" El formato que mejor convierte en esta cuenta es {mejor_formato}." if mejor_formato else "")],
                impacto="Más opciones para que Meta optimice y menos fatiga creativa.",
                monto=cj["gasto"] * 0.1, nivel="conjunto", campana=cj["campana"], conjunto=cj["nombre"], **ids_cj))

        if cj.get("aprendizaje") == "FAIL":
            plan.agregar(Accion(
                prioridad="media", tipo="Salir de aprendizaje limitado", categoria="estructura",
                que="El conjunto quedó en «Aprendizaje limitado»: darle más volumen de conversiones.",
                porque=[f"Meta necesita ~50 {plur} por semana por conjunto para optimizar; este consiguió "
                        f"{fmt.numero(cj['resultados'])} en {p.dias} días."],
                como=[_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                      "Opciones (en orden): unificarlo con otro conjunto similar; ampliar el público; o, si nada de eso alcanza, "
                      "optimizar por un evento anterior del embudo (ej. agregar al carrito en vez de compra)."],
                impacto="Salir del aprendizaje limitado estabiliza la entrega y suele bajar el CPA.",
                monto=cj["gasto"], nivel="conjunto", campana=cj["campana"], conjunto=cj["nombre"], **ids_cj))

    # ------------------------------------------------------------------ CAMPAÑAS
    if conv and ref:
        con_datos = [x for x in m["campanas"] if x["resultados"] >= 2 and x["participacion"] and x["participacion"] > 0.1
                     and x.get("estado") in (None, "ACTIVE")]
        if len(con_datos) >= 2:
            mejor = min(con_datos, key=lambda x: x["cpa"])
            peor = max(con_datos, key=lambda x: x["cpa"])
            if peor["cpa"] > 1.4 * mejor["cpa"] and peor["cpa"] > ref:
                mover = (peor["presupuesto"] if peor.get("presupuesto") and peor.get("tipo_presupuesto") == "diario"
                         else peor["gasto"] / p.dias) * 0.2
                extra = mover * p.dias / mejor["cpa"] - mover * p.dias / peor["cpa"]
                pasos = ["Administrador de anuncios → pestaña Campañas.",
                         f"En «{peor['nombre']}» bajá el presupuesto diario en {fmt.moneda(mover, mon)}"
                         + (f" (de {fmt.moneda(peor['presupuesto'], mon)} a {fmt.moneda(peor['presupuesto'] - mover, mon)})."
                            if peor.get("presupuesto") else " (bajando los conjuntos con peor CPA)."),
                         f"En «{mejor['nombre']}» subilo en el mismo monto"
                         + (f" (de {fmt.moneda(mejor['presupuesto'], mon)} a {fmt.moneda(mejor['presupuesto'] + mover, mon)})."
                            if mejor.get("presupuesto") else " (en el conjunto con mejor CPA)."),
                         "Hacé los dos cambios el mismo día y no toques nada más por 3-4 días."]
                plan.agregar(Accion(
                    prioridad="alta", tipo="Mover presupuesto entre campañas", categoria="presupuesto",
                    nivel="campaña", campana=f"{peor['nombre']} → {mejor['nombre']}",
                    que=f"Pasar ~{fmt.moneda(mover, mon)} por día de «{peor['nombre']}» a «{mejor['nombre']}».",
                    porque=[f"«{mejor['nombre']}» consigue {plur} a {fmt.moneda(mejor['cpa'], mon)} y «{peor['nombre']}» a "
                            f"{fmt.moneda(peor['cpa'], mon)} ({fmt.numero(peor['cpa'] / mejor['cpa'], 1)} veces más caro). "
                            "Con la misma inversión total se consiguen más resultados."],
                    como=pasos,
                    impacto=f"≈{res(max(extra, 0))} más {por_periodo} con la misma inversión.",
                    campana_id=peor["id"], monto=mover * p.dias))

        for camp_id, cjs in conjuntos_por_camp.items():
            chicos = [x for x in cjs if x["resultados"] < limite_aprendizaje * 0.3]
            if len(cjs) >= 3 and len(chicos) >= 3:
                campana = camp_por_id.get(camp_id, {}).get("nombre", cjs[0]["campana"])
                base_cj = min((x for x in cjs if x["resultados"]), key=lambda x: x["cpa"], default=cjs[0])
                plan.agregar(Accion(
                    prioridad="baja", tipo="Unificar conjuntos", categoria="estructura", nivel="campaña", campana=campana,
                    que=f"Unificar los {len(cjs)} conjuntos en 1 o 2 para salir de la fase de aprendizaje.",
                    porque=[f"{len(chicos)} conjuntos tienen menos de {fmt.numero(limite_aprendizaje * 0.3)} {plur} en el período. "
                            "Con el presupuesto repartido, ninguno junta las ~50 conversiones semanales que Meta necesita."],
                    como=[_ruta(campana, pestana="Conjuntos de anuncios"),
                          f"Usá «{base_cj['nombre']}» como base (es el de mejor CPA).",
                          "Duplicá a ese conjunto los 3-5 mejores anuncios de los demás (Duplicar → conjunto existente).",
                          "Apagá los otros conjuntos y pasá su presupuesto al que queda, o activá el presupuesto de campaña Advantage+."],
                    impacto="Más conversiones por conjunto: el algoritmo optimiza mejor y el CPA suele bajar entre 10 y 25 %.",
                    campana_id=camp_id, monto=sum(x["gasto"] for x in cjs) * 0.2))

        # Campañas cuyo CPA subió fuerte: explicar la causa
        for x in m["campanas"]:
            if (x.get("var_cpa") or 0) > 0.25 and (x["participacion"] or 0) > 0.15 and x["resultados"]:
                causas, pasos = [], []
                if (x.get("var_cpm") or 0) > 0.15:
                    causas.append(f"CPM {fmt.variacion(x['var_cpm'])} (cuesta más mostrar los anuncios)")
                    pasos.append("CPM: revisá la frecuencia de los conjuntos y ampliá públicos; evitá conjuntos que compitan entre sí por la misma gente.")
                if (x.get("var_ctr") or 0) < -0.15:
                    causas.append(f"CTR {fmt.variacion(x['var_ctr'])} (los anuncios interesan menos)")
                    pasos.append("CTR: renová los creativos marcados con fatiga o con CTR bajo (ver acciones de anuncios).")
                if (x.get("var_tasa_conversion") or 0) < -0.15:
                    causas.append(f"tasa de conversión {fmt.variacion(x['var_tasa_conversion'])} (los clics convierten menos)")
                    pasos.append("Conversión: revisá la web o el checkout (cambios de precio, stock, envío, medios de pago, velocidad).")
                if not causas:
                    continue
                plan.agregar(Accion(
                    prioridad="media", tipo="Corregir suba de CPA", categoria="estructura", nivel="campaña",
                    campana=x["nombre"],
                    que="Atacar la causa de la suba del costo por resultado.",
                    porque=[f"El CPA pasó a {fmt.moneda(x['cpa'], mon)} ({fmt.variacion(x['var_cpa'])} vs {p.etiqueta_anterior}). "
                            "Causa: " + "; ".join(causas) + "."],
                    como=pasos, campana_id=x["id"], monto=x["gasto"],
                    impacto="Corregir la causa principal devuelve el CPA a su nivel anterior."))

    # ------------------------------------------------------------------ VENTAS REPORTADAS POR EL CLIENTE
    sin_ventas = act.get("ventas") == 0 and act["resultados"] >= 30 and obj in ("mensajes", "leads")
    if sin_ventas:
        r = act["resultados"]
        canal = "WhatsApp / Instagram Direct" if obj == "mensajes" else "el formulario"
        plan.agregar(Accion(
            prioridad="alta", tipo="Encontrar por qué no hay ventas", categoria="cierre", nivel="campaña",
            campana=m["campanas"][0]["nombre"] if len(m["campanas"]) == 1 else "Toda la cuenta",
            que=f"Antes de invertir más, revisar las {plur}: el problema está después del mensaje, no en el costo del anuncio.",
            porque=[f"{res(r)} y 0 ventas, según el cliente. Con una tasa de cierre habitual de 5-10 % deberían haber salido "
                    f"~{fmt.numero(r * 0.05)}-{fmt.numero(r * 0.10)} ventas: no es mala suerte, hay algo que corregir.",
                    f"Un costo tan bajo ({fmt.moneda(act['cpa'], mon, 2)} por {sing}) puede indicar {plur} de poca intención: "
                    "gente que toca el botón, manda el mensaje automático y no sigue."],
            como=[f"Pedile a tu cliente capturas de 20 {plur} al azar de {canal} y clasificalas en: "
                  "(a) no respondió después del primer mensaje · (b) preguntó precio y no siguió · "
                  "(c) buscaba otra cosa (minorista/mayorista, otro producto, otra zona) · (d) se le respondió tarde o no se le respondió.",
                  "Si gana (a): el anuncio atrae curiosos → poné precio o condiciones en el creativo y una pregunta precargada que "
                  "califique (ej. «Hola, quiero comprar al por mayor» o «¿Me pasás la lista de precios?»).",
                  "Si gana (b): el problema es precio u oferta → mostrar promo, cuotas, envío o mínimo de compra antes del chat.",
                  "Si gana (c): el anuncio le habla a la persona equivocada → aclarar en el texto y en el video a quién le vendés.",
                  "Si gana (d): el problema es la atención → mensaje de bienvenida automático con catálogo, precios y condiciones, "
                  "y alguien que conteste en menos de 5 minutos en horario comercial.",
                  "Desde ya: que el cliente anote cada venta que salga de un mensaje. Cuando haya ventas, evaluá cambiar el objetivo "
                  "de rendimiento de «conversaciones» a «compras / clientes potenciales a través de mensajes»."],
            impacto=f"Cerrar aunque sea el 5 % de las {plur} serían ~{fmt.numero(r * 0.05)} ventas con la misma inversión.",
            monto=act["gasto"] * 10))

    # ------------------------------------------------------------------ PRESUPUESTO TOTAL POR AGOTARSE
    for x in m["campanas"]:
        restante, total = x.get("presupuesto_restante"), x.get("presupuesto")
        if x.get("tipo_presupuesto") != "total" or restante is None or not total:
            continue
        ritmo = x["gasto"] / p.dias if x["gasto"] else None
        if restante <= max(0.1 * total, ritmo or 0):
            dias_restantes = (restante / ritmo) if ritmo else None
            estado = ("ya está prácticamente agotado" if restante < (ritmo or 1) * 0.5
                      else f"se agota en ~{fmt.numero(dias_restantes, 1)} días" if dias_restantes else "está por agotarse")
            plan.agregar(Accion(
                prioridad="alta", tipo="Recargar presupuesto", categoria="presupuesto", nivel="campaña",
                campana=x["nombre"], campana_id=x["id"],
                que=(f"Cargar más presupuesto antes de que la campaña se corte"
                     + (f" (al ritmo actual, ~{fmt.moneda(ritmo, mon)} por día)." if ritmo else ".")),
                porque=[f"Quedan {fmt.moneda(restante, mon, 2)} de un presupuesto total de {fmt.moneda(total, mon, 2)}: {estado}. "
                        f"Con un costo de {fmt.moneda(x['cpa'], mon, 2)} por {sing}, la campaña está funcionando "
                        "y cortarla hace perder lo aprendido."],
                como=["Administrador de anuncios → pestaña Campañas.",
                      f"Tocá «Editar» en «{x['nombre']}» → Presupuesto: ampliá el presupuesto total o cambiá a "
                      f"presupuesto diario de ~{fmt.moneda(ritmo or total / 7, mon, 2)}, y revisá la fecha de finalización.",
                      "Hacé solo este cambio: no toques creativos ni públicos el mismo día.",
                      "Si el costo se mantiene en los próximos 3-4 días, subí 20 % más."],
                impacto=(f"Mantiene ≈{res((ritmo or 0) * 7 / x['cpa'])} por semana al costo actual." if ritmo and x["cpa"]
                         else "Evita que la campaña se apague."),
                monto=x["gasto"] * 2))

    # ------------------------------------------------------------------ CONJUNTO SIN PRESUPUESTO (CBO)
    if conv:
        for camp_id, cjs in conjuntos_por_camp.items():
            camp = camp_por_id.get(camp_id, {})
            con_res = [cj for cj in cjs if cj["resultados"] > 0 and cj["cpa"]]
            total_cbo = sum(cj["gasto"] for cj in cjs)
            if not camp.get("cbo") or len(con_res) < 2 or not total_cbo:
                continue
            mejor_cj = min(con_res, key=lambda cj: cj["cpa"])
            for cj in con_res:
                share = cj["gasto"] / total_cbo
                if cj is mejor_cj or share >= 0.25 or cj["cpa"] < 1.1 * mejor_cj["cpa"]:
                    continue
                rmk = _es_rmk(cj["nombre"])
                plan.agregar(Accion(
                    prioridad="media", tipo="Separar conjunto de la campaña", categoria="estructura", nivel="conjunto",
                    campana=cj["campana"], conjunto=cj["nombre"], campana_id=camp_id, conjunto_id=cj["id"],
                    que=("Pasar este conjunto a una campaña aparte con un presupuesto chico fijo, para que reciba inversión."
                         if rmk else "Decidir si este conjunto sigue: dentro de esta campaña casi no recibe presupuesto."),
                    porque=[f"La campaña usa presupuesto de campaña (Advantage+): Meta reparte la plata sola y a este conjunto "
                            f"le dio solo el {fmt.porcentaje(share, 0)} del gasto, porque su costo por {sing} "
                            f"({fmt.moneda(cj['cpa'], mon, 2)}) es mayor que el de «{mejor_cj['nombre']}» "
                            f"({fmt.moneda(mejor_cj['cpa'], mon, 2)})."]
                           + (["Al ser un público de remarketing (gente que ya interactuó), suele ser más chico y más caro "
                               "por conversación, pero también más cercano a comprar: conviene medirlo aparte."] if rmk else []),
                    como=([_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                           f"Marcá «{cj['nombre']}» → Duplicar → «Campaña nueva».",
                           f"En la campaña nueva poné un presupuesto diario fijo de ~{fmt.moneda(max(total_cbo / p.dias * 0.15, 1), mon, 2)} "
                           "(10-15 % del total).",
                           "Apagá el conjunto original dentro de la campaña actual.",
                           "Compará a las 2 semanas el costo por venta (no solo por conversación) de cada campaña."]
                          if rmk else
                          [_ruta(cj["campana"], pestana="Conjuntos de anuncios"),
                           f"Si no es estratégico, apagá «{cj['nombre']}» y dejá que el presupuesto vaya al conjunto que rinde.",
                           "Si querés seguir probándolo, pasalo a una campaña aparte con un presupuesto chico fijo."]),
                    impacto="Cada conjunto recibe la inversión que necesita y se puede medir por separado.",
                    monto=cj["gasto"]))

    # ------------------------------------------------------------------ CORTE DE ENTREGA / APRENDIZAJE
    dias = [d for d in m.get("diario", []) if d.get("fecha")]
    activos_idx = [i for i, d in enumerate(dias) if d["resultados"] > 0]
    if conv and len(activos_idx) >= 2:
        for i in range(activos_idx[0] + 1, activos_idx[-1]):
            if dias[i]["resultados"] == 0 and not dias[i]["gasto"]:
                antes = [d for d in dias[:i] if d["resultados"] > 0]
                despues = [d for d in dias[i + 1:] if d["resultados"] > 0]
                g_a, r_a = sum(d["gasto"] for d in antes), sum(d["resultados"] for d in antes)
                g_d, r_d = sum(d["gasto"] for d in despues), sum(d["resultados"] for d in despues)
                cpa_a, cpa_d = (g_a / r_a if g_a and r_a else None), (g_d / r_d if g_d and r_d else None)
                fecha = dias[i]["fecha"]
                fecha_txt = f"{int(fecha[8:10])}/{int(fecha[5:7])}"
                subio = cpa_a and cpa_d and cpa_d > 1.25 * cpa_a
                plan.agregar(Accion(
                    prioridad="media" if subio else "baja", tipo="Evitar cortes y cambios seguidos", categoria="estructura",
                    nivel="campaña", campana=m["campanas"][0]["nombre"] if len(m["campanas"]) == 1 else "Toda la cuenta",
                    que="No pausar ni editar la campaña (ni aplicar recomendaciones automáticas de Meta) más de una vez cada 4-5 días.",
                    porque=[f"El {fecha_txt} la campaña no entregó (0 {plur})"
                            + (f" y después el costo por {sing} pasó de {fmt.moneda(cpa_a, mon, 2)} a {fmt.moneda(cpa_d, mon, 2)} "
                               f"({fmt.variacion(cpa_d / cpa_a - 1)})." if subio else ".")
                            + " Cada pausa o cambio importante reinicia la fase de aprendizaje y los primeros días salen más caros."],
                    como=["Administrador de anuncios → la campaña → «Historial de cambios» (ícono del reloj): revisá qué se "
                          f"modificó el {fecha_txt} (pausa, presupuesto agotado, recomendación aplicada, edición de anuncio).",
                          "De acá en adelante: agrupá los cambios en un solo día y después esperá 4-5 días antes de volver a tocar.",
                          "Presupuesto: subas o bajas de hasta 20 % por vez.",
                          "Recomendaciones de Meta: leelas, pero no las apliques automáticamente."],
                    impacto="Costos más estables: se evita volver a pagar la fase de aprendizaje.",
                    monto=g_d or 0))
                break

    # ------------------------------------------------------------------ MEDIR VENTAS (mensajes / leads)
    con_resultados = [cj for cj in m["conjuntos"] if cj["resultados"] > 0]
    if obj in ("mensajes", "leads") and act["resultados"] and act["cpa"]:
        nombres = [cj["nombre"] for cj in con_resultados][:3]
        if obj == "mensajes":
            ejemplos = ["«Hola! Quiero más info 😊»", "«Hola! Vi la publicidad y quiero más info»", "«Hola! Me pasás precios?»"]
            paso = ("En cada conjunto, editá los anuncios → «Plantilla de mensaje» / pregunta precargada: usá un texto "
                    "distinto por conjunto" + (": " + ", ".join(f"«{n}» → {e}" for n, e in zip(nombres, ejemplos)) if nombres else "") + ".")
        else:
            paso = "Usá un formulario distinto por conjunto (o un campo oculto con el nombre del conjunto)."
        plan.agregar(Accion(
            prioridad="media", tipo="Medir ventas, no solo " + plur, categoria="estructura", nivel="campaña",
            campana=m["campanas"][0]["nombre"] if len(m["campanas"]) == 1 else "Toda la cuenta",
            que=f"Registrar cuántas {plur} terminan en venta y de qué conjunto vienen.",
            porque=[f"Cada {sing} cuesta {fmt.moneda(act['cpa'], mon, 2)}, pero no sabemos cuánto cuesta una venta. "
                    f"Si 1 de cada 10 compra, cada venta costó ~{fmt.moneda(act['cpa'] * 10, mon, 2)}; si es 1 de cada 30, "
                    f"~{fmt.moneda(act['cpa'] * 30, mon, 2)}. Un conjunto más caro por {sing} puede ser el más barato por venta."],
            como=[paso,
                  "Pedile a tu cliente una planilla simple: fecha, mensaje inicial, ¿compró? (sí/no) y monto.",
                  "Con 1-2 semanas de datos, cargá el costo por venta objetivo en el archivo del cliente (cpa_objetivo) "
                  "y movés presupuesto según ventas reales."],
            impacto="Optimizar por ventas reales y no solo por volumen de mensajes.",
            monto=act["gasto"] * 0.5))

    # ------------------------------------------------------------------ UBICACIONES CON COSTO
    ubic = [u for u in (m.get("desgloses") or {}).get("ubicacion", []) if u["gasto"] and u["resultados"]]
    if conv and len(ubic) >= 2:
        g_tot = sum(u["gasto"] for u in ubic)
        prom = g_tot / sum(u["resultados"] for u in ubic)
        for u in ubic:
            if u["gasto"] / g_tot > 0.1 and u["cpa"] > 1.4 * prom:
                plan.agregar(Accion(
                    prioridad="media", tipo=f"Creativo específico para {u['nombre']}", categoria="creativo",
                    nivel="campaña", campana="Toda la cuenta",
                    que=f"Armar una versión del creativo pensada para {u['nombre']} antes de excluir esa ubicación.",
                    porque=[f"En {u['nombre']} cada {sing} cuesta {fmt.moneda(u['cpa'], mon, 2)} vs {fmt.moneda(prom, mon, 2)} "
                            f"del promedio, y se lleva el {fmt.porcentaje(u['gasto'] / g_tot, 0)} de la inversión."],
                    como=["Subí una versión vertical 9:16 con texto grande y la oferta en los primeros 2 segundos "
                          "(para Stories, Reels y Estados).",
                          "En el anuncio: «Personalizar creativo por ubicación» y asigná esa versión.",
                          f"Si en 1 semana sigue más cara, excluí {u['nombre']} desde «Ubicaciones manuales»."],
                    impacto="Baja el costo promedio sin perder alcance.",
                    monto=u["gasto"]))

    # ------------------------------------------------------------------ ACCIONES CARGADAS A MANO
    for e in extras or []:
        porque = e.get("porque") or []
        plan.agregar(Accion(
            prioridad=e.get("prioridad", "media"), tipo=e["tipo"], nivel=e.get("nivel", "campaña"),
            campana=e.get("campana", "Toda la cuenta"), conjunto=e.get("conjunto"), anuncio=e.get("anuncio"),
            que=e["que"], porque=porque if isinstance(porque, list) else [porque],
            como=e.get("como") or [], impacto=e.get("impacto"), categoria=e.get("categoria", "otro"),
            monto=float(e.get("monto", 0))))

    _depurar(plan, conjuntos_por_camp, camp_por_id, mon, por_periodo)
    if sin_ventas:
        _ajustar_sin_ventas(plan, act, mon)
    plan.acciones.sort(key=lambda a: (PRIORIDAD_ORDEN[a.prioridad], -a.monto))
    return plan


def _ajustar_sin_ventas(plan: Plan, act: dict, mon: str):
    """Sin ventas reportadas no tiene sentido escalar: se frena el crecimiento y se ajusta la recarga."""
    plan.acciones[:] = [x for x in plan.acciones if x.tipo not in ("Duplicar ganador", "Subir presupuesto")]
    for x in plan.acciones:
        if x.tipo == "Recargar presupuesto":
            x.prioridad = "media"
            x.tipo = "Recargar solo un presupuesto de prueba"
            x.que = ("Recargar a la mitad del ritmo actual mientras se corrige el cierre de ventas "
                     "(no apagar del todo, para no perder lo aprendido).")
            x.porque = x.porque + ["El cliente no reporta ventas: escalar ahora solo multiplica conversaciones que no compran."]
            x.impacto = "Mantiene la campaña viva con la mitad del gasto mientras se prueban los cambios."
            x.como = ["Administrador de anuncios → pestaña Campañas.",
                      "Tocá «Editar» → Presupuesto: pasá a un presupuesto diario de la mitad de lo que venía gastando por día.",
                      "Aplicá al mismo tiempo los cambios de «Encontrar por qué no hay ventas» (mensaje, oferta, atención).",
                      "Si en una semana aparecen ventas, volvé al ritmo anterior y después subí de a 20 %."]
        if x.tipo.startswith("Medir ventas"):
            x.prioridad = "alta"
            x.porque = ["Ya sabemos que en total no hubo ventas; para corregir hay que saber qué conjunto y qué mensaje "
                        "traen conversaciones que avanzan."]


def _depurar(plan: Plan, conjuntos_por_camp: dict, camp_por_id: dict, mon: str, por_periodo: str):
    """Evita recomendaciones contradictorias o repetidas."""
    acc = plan.acciones
    cj_pausados = {a.conjunto_id for a in acc if a.tipo == "Pausar conjunto"}

    # Si se pausarían todos los conjuntos activos de una campaña → pausar la campaña entera
    for camp_id, cjs in conjuntos_por_camp.items():
        if cjs and all(cj["id"] in cj_pausados for cj in cjs):
            camp = camp_por_id.get(camp_id, {})
            nombre = camp.get("nombre", cjs[0]["campana"])
            gasto = sum(cj["gasto"] for cj in cjs)
            motivos = [x.porque[0] for x in acc if x.tipo == "Pausar conjunto" and x.campana_id == camp_id]
            acc[:] = [x for x in acc if x.campana_id != camp_id]
            acc.append(Accion(
                prioridad="alta", tipo="Pausar campaña", categoria="pausar", nivel="campaña", campana=nombre,
                campana_id=camp_id,
                que="Apagar la campaña completa y pasar su presupuesto a la campaña con mejor costo por resultado.",
                porque=[f"Ninguno de sus {len(cjs)} conjuntos llega a un costo aceptable:"] + [f"• {m}" for m in motivos],
                como=["Administrador de anuncios → pestaña Campañas.", f"Desactivá el interruptor de «{nombre}».",
                      "Sumá su presupuesto diario a la campaña con mejor CPA en pasos de hasta 20 % cada 3-4 días.",
                      "Antes de relanzarla, cambiá la oferta, el público o los creativos: no la reactives igual."],
                impacto=f"Libera ~{fmt.moneda(gasto, mon)} {por_periodo}.", monto=gasto))
            cj_pausados -= {cj["id"] for cj in cjs}

    # Nada que hacer sobre anuncios o ajustes de un conjunto que se pausa
    acc[:] = [x for x in acc if not (x.conjunto_id in cj_pausados and x.tipo != "Pausar conjunto")]

    # No proponer unificar conjuntos en una campaña donde ya se pausan conjuntos
    camp_con_pausa = {x.campana_id for x in acc if x.tipo == "Pausar conjunto"}
    acc[:] = [x for x in acc if not (x.tipo == "Unificar conjuntos" and x.campana_id in camp_con_pausa)]

    # "Agregar creativos" sobra si ya se pide reemplazar un anuncio en ese conjunto
    con_reemplazo = {x.conjunto_id for x in acc if x.tipo == "Reemplazar anuncio"}
    acc[:] = [x for x in acc if not (x.tipo == "Agregar creativos" and x.conjunto_id in con_reemplazo)]

    # Máximo 3 "Duplicar ganador" (los de mayor inversión)
    ganadores = sorted((x for x in acc if x.tipo == "Duplicar ganador"), key=lambda x: -x.monto)
    for x in ganadores[3:]:
        acc.remove(x)
