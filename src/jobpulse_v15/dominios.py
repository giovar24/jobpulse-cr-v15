"""Dominios: el vocabulario COMPARTIDO entre la oferta y el CV.

Por que existe (regla C, decidida por el usuario el 2026-12-06; ver
``docs/PLAN_MEJORAS.md`` §6.4):

    "lo que busca es que el programa pueda resovler cuando es uno u otro" ...
    "se debe tomar todo el contexto de la oferta laboral con todo el contexto
    de el cv para tomar una desicion, no es solo tomar una cantidad de
    palabras que contengan el resultado ... es mas concepto que una
    informacion exacta"

El matching actual evalua **requisito por requisito** y el perfil solo aporta
4 categorias + la **suma** total de anos. Eso produce un dato falso: con
16 anos totales, ``cumple_experience`` dice que cumples "2+ years of
technical support" contando los 9 anos de *recepcion de materiales* como si
fueran de soporte tecnico.

Un **dominio** es un area de trabajo ("soporte-ti", "networking",
"desarrollo-software"...). Con dominios, los anos se comparan en el
dominio que la oferta PIDE, no en la suma global.

Este modulo es el sustituto DETERMINISTA del embedding que se elimino el
2026-11-11 (``docs/PLAN_MEJORAS.md`` §6.3): el mapeo de frases a dominios
lo hace la tabla ``dominio_alias`` (semilla del sistema, en la migracion
032), no un modelo. El embedding solo serviria como *sugestor* para alias
que faltan, nunca como juez.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable, Mapping, Sequence

# --------------------------------------------------------------------------
# Normalizacion de texto para comparar aliases
# --------------------------------------------------------------------------

#: Caracteres que se colapsan a un espacio (signos de puntuacion, comillas,
#: parentesis, guion, etc.). "Service Desk (L1)" -> "service desk l1".
_NO_ALFA = re.compile(r"[^a-z0-9áéíóúüñ]+")

#: Palabras vacias que no aportan al dominio (se quitan antes de comparar).
_STOP = frozenset(
    {
        "de", "del", "la", "las", "el", "los", "y", "o", "u", "a", "al", "en",
        "para", "por", "con", "the", "of", "and", "or", "in", "for", "to",
        "a", "an", "at", "on", "with", "experiencia", "experience", "anos",
        "years", "year",
    }
)


def normalizar(texto: str) -> str:
    """Minúsculas, sin acentos, sin puntuación, espacios colapsados.

    Los acentos se PLEGAN (``logística`` → ``logistica``): los alias de la
    semilla están escritos sin acento (``soporte tecnico``) y el texto real
    de los avisos viene acentuado. Sin el pliegue, "atención al cliente"
    nunca casaba con el alias "atencion al cliente" (medido 2026-12-08).
    """
    limpio = _NO_ALFA.sub(" ", _plegar_acentos(str(texto or "").lower()))
    return " ".join(limpio.split())


def _plegar_acentos(texto: str) -> str:
    """``á`` → ``a``, ``ñ`` → ``n`` (NFD + quitar marcas combinantes)."""
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(
        ch for ch in descompuesto if not unicodedata.combining(ch)
    )


def _tokens_significativos(texto: str) -> list[str]:
    return [t for t in normalizar(texto).split() if t and t not in _STOP]


def normalizar_evidencia(texto: str) -> str:
    """Normaliza una FRASE para comparar citas con evidencia.

    Igual que ``normalizar`` pero conserva los NUMEROS (los "2+ years" son
    la parte que distingue una cita de otra) y quita las palabras vacias:
    "2+ years of technical support" -> "2 years technical support".
    """
    limpio = _NO_ALFA.sub(" ", _plegar_acentos(str(texto or "").lower()))
    tokens = [t for t in limpio.split() if t and t not in _STOP]
    return " ".join(tokens)


# --------------------------------------------------------------------------
# Resolucion: texto libre -> dominios
# --------------------------------------------------------------------------

#: Un alias mas largo que otro gana (mas especifico): "service desk analyst"
#: gana sobre "service desk".
def _ordenar_aliases(aliases: Sequence[tuple[str, str, float]]) -> list[tuple[str, str, float]]:
    return sorted(aliases, key=lambda item: (-len(item[0]), item[0]))


def cargar_aliases(connection: Any) -> list[tuple[str, str, float]]:
    """Alias activos de la BD: ``(alias, dominio, peso)``, mas largo primero."""
    filas = connection.execute(
        """
        SELECT a.alias, a.dominio, a.peso
        FROM dominio_alias a
        JOIN dominio d ON d.codigo = a.dominio
        WHERE d.activa = 1
        """
    ).fetchall()
    return _ordenar_aliases(
        (str(f["alias"]), str(f["dominio"]), float(f["peso"] or 1.0)) for f in filas
    )


def resolver(
    texto: str,
    aliases: Sequence[tuple[str, str, float]],
    *,
    minimo_peso: float = 0.5,
) -> dict[str, float]:
    """Dominios que un texto menciona, con su peso (0-1).

    Determinista: busca aliases como FRASES COMPLETAS dentro del texto
    normalizado. Un alias que aparece literal pesa ``peso``; el peso no se
    penaliza por estar en un texto largo (no es un modelo de similitud: es
    "este texto NOMBRA este dominio").

    Devuelve ``{dominio: peso}`` con el peso MAYOR si el mismo dominio sale
    por varios aliases.
    """
    if not texto:
        return {}
    normalizado = " " + normalizar(texto) + " "
    encontrados: dict[str, float] = {}
    for alias, dominio, peso in aliases:
        if peso < minimo_peso:
            continue
        aguja = " " + normalizar(alias) + " "
        if aguja in normalizado:
            actual = encontrados.get(dominio, 0.0)
            if peso > actual:
                encontrados[dominio] = peso
    return encontrados


def dominios_de_texto(
    connection: Any,
    texto: str,
    *,
    minimo_peso: float = 0.5,
) -> dict[str, float]:
    """Atajo: resuelve un texto contra los aliases de la BD."""
    return resolver(texto, cargar_aliases(connection), minimo_peso=minimo_peso)


# --------------------------------------------------------------------------
# GRUPOS DE DOMINIOS (campos de mercado)
# --------------------------------------------------------------------------
#
# El mapa de dominios es MAS FINO que el mercado: "soporte-ti" (helpdesk),
# "service-desk" (mesa de ayuda) y "atencion-cliente" (call center) son, para
# una oferta, el MISMO campo de mercado ("atencion de usuario"). Sin agrupar,
# el motor penaliza por la artificialidad del mapa: 6.5 anos de soporte-ti
# NO reaching "7 years of desktop support" porque los otros 3.3 anos estan
# en service-desk.
#
# Un grupo tiene:
#   * dominios PRIMARIOS: el campo es ESSO, con peso 1.0.
#   * dominios SECUNDARIOS: el campo es PARECIDO, con peso menor (aportan,
#     pero no son lo mismo).
#
# "customer service" (call center) NO es lo mismo que "desktop support"
# (soporte tecnico): por eso `atencion-cliente` es SECUNDARIO de
# `soporte-usuario`, no primario. Los grupos se definen con una RELACION
# many-to-many, no anidando dominios (un dominio puede pertenecer a varios
# grupos: "soporte-ti" esta en "soporte-usuario" y en "infra-ti").
GRUPOS: dict[str, dict[str, Any]] = {
    "soporte-usuario": {
        "nombre": "Atencion de usuario",
        "primarios": ["soporte-ti", "service-desk"],
        "secundarios": [("atencion-cliente", 0.3)],
    },
    "infra-ti": {
        "nombre": "Infraestructura TI",
        "primarios": ["soporte-ti", "service-desk", "infraestructura"],
        "secundarios": [("networking", 0.8)],
    },
    "software": {
        "nombre": "Ingenieria de software",
        "primarios": ["desarrollo-software", "web-dev"],
        "secundarios": [("qa", 0.6), ("devops", 0.6)],
    },
    "redes": {
        "nombre": "Redes y comunicaciones",
        "primarios": ["networking"],
        "secundarios": [("soporte-ti", 0.4), ("infraestructura", 0.5)],
    },
    "gestion-equipo": {
        "nombre": "Gestion de equipo tecnico",
        "primarios": ["gestion-tecnica", "liderazgo"],
        "secundarios": [("desarrollo-software", 0.3)],
    },
}


def cargar_grupos(connection: Any) -> dict[str, dict[str, Any]]:
    """Grupos de dominios de la BD (tabla ``dominio_grupo``).

    Si la tabla no existe (base sin la migracion 032), devuelve los grupos
    del codigo (semilla) para que el modulo no dependa del esquema.
    """
    hay_tabla = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='dominio_grupo'"
    ).fetchone()
    if not hay_tabla:
        return dict(GRUPOS)
    filas = connection.execute(
        """
        SELECT g.codigo, g.nombre, m.dominio, m.peso
        FROM dominio_grupo g
        JOIN dominio_grupo_miembro m ON m.grupo = g.codigo
        ORDER BY g.codigo, m.peso DESC, m.dominio
        """
    ).fetchall()
    if not filas:
        return dict(GRUPOS)
    grupos: dict[str, dict[str, Any]] = {}
    for f in filas:
        grupo = grupos.setdefault(
            str(f["codigo"]), {"nombre": str(f["nombre"]), "miembros": {}}
        )
        grupo["miembros"][str(f["dominio"])] = float(f["peso"] or 1.0)
    return grupos


def anios_por_grupo(
    anios_dominio: Mapping[str, float],
    grupos: Mapping[str, Mapping[str, Any]],
) -> dict[str, float]:
    """Anos acumulados por GRUPO (dominio -> grupo -> anos con peso).

    Los anos de un dominio se suman a cada grupo al que pertenece, con el
    peso del grupo (1.0 = primario, <1.0 = secundario).
    """
    salida: dict[str, float] = {}
    for codigo, grupo in grupos.items():
        miembros = grupo.get("miembros")
        if miembros is None:
            # Grupo de la semilla (codigo): primario=1.0, secundario con su peso.
            miembros = {d: 1.0 for d in grupo.get("primarios", [])}
            for par in grupo.get("secundarios", []):
                if isinstance(par, (tuple, list)) and len(par) == 2:
                    miembros[par[0]] = float(par[1])
        total = 0.0
        for dominio, peso in miembros.items():
            total += float(anios_dominio.get(dominio, 0.0)) * float(peso)
        if total > 0:
            salida[codigo] = total
    return salida


# --------------------------------------------------------------------------
# Anios por dominio (lado del CV)
# --------------------------------------------------------------------------

def anios_por_dominio(connection: Any) -> dict[str, float]:
    """Suma de anos del perfil POR DOMINIO.

    Solo cuenta hechos que son EXPERIENCIA (los que tienen ``anos``). Un
    hecho de certificacion o proyecto no aporta anos: aporta EVIDENCIA de
    capacidad, que es otra cosa (y la regla C la pondera aparte).
    """
    filas = connection.execute(
        """
        SELECT pfd.dominio, SUM(pfd.anos) AS total
        FROM profile_fact_dominio pfd
        WHERE pfd.anos IS NOT NULL AND pfd.anos > 0
        GROUP BY pfd.dominio
        """
    ).fetchall()
    return {str(f["dominio"]): float(f["total"]) for f in filas}


def hechos_por_dominio(connection: Any) -> dict[str, list[dict[str, Any]]]:
    """Hechos del perfil asignados a cada dominio (con su categoria)."""
    filas = connection.execute(
        """
        SELECT pfd.dominio, pfd.profile_fact_id, pfd.anos, pfd.confianza,
               pfd.fuente, f.category, f.value_code, f.value_text,
               f.qualifier, f.numeric_value, f.unit
        FROM profile_fact_dominio pfd
        JOIN candidate_profile_facts f
          ON f.profile_fact_id = pfd.profile_fact_id
        ORDER BY pfd.dominio, pfd.profile_fact_id
        """
    ).fetchall()
    salida: dict[str, list[dict[str, Any]]] = {}
    for f in filas:
        salida.setdefault(str(f["dominio"]), []).append(
            {
                "profile_fact_id": f["profile_fact_id"],
                "anos": f["anos"],
                "confianza": f["confianza"],
                "fuente": f["fuente"],
                "category": f["category"],
                "value_code": f["value_code"],
                "value_text": f["value_text"],
                "qualifier": f["qualifier"],
                "numeric_value": f["numeric_value"],
                "unit": f["unit"],
            }
        )
    return salida


# --------------------------------------------------------------------------
# Asignacion: que hechos del perfil pertenecen a que dominio
# --------------------------------------------------------------------------

def asignar_fact(
    connection: Any,
    profile_fact_id: int,
    dominios: Mapping[str, float],
    *,
    fuente: str = "regla",
) -> int:
    """Asigna un hecho del perfil a uno o mas dominios (idempotente).

    Devuelve cuantas asignaciones se escribieron.
    """
    escritos = 0
    for dominio, peso in dominios.items():
        existe = connection.execute(
            "SELECT 1 FROM dominio WHERE codigo = ? AND activa = 1", (dominio,)
        ).fetchone()
        if not existe:
            continue
        cursor = connection.execute(
            """
            INSERT INTO profile_fact_dominio
                (profile_fact_id, dominio, anos, confianza, fuente)
            VALUES (?, ?, NULL, ?, ?)
            ON CONFLICT(profile_fact_id, dominio) DO UPDATE SET
                confianza = excluded.confianza,
                fuente = excluded.fuente
            """,
            (profile_fact_id, dominio, float(peso), fuente),
        )
        if cursor.rowcount:
            escritos += 1
    return escritos


def asignar_todo(
    connection: Any,
    *,
    sobrescribir: bool = False,
) -> dict[str, int]:
    """Asigna TODOS los hechos del perfil a dominios, por alias.

    Recorre los hechos de las categorias que describen CAPACIDAD
    (``experience``, ``certification``, ``project``, ``skill``) y busca sus
    dominios por alias, en el texto del hecho (titulo + notas).

    ``skill`` entra con ``anos = NULL``: una skill no aporta anos, pero si
    evidencia de que el dominio se trabaja (ej. "Java" -> desarrollo-software).

    Devuelve un resumen ``{categoria: n_asignaciones}``.
    """
    aliases = cargar_aliases(connection)
    resumen: dict[str, int] = {}
    if sobrescribir:
        connection.execute("DELETE FROM profile_fact_dominio")

    filas = connection.execute(
        """
        SELECT profile_fact_id, category, value_code, value_text, notes,
               numeric_value, unit
        FROM candidate_profile_facts
        WHERE category IN ('experience', 'certification', 'project', 'skill')
        ORDER BY profile_fact_id
        """
    ).fetchall()

    for f in filas:
        # El hecho 'total' NO se asigna: es la suma global, no un puesto. Su
        # texto ("especialista en administración de Active Directory")
        # arrastraria dominios que no describe (medido 2026-12-08: casaba con
        # `administracion` por la frase "administración de ...").
        if f["value_code"] == "total":
            continue
        texto = " ".join(
            p for p in (f["value_text"], f["notes"]) if p
        )
        encontrados = resolver(texto, aliases)
        if not encontrados:
            continue
        # Los anos solo aplican a la EXPERIENCIA.
        anos = None
        if f["category"] == "experience":
            valor = f["numeric_value"]
            if valor is not None:
                unidad = str(f["unit"] or "").lower()
                if "mes" in unidad:
                    valor = valor / 12.0
                elif "dia" in unidad:
                    valor = valor / 365.0
                anos = float(valor)
        for dominio, peso in encontrados.items():
            connection.execute(
                """
                INSERT INTO profile_fact_dominio
                    (profile_fact_id, dominio, anos, confianza, fuente)
                VALUES (?, ?, ?, ?, 'regla')
                ON CONFLICT(profile_fact_id, dominio) DO UPDATE SET
                    anos = COALESCE(excluded.anos, profile_fact_dominio.anos),
                    confianza = excluded.confianza,
                    fuente = 'regla'
                """,
                (f["profile_fact_id"], dominio, anos, float(peso)),
            )
        resumen[f["category"]] = resumen.get(f["category"], 0) + len(encontrados)
    return resumen


# --------------------------------------------------------------------------
# Lado de la oferta: que dominios PIDE cada vacante
# --------------------------------------------------------------------------

def dominios_de_oferta(connection: Any) -> dict[str, list[dict[str, Any]]]:
    """Dominios que pide cada oferta (tabla ``job_dominio``).

    **Anclada al texto** (mismo criterio que la firma de la 2a persona y la
    via alternativa): una clasificacion SOLO aplica si el sha256 del texto
    ACTUAL del aviso coincide con el guardado. Si el aviso se re-raspa y
    cambia, la clasificacion vieja se ignora (el pase la vuelve a consultar).

    Un ``text_hash`` vacio (fila manual, sin procedencia) se aplica igual:
    no se pierde informacion por no poder verificarla.
    """
    filas = connection.execute(
        """
        SELECT job_id, dominio, peso, minimo_anos, cita, text_hash
        FROM job_dominio
        ORDER BY job_id, dominio
        """
    ).fetchall()
    if not filas:
        return {}
    hashes = _hashes_actuales(
        connection, {str(f["job_id"]) for f in filas}
    )
    salida: dict[str, list[dict[str, Any]]] = {}
    for f in filas:
        job_id = str(f["job_id"])
        guardado = str(f["text_hash"] or "")
        if guardado and hashes.get(job_id) != guardado:
            continue  # el aviso cambio: esta clasificacion ya no aplica
        salida.setdefault(job_id, []).append(
            {
                "dominio": f["dominio"],
                "peso": f["peso"],
                "minimo_anos": f["minimo_anos"],
                "cita": f["cita"],
            }
        )
    return salida


def ofertas_clasificadas(connection: Any) -> set[str]:
    """Ofertas con una clasificacion todavia VIGENTE (ancla de texto).

    Es el criterio del salto de ``clasificar_dominios``: una oferta cuyo
    texto CAMBIO despues de clasificarla NO cuenta como clasificada (si
    contara, ni se re-consultaria ni el motor aplicaria sus filas viejas).
    """
    filas = connection.execute(
        "SELECT job_id, text_hash FROM job_dominio"
    ).fetchall()
    if not filas:
        return set()
    hashes = _hashes_actuales(
        connection, {str(f["job_id"]) for f in filas}
    )
    salida: set[str] = set()
    for f in filas:
        job_id = str(f["job_id"])
        guardado = str(f["text_hash"] or "")
        if not guardado or hashes.get(job_id) == guardado:
            salida.add(job_id)
    return salida


def _hashes_actuales(connection: Any, job_ids: Iterable[str]) -> dict[str, str]:
    """sha256 del texto ACTUAL de cada aviso (``requirements`` + ``description``).

    Una sola consulta para todos los ids. Usa ``decisiones.hash_aviso``:
    es el MISMO texto y el MISMO hash que la firma de la segunda persona,
    y que usa ``dominios_ia`` al guardar (construccion identica).
    """
    from jobpulse_v15 import decisiones

    ids = sorted({str(j) for j in job_ids})
    if not ids:
        return {}
    placeholders = ",".join("?" * len(ids))
    filas = connection.execute(
        f"""
        SELECT job_id, requirements_raw, description_raw
        FROM jobs WHERE job_id IN ({placeholders})
        """,
        ids,
    ).fetchall()
    return {
        str(f["job_id"]): decisiones.hash_aviso(
            f["requirements_raw"], f["description_raw"]
        )
        for f in filas
    }


def guardar_dominio_oferta(
    connection: Any,
    job_id: str,
    dominio: str,
    *,
    peso: float = 1.0,
    minimo_anos: float | None = None,
    cita: str = "",
    text_hash: str = "",
    modelo: str | None = None,
) -> None:
    """Guarda un dominio pedido por una oferta (idempotente)."""
    connection.execute(
        """
        INSERT INTO job_dominio
            (job_id, dominio, peso, minimo_anos, cita, text_hash, modelo)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(job_id, dominio) DO UPDATE SET
            peso = excluded.peso,
            minimo_anos = excluded.minimo_anos,
            cita = excluded.cita,
            text_hash = excluded.text_hash,
            modelo = excluded.modelo
        """,
        (job_id, dominio, float(peso), minimo_anos, cita or "", text_hash or "", modelo),
    )


# --------------------------------------------------------------------------
# Cobertura: el perfil cubre el dominio que pide la oferta?
# --------------------------------------------------------------------------

def cubre_dominio(
    anios_cv: Mapping[str, float],
    dominio: str,
    minimo_anos: float | None,
) -> bool | None:
    """True si el CV cubre el dominio pedido; None si no se puede saber.

    * Sin minimo de anos: basta con tener ALGO en ese dominio (una
      certificacion, un proyecto, una skill) -> True.
    * Con minimo: se comparan los anos del CV en ese dominio.
    """
    if minimo_anos is None or minimo_anos <= 0:
        return bool(anios_cv.get(dominio, 0.0) > 0)
    return anios_cv.get(dominio, 0.0) >= float(minimo_anos)


def dominios_faltantes(
    anios_cv: Mapping[str, float],
    pedidos: Iterable[Mapping[str, Any]],
) -> list[str]:
    """Dominios que la oferta pide y el CV NO cubre (con minimo de anos)."""
    faltantes = []
    for item in pedidos:
        dominio = str(item.get("dominio") or "")
        if not dominio:
            continue
        minimo = item.get("minimo_anos")
        if not cubre_dominio(anios_cv, dominio, minimo):
            faltantes.append(dominio)
    return faltantes
