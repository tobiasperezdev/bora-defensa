import re
import unicodedata

SECCIONES_PERMITIDAS = ("primera", "tercera")

SUBSECCIONES_EXCLUIDAS = (
    "convenciones colectivas de trabajo",
    "avisos oficiales anteriores",
)

# --- DEFENSA / MILITAR (DIRECTO) ---
DEFENSA_DIRECTO = {
    "MinDef": (
        r"\bministerio de defensa\b|"
        r"\bsecretaria de (?:estrategia|asuntos|investigacion).*defensa\b"
    ),
    "EMCO": (
        r"\bestado mayor conjunto\b|\bcomando operacional de las fuerzas armadas\b|"
        r"\bcomando conjunto aeroespacial\b|\bcomando conjunto de transporte\b|"
        r"\bcomando conjunto de proteccion civil\b"
    ),
    "EA": (
        r"\bejercito argentino\b|\bestado mayor general del ejercito\b|"
        r"\bcolegio militar de la nacion\b|\baviacion de ejercito\b|"
        r"\bescuela superior de guerra\b|\bliceo militar\b|"
        r"\bregimiento de (?:infanteria|caballeria|artilleria|ingenieros|comunicaciones|asaltos?)\b|"
        r"\bbatallon de (?:ingenieros|comunicaciones|inteligencia|arsenales|intendencia|mantenimiento|aviacion)\b|"
        r"\bbrigada (?:blindada|mecanizada|de monte|de montana|paracaidista)\b|"
        r"\bfuerza de despliegue rapido\b"
    ),
    "ARA": (
        r"\barmada argentina\b|\bestado mayor general de la armada\b|"
        r"\bdireccion general del material de la armada\b|"
        r"\bescuela naval militar\b|\bliceo naval\b|"
        r"\binfanteria de marina\b|\bbatallon de infanteria de marina\b|"
        r"\bcomando de la flota de mar\b|\bcomando de aviacion naval\b|"
        r"\bbase naval\b|\barsenal naval\b|\bhospital naval\b|\bintendencia naval\b"
    ),
    "FAA": (
        r"\bfuerza aerea(?: argentina)?\b|\bestado mayor general de la fuerza aerea\b|"
        r"\blineas aereas del estado\b|\bescuela de aviacion militar\b|"
        r"\bliceo aeronautico militar\b|\bbrigada aerea\b|\bbase aerea militar\b|"
        r"\barea (?:de )?material (?:rio cuarto|quilmes)\b|\bhospital aeronautico\b"
    ),
    "Ciberdefensa": r"\bciberdefensa\b|\bcomando conjunto de ciberdefensa\b",
    "COCOANTAR": r"\bcomando conjunto antartico\b|\bcocoantar\b",
    "CITEDEF": r"\bcitedef\b|\binvestigaciones cientificas y tecnicas para la defensa\b",
    "SHN": r"\bservicio de hidrografia naval\b",
    "FM": r"\bfabricaciones militares\b|\bfmse\b",
    "FAdeA": r"\bfadea\b|\bfabrica argentina de aviones\b",
    "TANDANOR": r"\btandanor\b|\bcomplejo industrial y naval argentino\b|\bcinar\b",
    "IOSFA": r"\biosfa\b|\binstituto de obra social de las fuerzas armadas\b",
    "IAF": r"\binstituto de ayuda financiera\b",
    "UNDEF / FADENA": (
        r"\buniversidad de la defensa(?: nacional)?\b|\bundef\b|\bfadena\b|"
        r"\bfacultad de la defensa nacional\b"
    ),
    "COVIARA": r"\bcoviara\b",
    "Sastrería Militar": r"\bsastreria militar\b",
}

# Siglas y sufijos de expediente sensibles a mayúsculas (evita falsos positivos)
SIGLAS_DEFENSA_DIRECTO_MAYUS = {
    "MinDef": r"EX-\d{4}-\d+\S*#MD\b",
    "EMCO": r"\bE\.?M\.?C\.?O\.?\b|#EMCO\b",
    "EA": r"\bE\.?M\.?G\.?E\.?\b|#EA\b",
    "ARA": r"\bE\.?M\.?G\.?A\.?\b|\bCOFM\b|\bBIM\s*[1-5]\b|#ARA\b",
    "FAA": r"\b(?:E\.?M\.?G\.?F\.?A\.?A?\.?|LADE)\b|#FAA\b",
    "CITEDEF": r"#CITEDEF\b",
    "SHN": r"\bS\.?H\.?N\.?\b|#SHN\b",
    "IAF": r"\bIAF\b",
    "FM": r"\bF\.?M\.?S\.?E\.?\b|\bFM\s+S\.?E\.?\b",
}

