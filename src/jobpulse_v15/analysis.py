"""Extraccion determinista de requisitos explicitos en ingles y espanol."""

from dataclasses import dataclass
import re
from typing import Any


EXTRACTOR_VERSION = "rules-2"

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")
_LEVEL_REQUIRED = re.compile(
    r"\b(required|requires?|requirement|mandatory|must|must have|"
    r"minimum|at least|requisito|se requiere|requiere|requerid[oa]s?|"
    r"obligatori[oa]|indispensable|al menos|mínim[oa])\b",
    re.IGNORECASE,
)
_LEVEL_PREFERRED = re.compile(
    r"\b(preferred|preferable|desirable|nice to have|a plus|"
    r"deseable|preferible|desead[oa])\b",
    re.IGNORECASE,
)
#: Palabras que **implican** un requisito de idioma por sí solas ("fluent
#: English", "language skills", "bilingual"). Sin el nombre de un idioma NO
#: dejan duda: "Fluent communication skills" habla de la FORMA de trabajar,
#: no de un idioma (y no debe volver ambigua una categoria que ya tiene un
#: requisito claro: "Proficiency in English is required" + "communication"
#: en otra frase -> el ingles SIGUE siendo obligatorio, no "ambiguous").
#:
#: OJO: "speak/speaking" NO esta aqui: "speaking 25+ languages" (la
#: empresa, no el puesto) no es un requisito. Si lo estuviera, degradaba un
#: "required" legitimo a "ambiguous" (medido el 2026-12-10 en
#: indeed-791b718579fbee2a).
_LANGUAGE_CUE = re.compile(
    r"\b(fluent|fluency|proficien(?:t|cy|ts)|conversational|advanced|"
    r"intermediate|bilingual|spoken|"
    r"language\s+skills?|idioma|nivel|dominio)\b",
    re.IGNORECASE,
)

