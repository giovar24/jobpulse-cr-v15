"""Adaptador para la API publica de tableros Recruitee."""

from html import unescape
from html.parser import HTMLParser
import json
import logging
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


logger = logging.getLogger("jobpulse.recruitee")

_BOARD_TOKEN = re.compile(r"^[A-Za-z0-9_-]+$")
_HTML_BLOCKS = {"br", "div", "li", "p", "section", "tr", "ul", "ol", "h1", "h2", "h3"}


class RecruiteeFetchError(RuntimeError):
    """La API Recruitee devolvio una respuesta no valida o un error HTTP."""


class RecruiteeOffers(list[dict[str, Any]]):
    """Ofertas filtradas con conteo de anuncios omitidos por estado manual."""

    def __init__(
        self, offers: list[dict[str, Any]], *, jobs_skipped: int = 0
    ) -> None:
        super().__init__(offers)
        self.jobs_skipped = jobs_skipped


class _TextParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        _ = attrs
        if tag.casefold() in _HTML_BLOCKS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag.casefold() in _HTML_BLOCKS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        return " ".join(" ".join(self.parts).split())


class RecruiteeFetcher:
    """Consulta un tablero Recruitee y adapta sus vacantes al formato v1.5."""

    def __init__(
        self, *, timeout: float = 20.0, reintentos: int = 3, espera: float = 3.0
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout debe ser mayor que cero.")
        if reintentos < 0 or reintentos > 10:
            raise ValueError("reintentos debe estar entre 0 y 10.")
        if espera <= 0 or espera > 60:
            raise ValueError("espera debe estar entre 0 y 60 segundos.")
        self.timeout = timeout
        self.reintentos = reintentos
        self.espera = espera

    def fetch(
        self,
        site: dict[str, Any],
        *,
        skip_source_job_ids: set[str] | None = None,
    ) -> RecruiteeOffers:
        token = self._board_token(site.get("base_url"))
        config = site.get("site_config") or {}
        if not isinstance(config, dict):
            raise ValueError("La configuracion Recruitee debe ser un objeto.")
        country_query = config.get("country_query") or "Costa Rica"
        if not isinstance(country_query, str) or not country_query.strip():
            raise ValueError("country_query debe contener texto.")

        url = f"https://{token}.recruitee.com/api/offers/"
        payload = self._request_json(url)
        postings = payload.get("offers")
        if not isinstance(postings, list):
            logger.warning("Recruitee: respuesta sin 'offers' lista; se omiten resultados.")
            return RecruiteeOffers([], jobs_skipped=0)

        offers = []
        skipped = 0
        seen_ids: set[str] = set()
        skipped_ids = skip_source_job_ids or set()
        for index, posting in enumerate(postings):
            if not isinstance(posting, dict):
                logger.warning("Recruitee: postings[%d] no es objeto; omitido.", index)
                continue
            source_job_id_raw = posting.get("id")
            if source_job_id_raw is None:
                logger.warning("Recruitee: postings[%d] sin id; omitido.", index)
                continue
            source_job_id = str(source_job_id_raw).strip()
            if not source_job_id:
                logger.warning("Recruitee: postings[%d] id vacio; omitido.", index)
                continue
            if source_job_id in seen_ids:
                continue
            title = self._optional_text(posting.get("title"))
            if title is None:
                logger.warning(
                    "Recruitee: %s sin titulo (title); omitido.", source_job_id
                )
                continue
            seen_ids.add(source_job_id)

            location = self._optional_text(posting.get("location"))
            locations = posting.get("locations") or []
            if not isinstance(locations, list):
                locations = []
            location_names = []
            for item in locations:
                if isinstance(item, dict):
                    # locations es lista de objetos: extraer 'name' o 'city'
                    name = item.get("name") or item.get("city")
                    if name:
                        location_names.append(str(name).strip())
                elif isinstance(item, str):
                    val = item.strip()
                    if val:
                        location_names.append(val)
            searchable = " ".join((title, location, *location_names))
            if country_query.casefold() not in searchable.casefold():
                continue
            if source_job_id in skipped_ids:
                skipped += 1
                continue

            location_raw = location or "; ".join(location_names)
            if country_query.casefold() not in (location_raw or "").casefold():
                location_raw = f"{country_query} (multi-loc)"

            description = self._html_to_text(
                self._optional_text(posting.get("description")) or ""
            )
            requirements = self._html_to_text(
                self._optional_text(posting.get("requirements")) or ""
            )
            combined = " ".join(
                part for part in (description, requirements) if part
            )

            published = (
                self._optional_text(posting.get("published_at"))
                or self._optional_text(posting.get("created_at"))
            )
            offers.append(
                {
                    "source_job_id": source_job_id,
                    "source_url": self._optional_text(posting.get("careers_url")),
                    "source_updated_at": published,
                    "job": {
                        "job_id": f"recruitee-{token}-{source_job_id}",
                        "title": title,
                        "company": (
                            self._optional_text(site.get("company_name"))
                            or self._optional_text(site.get("site_name"))
                        ),
                        "location_raw": location_raw or None,
                        "country": self._optional_text(site.get("country")),
                        "work_mode": "unknown",
                        "employment_type": self._optional_text(
                            posting.get("employment_type")
                        ),
                        "date_published": published[:10] if published else None,
                        "posting_language": "undetermined",
                        "posting_language_origin": "unknown",
                        "description_raw": combined or None,
                    },
                    "raw_payload": posting,
                }
            )
        return RecruiteeOffers(offers, jobs_skipped=skipped)

    @staticmethod
    def _board_token(value: Any) -> str:
        if not isinstance(value, str):
            raise ValueError("La URL Recruitee debe ser texto.")
        parsed = urlsplit(value)
        hostname = (parsed.hostname or "").casefold()
        if (
            parsed.scheme.casefold() != "https"
            or not hostname.endswith(".recruitee.com")
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("La URL debe apuntar a un tablero HTTPS de Recruitee.")
        token = hostname[: -len(".recruitee.com")]
        if not _BOARD_TOKEN.fullmatch(token) or token.casefold() == "www":
            raise ValueError(
                "La URL Recruitee no contiene un token de tablero valido."
            )
        return token

    def _request_json(self, url: str) -> dict[str, Any]:
        request = Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "JobPulse-CR/1.5"},
        )
        # Reintentos: medido 2026-12-01, Recruitee fallaba a ratos con
        # `SSL: CERTIFICATE_VERIFY_FAILED` (cadena incompleta del balanceador)
        # y al reintentar respondia 200. Un fallo transitorio no debe marcar
        # el sitio como roto ni perder su barrido entero.
        intento = 0
        while True:
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except HTTPError as exc:
                if exc.code == 429 and intento < self.reintentos:
                    espera = self._espera_429(exc, intento)
                    logger.warning(
                        "Recruitee: HTTP 429; esperando %.0fs (intento %d/%d).",
                        espera, intento + 1, self.reintentos,
                    )
                    time.sleep(espera)
                    intento += 1
                    continue
                raise RecruiteeFetchError(
                    f"Recruitee respondio HTTP {exc.code}."
                ) from exc
            except (
                URLError,
                TimeoutError,
                OSError,
                UnicodeDecodeError,
            ) as exc:
                if intento < self.reintentos:
                    espera = self.espera * (2 ** intento)
                    logger.warning(
                        "Recruitee: fallo transitorio (%s); esperando %.0fs "
                        "(intento %d/%d).",
                        type(exc).__name__, espera, intento + 1, self.reintentos,
                    )
                    time.sleep(espera)
                    intento += 1
                    continue
                raise RecruiteeFetchError(
                    f"No se pudo consultar Recruitee: {exc}"
                ) from exc
            except json.JSONDecodeError as exc:
                raise RecruiteeFetchError(
                    f"Recruitee devolvio JSON no valido: {exc}"
                ) from exc
        if not isinstance(payload, dict):
            raise RecruiteeFetchError("La respuesta Recruitee debe ser un objeto.")
        return payload

    @staticmethod
    def _espera_429(error: HTTPError, intento: int) -> float:
        """Segundos a esperar tras un 429: `Retry-After` si viene, si no 3·2^n."""
        cabecera = None
        try:
            cabecera = error.headers.get("Retry-After") if error.headers else None
        except Exception:  # noqa: BLE001 - la cabecera es opcional
            cabecera = None
        if cabecera:
            try:
                return min(float(str(cabecera).strip()), 60.0)
            except ValueError:
                pass
        return min(3.0 * (2 ** intento), 60.0)

    @classmethod
    def _html_to_text(cls, value: str) -> str:
        parser = _TextParser()
        parser.feed(unescape(value))
        return parser.text()

    @staticmethod
    def _optional_text(value: Any) -> str | None:
        return value.strip() if isinstance(value, str) and value.strip() else None

    @classmethod
    def _required_text(cls, value: Any, index: int, field: str) -> str:
        if isinstance(value, bool) or not isinstance(value, (str, int)):
            raise RecruiteeFetchError(
                f"El anuncio Recruitee {index} no informa un {field} valido."
            )
        text = str(value).strip()
        if not text:
            raise RecruiteeFetchError(
                f"El anuncio Recruitee {index} no informa un {field} valido."
            )
        return text