# --- DEFENSA (POSIBLE / RELACIONADO) ---
DEFENSA_POSIBLE = {
    "IGN": r"\binstituto geografico nacional\b",
    "SMN": r"\bservicio meteorologico nacional\b",
    "Antártida": r"\bcampana antartica\b|\bbase (?:marambio|esperanza|belgrano|orcadas|carlini|san martin|petrel)\b",
}

SIGLAS_DEFENSA_POSIBLE_MAYUS = {
    "IGN": r"\bIGN\b|#IGN\b",
    "SMN": r"\bSMN\b|#SMN\b",
}

# Solo se agrega si no hubo ninguna fuerza u organismo específico detectado
DEFENSA_GENERAL = {
    "Defensa (general)": r"\bdefensa nacional\b|\bservicio militar\b|\bradar(?:es|izacion)?\b|\bmilitares?\b",
}

# --- ESPACIAL / SATELITAL ---
SATELITAL_DIRECTO = {
    "CONAE": r"\bconae\b|\bcomision nacional de actividades espaciales\b",
    "VENG": r"\bvehiculo espacial nueva generacion\b",
    "CEATSA": r"\bceatsa\b|\bcentro de ensayos de alta tecnologia\b",
    "Satélites Arg.": (
        r"\bsaocom\b|\bsabia[- ]?mar\b|\btronador(?:\s+ii)?\b|\biscul\b|"
        r"\bsatellogic\b|\binnova\s+space\b|\btlon\s+space\b|\barsat[- ]?[123]\b|\bsg[- ]?1\b"
    ),
    "Infra. Espacial": (
        r"\bcentro espacial\s+(?:teofilo tabanera|punta indio)\b|"
        r"\bestacion(?:es)? terrena(?:s)?\b|\blanzador(?:es)? espacial(?:es)?\b|"
        r"\bvehiculo(?:s)? lanzador(?:es)?\b|\bplan espacial nacional\b|\bactividad(?:es)? espacial(?:es)?\b"
    ),
}

SIGLAS_SATELITAL_MAYUS = {
    "CONAE": r"#CONAE\b",
    "VENG": r"\bVENG\b",
}

# Evita falsos positivos como "en la órbita del Ministerio de Defensa"
CONTEXTO_SATELITAL = re.compile(
    r"\b(?:"
    r"satelit(?:e|es|al|ales)|orbital(?:es)?|"
    r"orbita(?:s)?\s+(?:terrestre|baja|media|alta|polar|heliosincronica|geoestacionaria|de\s+transferencia|satelital|espacial|leo|meo|geo)|"
    r"puesta\s+en\s+orbita|geoestacionari[oa]s?|"
    r"transpondedor(?:es)?|telemetria|constelacion(?:es)?(?:\s+satelital(?:es)?)?|"
    r"banda\s+(?:ka|ku|x|s|l)|estacion(?:es)?\s+terrena(?:s)?|"
    r"lanzamiento(?:s)?\s+espacial(?:es)?|carga(?:s)?\s+util(?:es)?|"
    r"microsatelit(?:e|es)|nanosatelit(?:e|es)|cubesat(?:s)?|espectro\s+satelital|"
    r"segmento\s+terreno|segmento\s+espacial|teledeteccion|observacion\s+de\s+la\s+tierra"
    r")\b"
)

CONTEXTO_MILITAR_INVAP = re.compile(
    r"\b(?:radar(?:es|izacion)?|sonar|defensa|militar(?:es)?|fuerza(?:s)?\s+armada(?:s)?|"
    r"ejercito|armada|fuerza\s+aerea|ciberdefensa|uav|drone?s?\s+tactico|vigilancia\s+aerea|rpa)\b"
)

EXCLUSIONES_CABECERA = re.compile(
    r"\b(?:"
    r"defensa del consumidor|defensa de la competencia|defensa civil|"
    r"defensoria del pueblo|defensor del pueblo|ministerio publico de la defensa|"
    r"defensa publica|derecho de defensa|defensa en juicio|defensa penal|"
    r"radares?\s+vial(?:es)?|fotomultas?|cinemometro(?:s)?|seguridad vial|control de velocidad|"
    r"ciudad(?:es)?\s+satelit(?:e|es)|barrio(?:s)?\s+satelit(?:e|es)|"
    r"sucursal(?:es)?\s+satelit(?:e|es)|oficina(?:s)?\s+satelit(?:e|es)|"
    r"consultorio(?:s)?\s+satelit(?:e|es)|reunion(?:es)?\s+satelit(?:e|es)"
    r")\b"
)

