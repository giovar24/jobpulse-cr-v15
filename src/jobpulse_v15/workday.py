"""Adaptador Workday CXS para una sola fuente habilitada de v1.5."""

from html.parser import HTMLParser
from http.client import HTTPException
import json
import logging
import re
import time
import unicodedata
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen

from jobpulse_v15.ubicaciones_cr import (
    ciudad_es_basura,
    clave,
    es_ciudad_plausible,
    es_costa_rica,
    resolver_direccion,
)


logger = logging.getLogger("jobpulse.workday")


PAGE_SIZE = 20
MAX_PAGES = 10
_WORKDAY_HOST = re.compile(
    r"^(?P<tenant>[a-z0-9-]+)\.(?P<cluster>wd\d+)\.myworkdayjobs\.com$",
    re.IGNORECASE,
)
_REQUISITION_ID = re.compile(r"([A-Za-z]{2}\d{6,})[_\-]?\w*$")

# El catalogo geografico (pais -> provincia -> canton -> distrito) vive en
# `ubicaciones_cr` y se comparte con el resto de adaptadores. Aqui solo se
# reexporta el nombre historico que usaba este modulo.
province_key = clave


class WorkdayFetchError(RuntimeError):
    """Workday devolvio una respuesta no valida o un error HTTP/transporte."""


class WorkdayOffers(list[dict[str, Any]]):
    """Ofertas del tablero, junto con los totales omitidos por estado."""

    def __init__(
        self,
        offers: list[dict[str, Any]],
        *,
        jobs_skipped: int = 0,
        detalles_omitidos: int = 0,
    ) -> None:
        super().__init__(offers)
        self.jobs_skipped = jobs_skipped
        # Avisos ya conocidos cuyo DETALLE no se volvio a pedir (2026-12-14).
        self.detalles_omitidos = detalles_omitidos