#: Palabras que solo son señal de idioma **junto con** el nombre de un
#: idioma: "Ability to communicate effectively in English and Spanish"
#: (medido el 2026-12-10: el aviso de Workday se quedaba SIN requisito de
#: idioma porque el patron era el stem "communicat", que con el `\b` final
#: NO casaba con "communicate").
#:
#: OJO: "communication" a secas ("communication with partners", "production
#: plan communication") NO es un requisito de idioma: es una ACTIVIDAD. Por
#: eso estas palabras solo cuentan si la frase nombra un idioma.
_LANGUAGE_CUE_CON_IDIOMA = re.compile(
    r"\b(communicat(?:e|es|ed|ing|ion|ions|ive|ively)?|"
    r"speak(?:s|ing)?|knowledge\s+of)\b",
    re.IGNORECASE,
)
_LANGUAGES = (
    (
        "en",
        "English",
        re.compile(r"\b(?:english|ingl[eé]s)\b", re.IGNORECASE),
    ),
    (
        "es",
        "Spanish",
        re.compile(r"\b(?:spanish|español|castellano)\b", re.IGNORECASE),
    ),
)
_OTHER_LANGUAGE = re.compile(
    # OJO: los nombres mal escritos no casaban y el aviso se quedaba sin
    # duda ("Fluent Portuguese required" -> `not_mentioned` en vez de
    # `unknown`: medido el 2026-12-10). "Portuguese" lleva la "e" final y
    # "francais"/"français" tienen la "c" antes de la "a".
    r"\b(portuguese|portugu[eê]s|french|franc[aá]is|franc[eé]s|"
    r"german|alem[aá]n|italian|italiano|dutch|neerland[eé]s|"
    r"mandarin|chinese|chino|japanese|japon[eé]s|korean|coreano|"
    r"arabic|[aá]rabe)\b",
    re.IGNORECASE,
)
_LANGUAGE_MENTION = re.compile(
    r"\b(?:languages?|idiomas?|english|ingl[eé]s|spanish|español|castellano|"
    r"portuguese|portugu[eê]s|french|franc[aá]is|franc[eé]s|german|alem[aá]n|"
    r"italian|italiano|dutch|neerland[eé]s|mandarin|chinese|"
    r"chino|japanese|japon[eé]s|korean|coreano|arabic|[aá]rabe)\b",
    re.IGNORECASE,
)
#: Un idioma **CONCRETO** nombrado en la frase. La palabra suelta "language"
#: (o "idioma") NO cuenta: "people from 80+ countries, speaking 25+
#: languages" habla de la EMPRESA, no de un requisito, y si dejara duda
#: degradaba un "required" legitimo a "ambiguous" (medido el 2026-12-10 en
#: indeed-791b718579fbee2a: "You speak and write English at an advanced
#: level (minimum C1)" + la frase de la empresa).
_IDIOMA_CONCRETO = re.compile(
    r"\b(?:english|ingl[eé]s|spanish|español|castellano|"
    r"portuguese|portugu[eê]s|french|franc[aá]is|franc[eé]s|german|alem[aá]n|"
    r"italian|italiano|dutch|neerland[eé]s|mandarin|chinese|"
    r"chino|japanese|japon[eé]s|korean|coreano|arabic|[aá]rabe)\b",
    re.IGNORECASE,
)
#: El aviso **declara en que idioma esta escrito** ("This job posting is
#: written in English", "Aviso en español"). Es una señal real de que hay
#: algo de idioma en la oferta, pero NO es un requisito: el aviso se marca
#: como `unknown` (ni "not_mentioned" ni un requisito invented).
#:
#: OJO: "send us your CV in English" NO es esto: habla del CURRICULUM, no
#: del aviso, y no debe dejar duda (degradaba el "required" legitimo del
#: aviso de Indeed a "ambiguous": medido el 2026-12-10).
_IDIOMA_DEL_AVISO = re.compile(
    r"\b(?:job\s+posting|posting|vacancy|vacante|oferta|aviso|"
    r"announcement|job\s+description|description)\b[^.]{0,60}?"
    r"\b(?:is\s+)?(?:written|published|posted|redactad[oa]|"
    r"publicad[oa]|escrito)\b[^.]{0,20}?\b(?:in|en)\b",
    re.IGNORECASE,
)
_QUALIFIER = re.compile(
    r"\b(native|fluent|advanced|intermediate|basic|"
    r"nativo|fluido|avanzado|intermedio|básico|basico|[abc][12])\b",
    re.IGNORECASE,
)
_EDUCATION = re.compile(
    r"\b(?:bachelor(?:'s)?(?:\s+degree)?|baccalaureate|"
    r"university\s+degree|college\s+degree|licenciatura|"
    r"bachillerato\s+universitario|grado\s+universitario|"
    r"high\s+school\s+diploma|diploma\s+de\s+secundaria)\b",
    re.IGNORECASE,
)
_EDUCATION_PROGRESS = re.compile(
    r"\b(in progress|currently pursuing|pursuing|en curso|cursando|"
    r"estudiando|incomplet[oa])\b",
    re.IGNORECASE,
)
_EDUCATION_COMPLETED = re.compile(
    r"\b(completed|graduated|concluded|completad[oa]|concluid[oa]|"
    r"graduad[oa]|finalizad[oa])\b",
    re.IGNORECASE,
)
_LICENSE = re.compile(
    r"\b(?:driver['’]s?\s+licen[cs]e|driving\s+licen[cs]e|"
    r"licencia\s+(?:de\s+conducir|para\s+conducir))\b",
    re.IGNORECASE,
)
_LICENSE_CODE = re.compile(
    r"\b(?:class|type|clase|tipo)\s*([A-D]\s?\d?)\b|"
    # "licencia B1" / "licencia de conducir B1" / "licencia para conducir D3":
    # en CR la clase va DESPUES de "de conducir", y antes no se detectaba
    # (la licencia quedaba sin clase -> sin codigo canonico -> el motor la
    # ignoraba en silencio).
    r"\blicencia\s+(?:(?:de|para)\s+conducir\s+)?([A-D]\d?)\b|"
    # CR: "Licencia de conducir para equipo especial D3" -> la clase puede
    # venir varias palabras despues de la mencion.
    r"\blicencia\s+(?:de|para)\s+conducir[^.;\n]{0,40}?\b([A-D]\d?)\b",
    re.IGNORECASE,
)
_LICENSE_CONTEXT = re.compile(
    r"\b(?:driver['’]s?\s+licen[cs]e|driving\s+licen[cs]e|"
    r"licencia\s+(?:de\s+conducir|para\s+conducir)|"
    r"licencia\s+(?:B[1-4]|A[1-3]|C[1-3]))\b",
    re.IGNORECASE,
)
_LICENSE_MENTION = re.compile(
    r"\b(?:license|licence|licencia|permiso)\b",
    re.IGNORECASE,
)
_EXPERIENCE = re.compile(
    r"\b(?P<minimum>\d+)\s*(?P<plus>\+)?"
    r"(?:\s*(?:to|[-–])\s*(?P<maximum>\d+))?\s*"
    r"(?P<unit>years?|yrs?|años?)\s+(?:of\s+)?"
    r"(?:(?:relevant|professional|related)\s+)?experience\b",
    re.IGNORECASE,
)
_EXPERIENCE_SPANISH = re.compile(
    r"\bexperiencia\s+(?:mínima\s+)?(?:de\s+(?:al\s+menos\s+)?)?"
    r"(?P<minimum>\d+)\s*(?P<plus>\+)?"
    r"(?:\s*(?:a|[-–])\s*(?P<maximum>\d+))?\s*"
    r"(?P<unit>años?)\b",
    re.IGNORECASE,
)
_EXPERIENCE_SPANISH_SUFFIX = re.compile(
    r"\b(?P<minimum>\d+)\s*(?P<plus>\+)?"
    r"(?:\s*(?:a|[-–])\s*(?P<maximum>\d+))?\s*"
    r"(?P<unit>años?)\s+de\s+experiencia\b",
    re.IGNORECASE,
)
_EXPERIENCE_CUE = re.compile(
    r"\b(experience|experiencia|years?\s+of\s+experience|años?\s+de\s+experiencia)\b",
    re.IGNORECASE,
)
_SKILL_CONTEXT = re.compile(
    r"\b(skills?|technical skills?|competencies|competencias|"
    r"technologies|tecnolog[ií]as|tools|herramientas|"
    r"programming languages?|lenguajes de programaci[oó]n|"
    r"experience (?:with|in)|experiencia (?:con|en)|"
    r"knowledge of|conocimientos de|proficien(?:t|cy) in|"
    r"proficiencia en|familiar(?:ity)? with|familiaridad con|"
    r"expertise in|dominio de|hands-on experience with)\b",
    re.IGNORECASE,
)
_SKILLS = (
    (
        "python",
        "Python",
        re.compile(r"(?<!\w)python(?!\w)", re.IGNORECASE),
    ),
    (
        "sql",
        "SQL",
        re.compile(r"(?<!\w)sql(?!\w)", re.IGNORECASE),
    ),
    (
        "excel",
        "Microsoft Excel",
        re.compile(r"(?<!\w)(?:microsoft\s+)?excel(?!\w)", re.IGNORECASE),
    ),
    (
        "power_bi",
        "Power BI",
        re.compile(r"(?<!\w)power\s*bi(?!\w)", re.IGNORECASE),
    ),
    (
        "tableau",
        "Tableau",
        re.compile(r"(?<!\w)tableau(?!\w)", re.IGNORECASE),
    ),
    (
        "aws",
        "AWS",
        re.compile(r"(?<!\w)(?:amazon\s+web\s+services|aws)(?!\w)", re.IGNORECASE),
    ),
    (
        "azure",
        "Microsoft Azure",
        re.compile(r"(?<!\w)(?:microsoft\s+)?azure(?!\w)", re.IGNORECASE),
    ),
    (
        "gcp",
        "Google Cloud",
        re.compile(
            r"(?<!\w)(?:google cloud(?: platform)?|gcp)(?!\w)", re.IGNORECASE
        ),
    ),
    (
        "java",
        "Java",
        re.compile(r"(?<!\w)java(?!\w)", re.IGNORECASE),
    ),
    (
        "javascript",
        "JavaScript",
        re.compile(r"(?<!\w)javascript(?!\w)", re.IGNORECASE),
    ),
    (
        "typescript",
        "TypeScript",
        re.compile(r"(?<!\w)typescript(?!\w)", re.IGNORECASE),
    ),
    (
        "c++",
        "C++",
        re.compile(r"(?<!\w)c\+\+(?!\w)", re.IGNORECASE),
    ),
    (
        "c#",
        "C#",
        re.compile(r"(?<!\w)c#(?!\w)", re.IGNORECASE),
    ),
    (
        "linux",
        "Linux",
        re.compile(r"(?<!\w)linux(?!\w)", re.IGNORECASE),
    ),
    (
        "git",
        "Git",
        re.compile(r"(?<!\w)git(?!\w)", re.IGNORECASE),
    ),
    (
        "autocad",
        "AutoCAD",
        re.compile(r"(?<!\w)autocad(?!\w)", re.IGNORECASE),
    ),
    (
        "solidworks",
        "SolidWorks",
        re.compile(r"(?<!\w)solidworks(?!\w)", re.IGNORECASE),
    ),
    (
        "matlab",
        "MATLAB",
        re.compile(r"(?<!\w)matlab(?!\w)", re.IGNORECASE),
    ),
    (
        "sap",
        "SAP",
        re.compile(r"(?<!\w)sap(?!\w)", re.IGNORECASE),
    ),
    (
        "plc",
        "PLC",
        re.compile(
            r"(?<!\w)(?:plc|programmable logic controller)(?!\w)", re.IGNORECASE
        ),
    ),
    (
        "six_sigma",
        "Six Sigma",
        re.compile(r"(?<!\w)(?:lean\s+)?six\s+sigma(?!\w)", re.IGNORECASE),
    ),
)