EXCLUSION_ARSAT_NO_SAT = re.compile(
    r"\b(?:fibra optica|refefo|tda|television digital abierta|red federal de fibra)\b"
)

EXCLUSION_INVAP_CIVIL = re.compile(
    r"\b(?:radioterapia|medicina nuclear|ciclotron|reactor(?:es)? de investigacion medica|cnea|hospital|centro de medicina)\b"
)

UBICACIONES_DICT = {
    "CABA": r"\b(?:caba|ciudad autonoma de buenos aires)\b",
    "Buenos Aires": r"\bprovincia de buenos aires\b|\bbahia blanca\b|\bmar del plata\b|\btandil\b|\bzarate\b",
    "Campo de Mayo": r"\bcampo de mayo\b",
    "El Palomar": r"\bel palomar\b",
    "Puerto Belgrano": r"\bpuerto belgrano\b|\bpunta alta\b",
    "Punta Indio / Pipinas": r"\bpunta indio\b|\bpipinas\b",
    "Benavídez": r"\bbenavidez\b",
    "Córdoba": r"\bcordoba\b|\brio cuarto\b|\bescuela de aviacion militar\b",
    "Falda del Cañete (CETT)": r"\bfalda del canete\b|\bteofilo tabanera\b",
    "Tierra del Fuego / Ushuaia": r"\bushuaia\b|\btierra del fuego\b|\brio grande\b",
    "Tolhuin": r"\btolhuin\b",
    "Río Negro / Bariloche": r"\bbariloche\b|\brio negro\b",
    "Mendoza / Malargüe": r"\bmendoza\b|\bel plumerillo\b|\bmalargue\b",
    "Corrientes": r"\bcorrientes\b|\bmonte caseros\b|\bcuruzu cuatia\b",
    "Entre Ríos": r"\bentre rios\b|\bvillaguay\b|\bparana\b",
    "Misiones": r"\bmisiones\b|\bposadas\b|\biguazu\b",
    "Santa Cruz": r"\bsanta cruz\b|\brio gallegos\b|\bcomandante luis piedrabuena\b",
    "Chubut": r"\bchubut\b|\bcomodoro rivadavia\b|\bpuerto madryn\b",
    "Neuquén": r"\bneuquen\b|\bzapala\b|\bbajada del agrio\b",
    "Salta": r"\bsalta\b",
    "Antártida": r"\bantartida\b|\bbase marambio\b|\bbase esperanza\b|\bbase belgrano\b",
}

RE_EXPEDIENTE = re.compile(
    r"\bEX-\d{4}-\d+(?:\s*-\s*[A-Z0-9#-]+)+\b", re.IGNORECASE
)

RE_NUMERO_NORMA = re.compile(
    r"\b("
    r"(?:Decreto|Decision Administrativa|Resolucion Sintetizada|Resolucion|Disposicion|Ley|"
    r"Licitacion Publica|Licitacion Privada|Contratacion Directa|Concurso Publico|Concurso Privado)"
    r"\s+(?:N[°ºo.]?\s*)?[\d./-]+(?:/\d{2,4})?"
    r")\b",
    re.IGNORECASE,
)

REGLAS_TIPO_CONTRATACION = [
    ("Licitación Pública", r"\blicitacion publica\b"),
    ("Licitación Privada", r"\blicitacion privada\b"),
    ("Contratación Directa", r"\bcontratacion directa\b"),
    ("Concurso Público", r"\bconcurso publico\b"),
    ("Concurso Privado", r"\bconcurso privado\b"),
    ("Venta / Ofrecimiento", r"\bventa y ofrecimiento\b|\bsubasta\b|\bremate\b"),
    ("Dictamen de Evaluación", r"\bdictamen(?:es)? de evaluacion\b"),
]

REGLAS_ETAPA_CONTRATACION = [
    ("Dictamen de Evaluación", r"\bdictamen(?:es)? de evaluacion\b"),
    ("Preadjudicación", r"\bpreadjudica"),
    ("Adjudicación", r"\badjudica"),
    ("Prórroga / Circular", r"\bprorroga\b|\bcircular\b|\bmodificacion\b"),
    ("Desierta / Fracasada", r"\bdesierta\b|\bfracasada\b|\bdejase sin efecto\b"),
    (
        "Llamado",
        r"\bllamado\b|\bconvoca\b|\bapertura de ofertas\b|\bretiro del pliego\b|"
        r"\bpresentacion de ofertas\b|\brecepcion de ofertas\b|\bconsulta(?:s)? del pliego\b",
    ),
]


def normalizar(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto or "")
    sin_tildes = "".join(c for c in nfkd if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sin_tildes).lower().strip()


