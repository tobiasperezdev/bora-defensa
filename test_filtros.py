from filtros import evaluar_aviso

r1 = evaluar_aviso("tercera", "Contrataciones", "EJÉRCITO ARGENTINO", "Licitación Pública 10/2026 — Llamado a ofertas", "EX-2026-123456-APN-EA")
assert r1 and r1["dominio"] == "defensa" and r1["vinculo"] == "directo" and r1["etapa"] == "Llamado"

r2 = evaluar_aviso("primera", "Resoluciones Sintetizadas", "CONAE", "Resolución Sintetizada 12/2026 — Estación terrena", "Mantenimiento en Falda del Cañete")
assert r2 and r2["dominio"] == "satelital" and "Falda del Cañete (CETT)" in r2["ubicaciones_geo"]

r3 = evaluar_aviso("primera", "Resoluciones", "ARSAT", "Provisión de capacidad satelital en banda Ka", "Órbita geoestacionaria")
assert r3 and r3["dominio"] == "satelital" and "ARSAT" in r3["etiquetas"]

r4 = evaluar_aviso("primera", "Avisos Oficiales", "INVAP", "Contrato de radar y enlace satelital", "")
assert r4 and r4["dominio"] == "dual"

assert evaluar_aviso("primera", "Resoluciones", "ARSAT", "Ampliación de red federal de fibra óptica REFEFO", "") is None
assert evaluar_aviso("primera", "Resoluciones", "INVAP", "Obra en centro de medicina nuclear y radioterapia", "") is None
assert evaluar_aviso("tercera", "Contrataciones", "SECRETARÍA DE COMERCIO", "Defensa del Consumidor: soporte", "") is None
assert evaluar_aviso("tercera", "Contrataciones", "VIALIDAD", "Instalación de radares viales y fotomultas", "") is None

r5 = evaluar_aviso("primera", "RESOLUCIONES", "MINISTERIO DE DEFENSA", "Resolución 936/2026", "Organismo en la órbita del Ministerio de Defensa. EX-2026-62189287- -APN-DRRHH#SMN")
assert r5 and r5["dominio"] == "defensa" and r5["expediente"] == "EX-2026-62189287-APN-DRRHH#SMN"

r6 = evaluar_aviso("tercera", "ADJUDICACIONES - ADJUDICACIONES", "ARMADA ARGENTINA", "Licitación Pública 608/2026", "UOC: 38/4 - INTENDENCIA NAVAL MAR DEL PLATA Ejercicio: 2026 Objeto: Servicio cantina. Retiro del Pliego de Bases")
assert r6 and r6["etapa"] == "Adjudicación" and r6["resumen"].startswith("INTENDENCIA NAVAL MAR DEL PLATA —")

print("OK: todos los casos de prueba pasaron.")