class _HtmlTextParser(HTMLParser):
    _BLOCK_TAGS = {
        "br", "div", "li", "p", "section", "tr", "ul", "ol", "h1", "h2", "h3"
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        _ = attrs
        if tag.lower() in self._BLOCK_TAGS:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self._BLOCK_TAGS:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        return " ".join(" ".join(self.parts).split())


class WorkdayFetcher:
    """Consulta solo el tablero Workday configurado en el registro del sitio."""

    def __init__(
        self,
        *,
        timeout: float = 20.0,
        request_delay: float = 8.0,
        reintentos_429: int = 5,
        espera_429: float = 20.0,
        presupuesto_429: float = 120.0,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout debe ser mayor que cero.")
        if request_delay < 0 or request_delay > 30:
            raise ValueError("request_delay debe estar entre 0 y 30 segundos.")
        if reintentos_429 < 0 or reintentos_429 > 10:
            raise ValueError("reintentos_429 debe estar entre 0 y 10.")
        if espera_429 <= 0 or espera_429 > 120:
            raise ValueError("espera_429 debe estar entre 0 y 120 segundos.")
        if presupuesto_429 < 0 or presupuesto_429 > 3600:
            raise ValueError(
                "presupuesto_429 debe estar entre 0 y 3600 segundos."
            )
        self.timeout = timeout
        # MEDIDO 2026-12-01 (mismo host, mismo endpoint de detalle, 10-25
        # peticiones seguidas):
        #   UA "JobPulse-CR-v1.5" + 1,5 s -> 5/12 OK
        #   UA "JobPulse-CR-v1.5" + 4,0 s -> 6/12 OK
        #   UA de navegador     + 1,5 s -> 6/12 OK
        #   UA de navegador     + 4,0 s -> 11/12 OK
        #   UA de navegador     + 8,0 s -> 8/10 OK
        #   UA de navegador    + 12,0 s -> 9/10 OK
        # El limitador de Workday no depende del User-Agent: lo que cuenta es
        # el ritmo. 8 s entre peticiones es lo que aguanta un barrido largo; con
        # 0,15 s (antes) el barrido completo quemaba el cupo y 35 de 49
        # tenants acababan en 429 con 0 avisos.
        self.request_delay = request_delay
        # 5 reintentos con `Retry-After` (y retroceso 20 s, 40 s, 80 s...).
        self.reintentos_429 = reintentos_429
        self.espera_429 = espera_429
        # MEDIDO 2026-12-11: el 429 se reintenta por URL y CADA aviso es una
        # URL de detalle, asi que un tenant castigado con 30 avisos encadenaba
        # 30 tramos de hasta 380 s (5 reintentos x 120 s) = horas de barrido,
        # sin aportar un solo aviso (ing 12,8 min, fourseasons 10,8 min). El
        # presupuesto acota lo que UN sitio puede pasar ESPERANDO por 429; el
        # tiempo de trabajo normal (request_delay) no cuenta, porque si no un
        # tenant grande y sano se cortaria solo por tener muchos avisos.
        # 0 desactiva el tope.
        self.presupuesto_429 = presupuesto_429
        self._castigo_429 = 0.0

    def fetch(
        self,
        site: dict[str, Any],
        *,
        pages: int = 1,
        search_text: str | None = None,
        skip_source_job_ids: set[str] | None = None,
        detalles_omitidos: set[str] | frozenset[str] | None = None,
    ) -> WorkdayOffers:
        """Barre un tablero con presupuesto de 429 propio de ESTE sitio.

        El contador se reinicia aqui, no en ``__init__``: el CLI de grupo crea
        un solo fetcher y lo reutiliza para todos los sitios. Sin el reinicio,
        un tenant castigado dejaria el presupuesto agotado para el siguiente.

        ``detalles_omitidos`` son identidades de origen cuyo detalle YA esta en
        la BD y no hace falta volver a pedir (2026-12-14). Para esos avisos se
        devuelve una oferta minima construida con el LISTADO (sin descripcion);
        la ingesta solo actualiza ``last_seen_at``. El 429 de Workday es por
        IP y el volumen de detalles de avisos conocidos era el 90 % del trafico.
        """
        self._castigo_429 = 0.0
        return self._fetch_sitio(
            site,
            pages=pages,
            search_text=search_text,
            skip_source_job_ids=skip_source_job_ids,
            detalles_omitidos=detalles_omitidos,
        )

    def _fetch_sitio(
        self,
        site: dict[str, Any],
        *,
        pages: int = 1,
        search_text: str | None = None,
        skip_source_job_ids: set[str] | None = None,
        detalles_omitidos: set[str] | frozenset[str] | None = None,
    ) -> WorkdayOffers:
        if isinstance(pages, bool) or not isinstance(pages, int):
            raise ValueError("pages debe ser un entero.")
        if pages < 1 or pages > MAX_PAGES:
            raise ValueError(f"pages debe estar entre 1 y {MAX_PAGES}.")

        tenant, cluster, board = self._parse_board_url(site.get("base_url"))
        config = site.get("site_config") or {}
        if not isinstance(config, dict):
            raise ValueError("La configuracion Workday debe ser un objeto.")
        query = search_text or config.get("search_text") or "Costa Rica"
        if not isinstance(query, str) or not query.strip():
            raise ValueError("search_text debe contener texto.")
        country = site.get("country") or config.get("country") or "CR"
        country_query = config.get("country_query") or "Costa Rica"
        if not isinstance(country_query, str) or not country_query.strip():
            raise ValueError("country_query debe contener texto.")

        api_url = (
            f"https://{tenant}.{cluster}.myworkdayjobs.com"
            f"/wday/cxs/{quote(tenant, safe='')}/{quote(board, safe='')}"
        )
        postings = self._list_postings(api_url, query.strip(), pages)
        offers = []
        skipped = 0
        detalles_saltados = 0
        seen_ids = set()
        skipped_ids = skip_source_job_ids or set()
        omitir_detalle = frozenset(detalles_omitidos or ())
        for posting in postings:
            location_text = self._optional_text(posting.get("locationsText"))
            external_path = self._required_text(
                posting.get("externalPath"), "externalPath"
            )
            if (
                location_text
                and country_query.casefold() not in location_text.casefold()
            ):
                continue
            listing_source_id = self._listing_source_job_id(posting, external_path)
            if listing_source_id in skipped_ids:
                skipped += 1
                continue
            if listing_source_id and listing_source_id in omitir_detalle:
                # El detalle YA esta en la BD: se refresca cada `dias` (lo
                # decide el barrido), no en cada barrido. Medido 2026-12-14:
                # 181 de 204 detalles eran de avisos conocidos y ese volumen
                # dispara el 429 por IP, que castiga el tenant entero.
                oferta_minima = self._oferta_sin_detalle(
                    site=site,
                    tenant=tenant,
                    cluster=cluster,
                    board=board,
                    country=country,
                    country_query=country_query,
                    posting=posting,
                    external_path=external_path,
                    source_id=listing_source_id,
                    location_text=location_text,
                )
                if oferta_minima is not None:
                    offers.append(oferta_minima)
                    detalles_saltados += 1
                    continue
            detail = self._fetch_detail(api_url, external_path)
            if self.request_delay:
                time.sleep(self.request_delay)
            info = detail.get("jobPostingInfo")
            if not isinstance(info, dict):
                raise WorkdayFetchError(
                    f"El detalle de Workday para {external_path!r} "
                    "no incluye jobPostingInfo."
                )
            detail_location = self._optional_text(info.get("location"))
            full_location = detail_location or location_text
            if not full_location:
                raise WorkdayFetchError(
                    f"El anuncio {external_path!r} no informa ubicacion."
                )
            if country_query.casefold() not in full_location.casefold():
                continue

            title = self._optional_text(info.get("title")) or self._optional_text(
                posting.get("title")
            )
            if not title:
                raise WorkdayFetchError(
                    f"El anuncio Workday {external_path!r} no informa titulo."
                )
            source_id = self._source_job_id(info, external_path)
            if source_id in seen_ids:
                continue
            seen_ids.add(source_id)
            description = self._html_to_text(
                self._optional_text(info.get("jobDescription")) or ""
            )
            origin = f"https://{tenant}.{cluster}.myworkdayjobs.com"
            source_url = self._optional_text(info.get("externalUrl"))
            if not source_url:
                source_url = f"{origin}/{quote(board, safe='')}{external_path}"
            date_published = self._optional_text(info.get("startDate"))

            job: dict[str, Any] = {
                "job_id": f"workday-{source_id}",
                "title": title,
                "company": site.get("company_name") or site.get("site_name"),
                "location_raw": full_location or None,
                "country": country,
                **self.normalize_location(
                    full_location,
                    country,
                    country_query,
                    descripcion=description,
                ),
                "work_mode": "unknown",
                "employment_type": self._optional_text(info.get("timeType")),
                "date_published": date_published,
                "posting_language": "undetermined",
                "posting_language_origin": "unknown",
                "description_raw": description or None,
            }
            raw_payload = {"listing": posting, "detail": detail}
            offers.append(
                {
                    "source_job_id": source_id,
                    "source_url": source_url,
                    "source_updated_at": date_published,
                    "job": job,
                    "raw_payload": raw_payload,
                }
            )
        return WorkdayOffers(
            offers,
            jobs_skipped=skipped,
            detalles_omitidos=detalles_saltados,
        )

    def _oferta_sin_detalle(
        self,
        *,
        site: dict[str, Any],
        tenant: str,
        cluster: str,
        board: str,
        country: str,
        country_query: str,
        posting: dict[str, Any],
        external_path: str,
        source_id: str,
        location_text: str | None,
    ) -> dict[str, Any] | None:
        """Oferta MINIMA de un aviso ya conocido, armada solo con el LISTADO.

        No lleva descripcion ni requisitos: no se pidio el detalle. La ingesta
        la reconoce por ``sin_detalle`` y solo refresca ``last_seen_at``; nunca
        pisa el texto que ya se bajo. Devuelve ``None`` si el listado no trae
        titulo (sin titulo la oferta no es valida y el aviso se resuelve con
        su siguiente barrido completo).
        """
        title = self._optional_text(posting.get("title"))
        if not title:
            return None
        origin = f"https://{tenant}.{cluster}.myworkdayjobs.com"
        source_url = f"{origin}/{quote(board, safe='')}{external_path}"
        location = location_text or country_query
        job: dict[str, Any] = {
            "job_id": f"workday-{source_id}",
            "title": title,
            "company": site.get("company_name") or site.get("site_name"),
            "location_raw": location_text,
            "country": country,
            **self.normalize_location(location, country, country_query),
            "posting_language": "undetermined",
            "posting_language_origin": "unknown",
        }
        return {
            "source_job_id": source_id,
            "source_url": source_url,
            "source_updated_at": self._optional_text(posting.get("startDate")),
            "job": job,
            "raw_payload": {
                "listing": posting,
                "detail": None,
                "sin_detalle": True,
            },
            "sin_detalle": True,
        }

    @staticmethod
    def _listing_source_job_id(
        posting: dict[str, Any], external_path: str
    ) -> str | None:
        for key in ("jobPostingId", "jobRequisitionId"):
            value = posting.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        basename = unquote(external_path.rstrip("/").split("/")[-1])
        match = _REQUISITION_ID.search(basename)
        if match:
            return match.group(1)
        return basename or None

    @staticmethod
    def normalize_location(
        location: str,
        country: str,
        country_query: str,
        *,
        descripcion: str | None = None,
        work_mode: str | None = None,
    ) -> dict[str, str | None]:
        """Extrae ciudad/provincia de los formatos que usa Workday en Costa Rica.

        Delega en ``ubicaciones_cr.resolver_direccion``, que aplica la
        jerarquia **pais -> provincia -> canton -> distrito** (de mayor a
        menor) con la division territorial completa (490 distritos, 84
        cantones, 7 provincias) y, como ULTIMO recurso, la tabla de lugares
        (Ultra Park, AFZ...) leida del TEXTO del aviso.

        Dos reglas de oro:

        - **La provincia es un dato cierto** cuando el texto la nombra (en
          cualquier posicion): aunque el nombre tambien exista como ciudad
          (``"San Jose, Costa Rica"``), la provincia a la que pertenece es la
          misma, asi que se guarda la region. Lo que NO se adivina es la
          CIUDAD: si el unico lugar nombrado es la provincia, ``city`` queda
          vacia en vez de repetir el nombre de la provincia.
        - **La ciudad solo se toma de un lugar concreto** (distrito o canton)
          que no sea la provincia ni una planta/zona/sede ("Wet Plant",
          "BSC", "Local Office").
        """
        if not es_costa_rica(country, country_query):
            return {"city": None, "region": None}
        return resolver_direccion(
            location, descripcion=descripcion, work_mode=work_mode
        )

    def _list_postings(
        self, api_url: str, search_text: str, pages: int
    ) -> list[dict[str, Any]]:
        postings_by_path: dict[str, dict[str, Any]] = {}
        for page in range(pages):
            response = self._request_json(
                f"{api_url}/jobs",
                method="POST",
                payload={
                    "appliedFacets": {},
                    "limit": PAGE_SIZE,
                    "offset": page * PAGE_SIZE,
                    "searchText": search_text,
                },
            )
            postings = response.get("jobPostings")
            if not isinstance(postings, list):
                raise WorkdayFetchError(
                    "La respuesta de Workday no contiene una lista jobPostings."
                )
            if not postings:
                break
            for index, posting in enumerate(postings):
                if not isinstance(posting, dict):
                    # Anuncio promocional o entrada malformada: se omite y no
                    # mata el barrido del tablero completo.
                    logger.warning(
                        "Workday: jobPostings[%d] no es objeto; omitido.", index
                    )
                    continue
                external_path = self._optional_text(posting.get("externalPath"))
                if not external_path:
                    logger.warning(
                        "Workday: jobPostings[%d] sin externalPath (%r); omitido.",
                        index,
                        posting.get("title"),
                    )
                    continue
                postings_by_path[external_path] = posting
            if len(postings) < PAGE_SIZE:
                break
            # El listing tambien cuenta para el cupo del limitador: se espera
            # antes de pedir la pagina siguiente.
            if self.request_delay and page + 1 < pages:
                time.sleep(self.request_delay)
        return list(postings_by_path.values())

    def _fetch_detail(self, api_url: str, external_path: str) -> dict[str, Any]:
        if "/job/" not in external_path:
            raise WorkdayFetchError(
                f"externalPath de Workday no contiene /job/: {external_path!r}."
            )
        token = unquote(external_path.split("/job/", 1)[1]).strip("/")
        if not token:
            raise WorkdayFetchError("externalPath de Workday no contiene un ID.")
        encoded_token = "/".join(quote(part, safe="") for part in token.split("/"))
        response = self._request_json(
            f"{api_url}/job/{encoded_token}",
            method="GET",
        )
        return response

    def _request_json(
        self,
        url: str,
        *,
        method: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        data = (
            json.dumps(payload, ensure_ascii=False).encode("utf-8")
            if payload is not None
            else None
        )
        request = Request(
            url,
            data=data,
            method=method,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "JobPulse-CR-v1.5",
            },
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                body = response.read()
        except HTTPError as exc:
            # 429 = rate-limit de Workday. Medido 2026-12-01: al encadenar los
            # tenants de un barrido completo, 35 de 49 acababan en 429 con 0
            # avisos. Se honra `Retry-After` si viene y, si no, se espera con
            # retroceso exponencial (6 s, 12 s, 24 s...) hasta `reintentos_429`.
            intentos = 0
            error = exc
            while error.code == 429 and intentos < self.reintentos_429:
                espera = self._espera_429(error, intentos)
                restante = self.presupuesto_429 - self._castigo_429
                if self.presupuesto_429 and espera >= restante:
                    # MEDIDO 2026-12-11: sin este corte, un tenant castigado
                    # reintenta el 429 en CADA uno de sus avisos y el sitio se
                    # come horas seguidas sin aportar nada (ing 12,8 min,
                    # roche 6,4 min, fourseasons 10,8 min). Es mejor dejarlo
                    # como `error` y seguir con el siguiente sitio.
                    raise WorkdayFetchError(
                        "Workday: presupuesto de 429 agotado "
                        f"({self.presupuesto_429:.0f}s) para el sitio; "
                        f"se abandona. Ultima URL: {url}."
                    ) from error
                logger.warning(
                    "Workday: HTTP 429 en %s; esperando %.0fs (intento %d/%d).",
                    url, espera, intentos + 1, self.reintentos_429,
                )
                time.sleep(espera)
                self._castigo_429 += espera
                intentos += 1
                try:
                    with urlopen(request, timeout=self.timeout) as response:
                        body = response.read()
                    error = None
                    break
                except HTTPError as reintento:
                    error = reintento
            if error is not None:
                raise WorkdayFetchError(
                    f"Workday devolvio HTTP {error.code} para {url}."
                ) from error
        except (URLError, TimeoutError, OSError, HTTPException) as exc:
            raise WorkdayFetchError(
                f"No se pudo conectar con Workday para {url}: {exc}"
            ) from exc

        try:
            decoded = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise WorkdayFetchError(
                f"Workday devolvio JSON invalido para {url}."
            ) from exc
        if not isinstance(decoded, dict):
            raise WorkdayFetchError(
                f"Workday devolvio una respuesta no-objeto para {url}."
            )
        return decoded

    @staticmethod
    def _espera_429(error: HTTPError, intento: int) -> float:
        """Segundos a esperar tras un 429: `Retry-After` si viene, si no 20·2^n."""
        cabecera = None
        try:
            cabecera = error.headers.get("Retry-After") if error.headers else None
        except Exception:  # noqa: BLE001 - la cabecera es opcional
            cabecera = None
        if cabecera:
            try:
                return min(float(str(cabecera).strip()), 120.0)
            except ValueError:
                pass
        return min(20.0 * (2 ** intento), 120.0)

    @staticmethod
    def _parse_board_url(base_url: Any) -> tuple[str, str, str]:
        if not isinstance(base_url, str):
            raise ValueError("El sitio debe tener una URL Workday.")
        parsed = urlsplit(base_url)
        try:
            host = parsed.hostname or ""
            has_invalid_port = parsed.port is not None
        except ValueError:
            host = ""
            has_invalid_port = True
        host_match = _WORKDAY_HOST.fullmatch(host.lower())
        segments = [unquote(part) for part in parsed.path.split("/") if part]
        if (
            parsed.scheme != "https"
            or parsed.username is not None
            or parsed.password is not None
            or has_invalid_port
            or host_match is None
            or not segments
            or any(part in {".", ".."} for part in segments)
        ):
            raise ValueError(
                "URL Workday invalida; se espera "
                "https://<tenant>.wd<n>.myworkdayjobs.com/<board>."
            )
        return (
            host_match.group("tenant"),
            host_match.group("cluster"),
            segments[0],
        )

    @staticmethod
    def _source_job_id(info: dict[str, Any], external_path: str) -> str:
        for key in ("jobPostingId", "jobRequisitionId"):
            value = info.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        basename = unquote(external_path.rstrip("/").split("/")[-1])
        match = _REQUISITION_ID.search(basename)
        if match:
            return match.group(1)
        if basename:
            return basename
        raise WorkdayFetchError(
            f"No se pudo obtener una identidad estable desde {external_path!r}."
        )

    @staticmethod
    def _html_to_text(markup: str) -> str:
        parser = _HtmlTextParser()
        parser.feed(markup)
        parser.close()
        return parser.text()

    @staticmethod
    def _required_text(value: Any, field: str) -> str:
        text = WorkdayFetcher._optional_text(value)
        if text is None:
            raise WorkdayFetchError(f"El registro Workday no tiene {field}.")
        return text

    @staticmethod
    def _optional_text(value: Any) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            return None
        text = " ".join(value.split())
        return text or None