def sin_tildes_conservando_mayus(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _buscar_regla(texto: str, reglas: list[tuple[str, str]]) -> str | None:
    for etiqueta, patron in reglas:
        if re.search(patron, texto):
            return etiqueta
    return None


def clasificar_tipo_primera(subseccion: str, titulo: str) -> str:
    ref = normalizar(f"{subseccion} {titulo}")
    reglas = [
        ("Resolución Sintetizada", r"\bresolucion(?:es)? sintetizada"),
        ("Decisión Administrativa", r"\bdecision(?:es)? administrativa"),
        ("Decreto", r"\bdecretos?\b"),
        ("Ley", r"\bleyes?\b"),
        ("Resolución / Disposición", r"\bresolucion(?:es)?\b|\bdisposicion(?:es)?\b"),
        ("Aviso Oficial", r"\bavisos? oficiales?\b"),
    ]
    return _buscar_regla(ref, reglas) or subseccion.strip() or "Sin clasificar"


def clasificar_contratacion(titulo: str, cuerpo: str, subseccion: str = "") -> tuple[str, str]:
    tit_n = normalizar(titulo)
    sub_n = normalizar(subseccion)
    cue_n = normalizar(cuerpo[:800])

    tipo = (
        _buscar_regla(tit_n, REGLAS_TIPO_CONTRATACION)
        or _buscar_regla(sub_n, REGLAS_TIPO_CONTRATACION)
        or _buscar_regla(cue_n, REGLAS_TIPO_CONTRATACION)
        or "Contratación / Otro"
    )
    etapa = (
        _buscar_regla(tit_n, REGLAS_ETAPA_CONTRATACION)
        or _buscar_regla(sub_n, REGLAS_ETAPA_CONTRATACION)
        or _buscar_regla(cue_n, REGLAS_ETAPA_CONTRATACION)
        or "Sin especificar"
    )
    return tipo, etapa


def extraer_expediente(texto_original: str) -> str | None:
    m = RE_EXPEDIENTE.search(texto_original or "")
    if not m:
        return None
    limpio = re.sub(r"\s+", "", m.group(0)).upper()
    return re.sub(r"-{2,}", "-", limpio)


def extraer_numero_norma(titulo: str, cuerpo: str = "") -> str | None:
    texto_sin_tildes = sin_tildes_conservando_mayus(f"{titulo} {cuerpo[:400]}")
    m = RE_NUMERO_NORMA.search(texto_sin_tildes)
    return re.sub(r"\s+", " ", m.group(1)).strip() if m else None


def generar_sintesis(titulo: str, cuerpo: str = "", max_chars: int = 280, seccion: str = "") -> str:
    base = re.sub(r"\s+", " ", (cuerpo or "").strip())
    if not base:
        return ""

    if seccion == "tercera":
        m_obj = re.search(
            r"\bObjeto:\s*(.+?)(?=\s+(?:Retiro del Pliego|Presentaci[oó]n de ofertas|Consultas?|"
            r"Lugar y|Valor del Pliego|Observaciones|Texto del Aviso|e\.\s*\d{2}/\d{2}/)|$)",
            base,
            flags=re.IGNORECASE,
        )
        m_uoc = re.search(
            r"\bUOC:\s*[\d/]+\s*-\s*(.+?)(?=\s+(?:Ejercicio|Clase|Modalidad|Expediente|Objeto):)",
            base,
            flags=re.IGNORECASE,
        )
        if m_obj:
            obj = m_obj.group(1).strip()
            base = f"{m_uoc.group(1).strip()} — {obj}" if m_uoc else obj
    else:
        base = re.sub(
            r"^(?:ciudad autonoma de buenos aires|ciudad de buenos aires)\s*,\s*[^.]*?(?:20\d{2})\.?\s*",
            "",
            base,
            flags=re.IGNORECASE,
        ).strip()
        m_res = re.search(
            r"\b(?:RESUELVE|DECRETA|DISPONE|DECIDE)\s*:\s*(.+)",
            base,
            flags=re.IGNORECASE,
        )
        if m_res:
            base = m_res.group(1).strip()

    if not base or normalizar(base) == normalizar(titulo):
        return ""
    if len(base) <= max_chars:
        return base
    corte = base[:max_chars].rsplit(" ", 1)[0]
    return f"{corte}…"


def _agregar_match(mapa_dict: dict[str, str], texto: str, etiquetas: set[str], motivos: set[str]) -> None:
    for tag, patron in mapa_dict.items():
        m = re.search(patron, texto)
        if m:
            etiquetas.add(tag)
            motivos.add(m.group(0).strip())


def evaluar_aviso(
    seccion: str,
    subseccion: str,
    organismo: str,
    titulo: str,
    cuerpo: str = "",
) -> dict | None:
    if seccion not in SECCIONES_PERMITIDAS:
        return None

    sub_norm = normalizar(subseccion)
    if any(excl in sub_norm for excl in SUBSECCIONES_EXCLUIDAS):
        return None

    texto_orig = f"{organismo} {titulo} {cuerpo}"
    cabecera_norm = normalizar(f"{organismo} {titulo}")
    if EXCLUSIONES_CABECERA.search(cabecera_norm):
        return None

    texto_norm = normalizar(texto_orig)
    texto_mayus = sin_tildes_conservando_mayus(texto_orig)

    def_dir, def_pos = set(), set()
    sat_dir, sat_pos = set(), set()
    motivos = set()

    _agregar_match(DEFENSA_DIRECTO, texto_norm, def_dir, motivos)
    _agregar_match(SIGLAS_DEFENSA_DIRECTO_MAYUS, texto_mayus, def_dir, motivos)
    _agregar_match(DEFENSA_POSIBLE, texto_norm, def_pos, motivos)
    _agregar_match(SIGLAS_DEFENSA_POSIBLE_MAYUS, texto_mayus, def_pos, motivos)

    _agregar_match(SATELITAL_DIRECTO, texto_norm, sat_dir, motivos)
    _agregar_match(SIGLAS_SATELITAL_MAYUS, texto_mayus, sat_dir, motivos)

    m_ctx_sat = CONTEXTO_SATELITAL.search(texto_norm)

    if re.search(r"\barsat\b", texto_norm):
        if m_ctx_sat:
            sat_dir.add("ARSAT")
            motivos.add("arsat")
            motivos.add(m_ctx_sat.group(0).strip())
        elif EXCLUSION_ARSAT_NO_SAT.search(texto_norm):
            pass

    if re.search(r"\binvap\b", texto_norm):
        es_mil = bool(CONTEXTO_MILITAR_INVAP.search(texto_norm))
        es_sat = bool(m_ctx_sat)
        if es_mil:
            def_dir.add("INVAP")
            motivos.add("invap")
        if es_sat:
            sat_dir.add("INVAP")
            motivos.add("invap")
        if not es_mil and not es_sat and not EXCLUSION_INVAP_CIVIL.search(texto_norm):
            def_pos.add("INVAP")
            motivos.add("invap")

    if not def_dir and not def_pos:
        _agregar_match(DEFENSA_GENERAL, texto_norm, def_pos, motivos)

    if re.search(r"\benacom\b", texto_norm) and m_ctx_sat:
        sat_pos.add("ENACOM (Sat.)")
        motivos.add("enacom")
        motivos.add(m_ctx_sat.group(0).strip())

    if not sat_dir and not sat_pos and m_ctx_sat:
        sat_pos.add("Satelital (otros)")
        motivos.add(m_ctx_sat.group(0).strip())

    if not def_dir and not sat_dir:
        solo_radar = def_pos == {"Defensa (general)"} and re.search(
            r"\b(?:vial|transito|velocidad|fotomulta)\b", texto_norm
        )
        if solo_radar:
            return None

    tiene_def = bool(def_dir or def_pos)
    tiene_sat = bool(sat_dir or sat_pos)
    if not tiene_def and not tiene_sat:
        return None

    if tiene_def and tiene_sat:
        dominio = "dual"
    elif tiene_sat:
        dominio = "satelital"
    else:
        dominio = "defensa"

    vinculo = "directo" if (def_dir or sat_dir) else "posible"
    etiquetas = sorted(def_dir | def_pos | sat_dir | sat_pos)
    ubicaciones = [lugar for lugar, patron in UBICACIONES_DICT.items() if re.search(patron, texto_norm)]

    if seccion == "primera":
        tipo_acto = clasificar_tipo_primera(subseccion, titulo)
        etapa = None
    else:
        tipo_acto, etapa = clasificar_contratacion(titulo, cuerpo, subseccion)

    return {
        "dominio": dominio,
        "vinculo": vinculo,
        "etiquetas": etiquetas,
        "motivo_match": sorted(motivos)[:5],
        "tipo_acto": tipo_acto,
        "etapa": etapa,
        "numero_norma": extraer_numero_norma(titulo, cuerpo),
        "expediente": extraer_expediente(texto_orig),
        "ubicaciones_geo": ubicaciones,
        "resumen": generar_sintesis(titulo, cuerpo, seccion=seccion),
        "fuente_resumen": "oficial",
    }