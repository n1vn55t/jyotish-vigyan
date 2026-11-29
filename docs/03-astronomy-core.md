# 3. Astronomy core (M0–M2)

All astrology rests on these numbers. A wrong position here makes every downstream rule wrong.

## Ephemeris
- **Library:** `pyswisseph`. Use the Swiss Ephemeris data files (`sepl_*.se1`, `semo_*.se1`) when bundled, with the built-in Moshier model as the documented alternative. The mode used is reported in every response.
- **Bodies:** Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu. Ketu = Rahu + 180°.
- **Geocentric** apparent positions, which is the Jyotish convention. Topocentric positions are not used; the Moon would differ by up to about 1°.
- **Rahu:** true node or mean node is a config choice; see `06-open-decisions.md`.
- **Retrograde:** the longitude speed is below 0. Rahu and Ketu are always reported as retrograde (mean motion), but the KP retrograde rules apply only to the seven visible planets. See `04`.
- v1 lesson: the pure-Python fallback without precession was off by up to 81′ for Jupiter and Saturn. **No hand-written fallback ephemeris.**

## Ayanamsha
| Used by | Ayanamsha | Swiss Ephemeris mode |
|---|---|---|
| Parashari, Lal Kitab | Lahiri (IAE 1985 definition) | `SE_SIDM_LAHIRI` |
| KP | Krishnamurti | `SE_SIDM_KRISHNAMURTI` (from KSK's table) **or** `SE_SIDM_KRISHNAMURTI_VP291` (zero year 291 CE) |

What the Swiss Ephemeris documentation says, section 2.8.6:
- The Krishnamurti ayanamshas differ from Lahiri by only 4–5 arcmin.
- KSK gave the zero year as 291 CE without a date, an uncertainty of about 50″.
- The VP291 (Senthilathiban) value is about 1 arcmin higher than KSK's own published table. The table-derived mode is "a better representation of the table values".

The choice is open decision D1. Never compute KP ayanamsha as "Lahiri minus a constant". That is what v1 did, and it is forbidden by `01`.

## Houses
- **Parashari and Lal Kitab:** whole-sign houses from the sidereal ascendant (Lahiri).
- **KP:** Placidus cusps are computed tropically from the RAMC, then the KP ayanamsha is subtracted. `swe.houses_ex(..., b'P', FLG_SIDEREAL)` does both in one call. The ayanamsha is applied to the cusp longitudes, not to the RAMC. All sources consulted agree that KP uses Placidus.
- Placidus is undefined near the polar circles. If `swe.houses_ex` fails or the |latitude| limit is exceeded, return an error for KP sections. Do not substitute another system.
- Bhava of a planet in KP: the planet is in house *n* if its longitude lies between cusp *n* and cusp *n+1*, handling the 360° wrap.

## Time
- Input local time plus an IANA timezone. Convert to UT using the tz database, which handles historical Indian offsets and wartime time. UT goes to the Julian Day, and Swiss Ephemeris handles ΔT.
- **Sunrise:** `swe.rise_trans` with the upper limb and standard refraction at the birth or query place. Disc-centre or upper-limb is decision D2. The Hindu weekday runs from sunrise to sunrise, so a query at 04:00 on Tuesday is still Monday (lord Moon).
- **Weekday lords:** Sun = Sunday, Moon = Monday, Mars = Tuesday, Mercury = Wednesday, Jupiter = Thursday, Venus = Friday, Saturn = Saturday.

## Tolerances (CI golden tests)
| Quantity | Tolerance | Reference |
|---|---|---|
| Planet longitude (tropical) | 1″ | **JPL Horizons** (independent of Swiss Ephemeris). Comparing Swiss Ephemeris with itself proves nothing. Measured with Moshier on 5 dates: planets under 0.5″, Moon 1.42″ (misses 1″ until `.se1` files are bundled; the test allows 2″ for the Moon only) |
| Sidereal longitude | 1″ after ayanamsha | Same, minus the ayanamsha from the formula in Swiss Ephemeris §2.8 |
| Placidus cusp | 1′ | Independent semi-arc solver in the tests (Meeus GMST and mean obliquity; measured 0.31′ on 5 charts), plus one manual check against a KP software printout from the astrologer |
| Sunrise / sunset | 1 min | Independent solver: Meeus ch.25 Sun position, bisect for centre altitude = −0.833°. Swiss Ephemeris `rise_trans` is the implementation, not the reference. Add a published-panchang check when the astrologer supplies one (D2) |
| Dasha boundaries | 1 min | Derived; checked against a reference software |
