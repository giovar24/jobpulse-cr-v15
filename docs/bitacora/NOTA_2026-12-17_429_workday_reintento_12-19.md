# NOTA 2026-12-17 — 429 de Workday: día inicial de reintento = **2026-12-19**

**Regla acordada: NO intentar ningún barrido Workday (ni reintentar los
sitios en `error`) hasta el 2026-12-19, y solo si la sonda previa sale limpia.**

## Por qué este día

| Dato | Valor | Fuente |
|---|---|---|
| Última actividad que alargó el castigo | **2026-12-15**: 6 corridas de un sitio en 11 min, todas «presupuesto agotado» | medido, ver `docs/SCRAPING.md` |
| Sonda 2026-12-16 | **8/9 en 429**, `unisys` en 200 | `tools/sonda_workday_429.py` |
| Sonda 2026-12-17 | **7/9 en 429**, `intel` + `unisys` en 200 (exit 2) | idem |
| Regla dura | No reintentar el **mismo día** que la sonda dio 429 | `docs/SCRAPING.md` |
| Regla dura | Esperar **1-2 días** tras el castigo; cadencia de barrido **cada 2-3 días** | `docs/SCRAPING.md` |

Cálculo: desde la sonda de hoy (429) + mínimo 1 día de enfriamiento + la
evidencia de que **hoy** aún hay capa global activa (7/9) → **+2 días =
2026-12-19**. Además cumple la cadencia 2-3 días desde el último barrido
real (12-14/12-15).

Señal de recuperación: los tableros con umbral propio propio van liberándose
**~1 por día** (12-16: 1 libre → 12-17: 2 libres). Con esa tendencia, el 19
habría ~4 libres; si la capa global cede, todos.

## Protocolo del 2026-12-19 (y de cada día subsiguiente si sigue en 429)

1. **Primero la sonda** (solo lectura):
   `.\.venv\Scripts\python.exe -X utf8 tools\sonda_workday_429.py`
2. **Si exit 0** (0 tableros en 429): se puede barrer.
   Si sale **parcial** (algún 200): se barre **solo** lo que respondió 200,
   **nunca** el mismo día uno que respondió 429.
3. **Si sigue en 429**: NO barrer. Re-sondar al día siguiente. Sin excepciones
   (la evidencia del 12-15: reintentos repetidos alargan el castigo).
4. El lote de **172 detalles que vence el 12-19** **no** justifica apurar:
   el tope `MAX_DETALLES_POR_BARRIDO = 5` lo reparte en ~4 barridos; pedirlos
   de golpe es exactamente el patrón que bloqueó la IP.

## Contexto

- El 429 tiene **dos capas**: global por IP + umbral propio por tenant
  (por eso `intel`/`unisys` responden 200 mientras el resto falla).
- No hay nada de código pendiente: los 3 arreglos del barrido (reapertura CDP,
  pasada de recuperación, ventana de detalle conocido) y el tope de 5 están
  implementados, con tests y documentados. **Falta IP limpia, no código.**