@dataclass(frozen=True)
class ExtractionResult:
    """Resultado listo para persistirse mediante Repository.save_analysis."""

    analysis_status: str
    field_statuses: dict[str, str]
    requirements: list[dict[str, Any]]


class RuleBasedExtractor:
    """Extrae solo requisitos textualmente identificables; no infiere ausencias."""

    version = EXTRACTOR_VERSION

    def extract(self, text: str) -> ExtractionResult:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("El texto de la vacante es obligatorio.")

        field_statuses = {
            category: "not_mentioned"
            for category in (
                "language",
                "education",
                "license",
                "experience",
                "skill",
            )
        }
        requirements: list[dict[str, Any]] = []
        uncertain_categories: set[str] = set()

        for sentence in self._sentences(text):
            language_hits = self._extract_languages(sentence)
            if language_hits:
                requirements.extend(language_hits)
                if any(
                    item["requirement_level"] == "ambiguous"
                    for item in language_hits
                ):
                    uncertain_categories.add("language")
            elif (
                _LANGUAGE_CUE.search(sentence)
                or _LANGUAGE_MENTION.search(sentence)
                or _OTHER_LANGUAGE.search(sentence)
            ):
                # "Se pide idioma" pero no se sabe cual -> duda.
                #
                # Lo que deja duda:
                #  - un idioma CONCRETO que el motor NO compara (frances,
                #    japones...) CON una señal de requisito ("Fluent
                #    French required"): el aviso pide un idioma y no
                #    sabemos cual.
                #  - la palabra GENERICA ("language skills", "idiomas
                #    requeridos") con una señal de requisito.
                #
                # Lo que NO deja duda (medido el 2026-12-10):
                #  - las palabras que solo cuentan con un idioma
                #    ("communicate", "knowledge of"): "Communication with
                #    partners" es una ACTIVIDAD, no un requisito (si dejara
                #    duda, "Proficiency in English is required" se degradaria
                #    a "ambiguous" y el motor perderia el caracter
                #    obligatorio).
                #  - "people from 80+ countries, speaking 25+ languages":
                #    habla de la EMPRESA, no del puesto. Sin un idioma
                #    concreto ni una marca de requisito, no hay duda
                #    (degradaba un "required" legitimo a "ambiguous" en
                #    indeed-791b718579fbee2a).
                #  - el nombre de un idioma SIN señal de requisito:
                #    "send us your CV in English to collaborate with us!"
                #    habla del CURRICULUM, no del puesto (degradaba el
                #    "required" de "Excellent English skills (at least
                #    C1)" del aviso de Indeed a "ambiguous").
                #
                # OJO: el nombre de un idioma por si solo NO es señal de
                # requisito, pero el nombre de un idioma que el motor no
                # compara TAMPOCO puede descartarse en silencio: si la
                # frase trae una señal de requisito, hay duda.
                hay_senal = bool(
                    _LANGUAGE_CUE.search(sentence)
                    or _LEVEL_REQUIRED.search(sentence)
                    or _LEVEL_PREFERRED.search(sentence)
                )
                idioma_no_comparable = bool(
                    _OTHER_LANGUAGE.search(sentence)
                )
                if not hay_senal:
                    # Sin señal de requisito no hay duda: el nombre del
                    # idioma solo (el CV, la empresa, el pais) no dice
                    # nada sobre el puesto. EXCEPTO cuando el aviso
                    # declara en que idioma esta escrito ("This job
                    # posting is written in English"): eso si es una señal
                    # de que hay algo de idioma -> `unknown`.
                    if _IDIOMA_DEL_AVISO.search(sentence):
                        uncertain_categories.add("language")
                elif idioma_no_comparable:
                    # "Fluent French required": el motor no compara el
                    # frances -> duda ("unknown", no "not_mentioned").
                    uncertain_categories.add("language")
                elif _IDIOMA_CONCRETO.search(sentence):
                    # Un idioma que el motor SI compara pero del que no
                    # sabemos si es requisito: "English is a plus" (sin
                    # marca clara) -> duda.
                    uncertain_categories.add("language")
                elif (
                    _LANGUAGE_MENTION.search(sentence)
                    and not _LANGUAGE_CUE_CON_IDIOMA.search(sentence)
                ):
                    # La palabra GENERICA ("language skills required") con
                    # señal de requisito: no sabemos cual -> duda.
                    uncertain_categories.add("language")

            education_hits = self._extract_education(sentence)
            if education_hits:
                requirements.extend(education_hits)
            elif re.search(
                r"\b(education|degree|bachelor|university|college|"
                r"educación|estudios|universidad|licenciatura|bachillerato)\b",
                sentence,
                re.IGNORECASE,
            ):
                uncertain_categories.add("education")

            license_hits = self._extract_license(sentence)
            if license_hits:
                requirements.extend(license_hits)
            elif _LICENSE_MENTION.search(sentence):
                uncertain_categories.add("license")

            experience_hits = self._extract_experience(sentence)
            if experience_hits:
                requirements.extend(experience_hits)
            elif _EXPERIENCE_CUE.search(sentence):
                uncertain_categories.add("experience")

            skill_hits = self._extract_skills(sentence)
            if skill_hits:
                requirements.extend(skill_hits)
            elif _SKILL_CONTEXT.search(sentence):
                uncertain_categories.add("skill")

        for requirement in requirements:
            category = requirement["category"]
            if requirement["requirement_level"] == "ambiguous":
                uncertain_categories.add(category)

        for requirement in requirements:
            if requirement["category"] in uncertain_categories:
                requirement["requirement_level"] = "ambiguous"
                field_statuses[requirement["category"]] = "ambiguous"
            elif field_statuses[requirement["category"]] != "ambiguous":
                field_statuses[requirement["category"]] = "found"

        for category in uncertain_categories:
            if field_statuses[category] == "not_mentioned":
                field_statuses[category] = "unknown"

        analysis_status = (
            "partial"
            if any(
                status in {"unknown", "ambiguous"}
                for status in field_statuses.values()
            )
            else "complete"
        )
        return ExtractionResult(
            analysis_status=analysis_status,
            field_statuses=field_statuses,
            requirements=requirements,
        )

    @staticmethod
    def _sentences(text: str) -> list[str]:
        return [part.strip() for part in _SENTENCE_SPLIT.split(text) if part.strip()]

    @staticmethod
    def _requirement_level(sentence: str) -> str:
        required = bool(_LEVEL_REQUIRED.search(sentence))
        preferred = bool(_LEVEL_PREFERRED.search(sentence))
        if required and preferred:
            return "ambiguous"
        if required:
            return "required"
        if preferred:
            return "preferred"
        return "inferred"

    @classmethod
    def _extract_languages(cls, sentence: str) -> list[dict[str, Any]]:
        if not (
            _LANGUAGE_CUE.search(sentence)
            or _LANGUAGE_CUE_CON_IDIOMA.search(sentence)
            or _LEVEL_REQUIRED.search(sentence)
            or _LEVEL_PREFERRED.search(sentence)
        ):
            return []
        qualifier_match = _QUALIFIER.search(sentence)
        qualifier = qualifier_match.group(0).lower() if qualifier_match else None
        level = cls._requirement_level(sentence)
        requirements = []
        for code, value_text, pattern in _LANGUAGES:
            if pattern.search(sentence):
                requirements.append(
                    cls._requirement(
                        "language",
                        code,
                        value_text,
                        sentence,
                        level,
                        qualifier=qualifier,
                    )
                )
        return requirements

    @classmethod
    def _extract_education(cls, sentence: str) -> list[dict[str, Any]]:
        match = _EDUCATION.search(sentence)
        if match is None:
            return []
        text = match.group(0)
        lowered = text.lower()
        if "bachelor" in lowered or "baccalaureate" in lowered:
            code = "bachelor"
        elif "high school" in lowered or "secundaria" in lowered:
            code = "secondary"
        else:
            code = "university_degree"

        progress = bool(_EDUCATION_PROGRESS.search(sentence))
        completed = bool(_EDUCATION_COMPLETED.search(sentence))
        status = "unspecified"
        if progress and completed:
            level = "ambiguous"
        elif progress:
            status = "pursuing"
            level = cls._requirement_level(sentence)
        elif completed:
            status = "completed"
            level = cls._requirement_level(sentence)
        else:
            level = cls._requirement_level(sentence)
        return [
            cls._requirement(
                "education",
                code,
                text,
                sentence,
                level,
                education_status=status,
            )
        ]

    @classmethod
    def _clase_licencia(cls, sentence: str) -> str | None:
        """Clase de la licencia que dice el texto ('B1', 'D3'); None si no dice.

        En CR la clase va DESPUES de la mencion ("Licencia de conducir B1",
        "licencia para equipo especial D3"), y antes se perdia: la licencia
        quedaba sin codigo canonico y el motor la ignoraba en silencio.
        """
        code_match = _LICENSE_CODE.search(sentence)
        if not code_match:
            return None
        for grupo in code_match.groups():
            if grupo:
                return re.sub(r"\s+", "", grupo).upper()
        return None

    @classmethod
    def _extract_license(cls, sentence: str) -> list[dict[str, Any]]:
        if _LICENSE.search(sentence) is None and _LICENSE_CONTEXT.search(sentence) is None:
            return []
        license_code = cls._clase_licencia(sentence)
        value_text = "Driver's license"
        if license_code:
            value_text = f"Driver's license {license_code}"
        return [
            cls._requirement(
                "license",
                license_code,
                value_text,
                sentence,
                cls._requirement_level(sentence),
            )
        ]

    @classmethod
    def _extract_experience(cls, sentence: str) -> list[dict[str, Any]]:
        match = (
            _EXPERIENCE.search(sentence)
            or _EXPERIENCE_SPANISH.search(sentence)
            or _EXPERIENCE_SPANISH_SUFFIX.search(sentence)
        )
        if match is None:
            return []
        minimum = int(match.group("minimum"))
        maximum_text = match.group("maximum")
        maximum = int(maximum_text) if maximum_text else None
        unit = match.group("unit").lower()
        normalized_unit = (
            "years" if unit.startswith(("year", "yr")) or "año" in unit else unit
        )
        plus = bool(match.group("plus"))
        if plus:
            maximum = None
        value_text = f"{minimum}+ {normalized_unit} of experience" if plus else (
            f"{minimum}-{maximum} {normalized_unit} of experience"
            if maximum is not None
            else f"{minimum} {normalized_unit} of experience"
        )
        return [
            cls._requirement(
                "experience",
                "years_experience",
                value_text,
                sentence,
                cls._requirement_level(sentence),
                minimum=minimum,
                maximum=maximum,
                unit=normalized_unit,
            )
        ]

    @classmethod
    def _extract_skills(cls, sentence: str) -> list[dict[str, Any]]:
        if not (
            _SKILL_CONTEXT.search(sentence)
            or _LEVEL_REQUIRED.search(sentence)
            or _LEVEL_PREFERRED.search(sentence)
        ):
            return []
        level = cls._requirement_level(sentence)
        return [
            cls._requirement("skill", code, value_text, sentence, level)
            for code, value_text, pattern in _SKILLS
            if pattern.search(sentence)
        ]

    @staticmethod
    def _requirement(
        category: str,
        value_code: str | None,
        value_text: str,
        evidence: str,
        requirement_level: str,
        **extra: Any,
    ) -> dict[str, Any]:
        return {
            "category": category,
            "value_code": value_code,
            "value_text": value_text,
            "requirement_level": requirement_level,
            "evidence": evidence,
            "origin": "rule",
            "confidence": 0.9,
            **extra,
        }
