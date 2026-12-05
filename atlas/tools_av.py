"""Hardy's toolbox: electronics, audio, video and lighting calculators (outputs in German).

All numbers are orientation values, not a substitute for a proper design or the datasheet.
Each function does plain arithmetic; the formulas are explained where they are used.
"""
import math

from registry import tool

NUM = {"type": "number"}   # JSON-schema type shared by most parameters


def _f(x, digits=4):
    """Format a number the German way: 4 significant digits, decimal comma (11.43 -> '11,43')."""
    return f"{x:.{digits}g}".replace(".", ",")


# ---------------------------------------------------------------- electronics

@tool("Ohmsches Gesetz und Leistung. Genau zwei Größen angeben (u in Volt, i in Ampere, "
      "r in Ohm, p in Watt); die anderen beiden werden berechnet.",
      {"u": NUM, "i": NUM, "r": NUM, "p": NUM}, required=[])
def ohm(u=None, i=None, r=None, p=None):
    """Solve U = R*I and P = U*I for the two unknowns, given any two of the four quantities."""
    given = {k: v for k, v in dict(u=u, i=i, r=r, p=p).items() if v is not None}
    if len(given) != 2:
        raise ValueError("bitte genau zwei der Größen u, i, r, p angeben")
    k = frozenset(given)                                   # which pair do we have?
    if k == {"u", "i"}:   r, p = u / i, u * i
    elif k == {"u", "r"}: i, p = u / r, u * u / r          # P = U^2 / R
    elif k == {"u", "p"}: i, r = p / u, u * u / p
    elif k == {"i", "r"}: u, p = i * r, i * i * r          # P = I^2 * R
    elif k == {"i", "p"}: u, r = p / i, p / (i * i)
    else:                 u, i = math.sqrt(p * r), math.sqrt(p / r)   # from P = U^2/R = I^2*R
    return f"U = {_f(u)} V, I = {_f(i)} A, R = {_f(r)} Ohm, P = {_f(p)} W"


# Electrical conductivity kappa in m/(Ohm*mm^2) at 20 degrees C (resistivity = 1/kappa).
_KAPPA = {"kupfer": 56.0, "aluminium": 34.0}


@tool("Spannungsfall auf einer Leitung. Länge in Meter (einfache Strecke), Strom in Ampere, "
      "Querschnitt in mm². phasen: 1 (Wechselstrom) oder 3 (Drehstrom). material: kupfer oder aluminium.",
      {"laenge_m": NUM, "strom_a": NUM, "querschnitt_mm2": NUM,
       "phasen": {"type": "integer"}, "material": {"type": "string"}, "nennspannung_v": NUM},
      required=["laenge_m", "strom_a", "querschnitt_mm2"])
def spannungsfall(laenge_m, strom_a, querschnitt_mm2, phasen=1, material="kupfer", nennspannung_v=None):
    """Voltage drop dU along a cable.

    Single phase: current flows out AND back, so the resistive length is 2*L:
        dU = 2 * L * I / (kappa * A)
    Three phase (balanced, cos phi = 1): dU = sqrt(3) * L * I / (kappa * A)
    """
    kappa = _KAPPA.get(str(material).lower())
    if kappa is None:
        raise ValueError("material: kupfer oder aluminium")
    if phasen == 1:
        du, un = 2 * laenge_m * strom_a / (kappa * querschnitt_mm2), nennspannung_v or 230
    elif phasen == 3:
        du, un = math.sqrt(3) * laenge_m * strom_a / (kappa * querschnitt_mm2), nennspannung_v or 400
    else:
        raise ValueError("phasen: 1 oder 3")
    return (f"Spannungsfall {_f(du)} V = {_f(du / un * 100)} % von {_f(un)} V "
            f"({phasen}-phasig, {material}, {_f(querschnitt_mm2)} mm², {_f(laenge_m)} m, {_f(strom_a)} A). "
            "Gerechnet bei 20 °C und cos phi = 1; warm sind es etwa 20 % mehr. "
            "Zulässige Werte je nach Norm und Anlage meist 3 bis 4 %.")


@tool("Leistungsbilanz: Summe der Geräteleistungen in Watt und Mindestzahl Stromkreise (einphasig). "
      "Mit 80 % Reserve je Stromkreis.",
      {"watt_liste": {"type": "array", "items": NUM}, "spannung_v": NUM, "cos_phi": NUM,
       "sicherung_a": NUM}, required=["watt_liste"])
def leistungsbilanz(watt_liste, spannung_v=230, cos_phi=1.0, sicherung_a=16):
    """Total current I = P / (U * cos phi); each circuit is loaded to at most 80 % of its fuse rating."""
    total = sum(watt_liste)
    amps = total / (spannung_v * cos_phi)
    # ceil() rounds up to whole circuits; the 1e-9 stops float noise from adding a spare circuit
    circuits = max(1, math.ceil(amps / (0.8 * sicherung_a) - 1e-9))
    return (f"Gesamt {_f(total)} W = {_f(amps)} A bei {_f(spannung_v)} V (cos phi {_f(cos_phi)}). "
            f"Mit 80 % Reserve je {_f(sicherung_a)}-A-Kreis: mindestens {circuits} Stromkreis(e). "
            "Orientierung: Einschaltströme und Phasenverteilung nicht berücksichtigt.")


# ---------------------------------------------------------------- audio

@tool("Schalldruckpegel in einer Entfernung (Freifeld, Punktquelle, minus 6 dB pro Abstandsverdopplung).",
      {"pegel_db": NUM, "ref_abstand_m": NUM, "abstand_m": NUM})
def pegel_abstand(pegel_db, ref_abstand_m, abstand_m):
    """Inverse-square law: intensity falls with 1/r^2, i.e. L2 = L1 - 20*log10(r2/r1) (-6 dB per doubling)."""
    level = pegel_db - 20 * math.log10(abstand_m / ref_abstand_m)
    return (f"{_f(level)} dB in {_f(abstand_m)} m (Referenz {_f(pegel_db)} dB in {_f(ref_abstand_m)} m). "
            "Freifeld; Raumakustik und Line-Arrays weichen ab.")


@tool("Summenpegel mehrerer unkorrelierter Schallquellen in dB.",
      {"pegel_db": {"type": "array", "items": NUM}})
def pegel_summe(pegel_db):
    """Uncorrelated sources add in POWER, not in dB: L = 10*log10(sum(10^(Li/10))). Two equal sources: +3 dB."""
    total = 10 * math.log10(sum(10 ** (x / 10) for x in pegel_db))
    return f"Summenpegel {_f(total)} dB aus {len(pegel_db)} Quellen (inkohärent addiert)."


@tool("Audiopegel umrechnen: dBu in Volt (effektiv) und dBV, oder Volt in dBu. Nur eine Größe angeben.",
      {"dbu": NUM, "volt": NUM}, required=[])
def dbu_umrechnung(dbu=None, volt=None):
    """0 dBu is defined as 0.7746 V rms (the voltage giving 1 mW in 600 Ohm); dBV is relative to 1 V."""
    if (dbu is None) == (volt is None):
        raise ValueError("bitte genau eine Größe angeben: dbu oder volt")
    if dbu is None:
        dbu = 20 * math.log10(volt / 0.7746)
    else:
        volt = 0.7746 * 10 ** (dbu / 20)
    return f"{_f(dbu)} dBu = {_f(volt)} V effektiv = {_f(20 * math.log10(volt))} dBV (0 dBu = 0,7746 V)."


# ---------------------------------------------------------------- video

# Usable payload rate of common links in Gbit/s (after line-coding overhead).
_LINKS = [("HDMI 1.4", 8.16), ("HDMI 2.0", 14.4), ("HDMI 2.1", 42.67), ("DisplayPort 1.4", 25.92),
          ("3G-SDI", 2.97), ("6G-SDI", 5.94), ("12G-SDI", 11.88), ("1-Gigabit-Ethernet", 1.0),
          ("10-Gigabit-Ethernet", 10.0)]
# Standard video timings add blanking intervals around the visible picture:
# 1080p is 2200x1125 in total for 1920x1080 visible (4K scales the same way), about +19 %.
_BLANKING = 2475000 / 2073600


@tool("Unkomprimierte Videodatenrate und welche Schnittstellen sie tragen. chroma: 444, 422 oder 420.",
      {"breite_px": NUM, "hoehe_px": NUM, "bildrate": NUM, "bit_pro_kanal": NUM, "chroma": {"type": "string"}},
      required=["breite_px", "hoehe_px", "bildrate"])
def videodatenrate(breite_px, hoehe_px, bildrate, bit_pro_kanal=8, chroma="444"):
    """Data rate = pixels * frames/s * bits per pixel. Chroma subsampling sets the values per pixel:
    4:4:4 = 3 (full colour), 4:2:2 = 2, 4:2:0 = 1.5. Then add the blanking overhead and compare to each link."""
    comps = {"444": 3, "422": 2, "420": 1.5}.get(str(chroma))
    if comps is None:
        raise ValueError("chroma: 444, 422 oder 420")
    active = breite_px * hoehe_px * bildrate * bit_pro_kanal * comps / 1e9   # picture data only
    est = active * _BLANKING
    lines = [f"{name}: {'passt' if est <= cap * 1.01 else 'passt nicht'}" for name, cap in _LINKS]  # 1 % tolerance
    return (f"{int(breite_px)}x{int(hoehe_px)} @ {_f(bildrate)} Hz, {_f(bit_pro_kanal)} Bit, {chroma}: "
            f"{_f(active)} Gbit/s reine Bilddaten, etwa {_f(est)} Gbit/s mit Austastlücken. "
            + "; ".join(lines) + ". Schätzung ohne Kompression (kein DSC).")


# ---------------------------------------------------------------- lighting / small parts

@tool("DMX: Wie viele Universen (512 Kanäle) braucht eine Anlage? Geräte werden nicht über Universen geteilt.",
      {"anzahl_geraete": {"type": "integer"}, "kanaele_pro_geraet": {"type": "integer"}})
def dmx_universen(anzahl_geraete, kanaele_pro_geraet):
    """One DMX universe has 512 channels. A fixture is never split across two universes, so only
    floor(512 / channels) fixtures fit in one."""
    if not 1 <= kanaele_pro_geraet <= 512:
        raise ValueError("kanaele_pro_geraet muss zwischen 1 und 512 liegen")
    per = 512 // kanaele_pro_geraet
    universes = math.ceil(anzahl_geraete / per)
    return (f"{anzahl_geraete} Geräte mit je {kanaele_pro_geraet} Kanälen = "
            f"{anzahl_geraete * kanaele_pro_geraet} Kanäle; {per} Geräte pro Universum, "
            f"also {universes} Universum/Universen.")


_E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]   # standard resistor values per decade


@tool("Vorwiderstand für eine LED. Spannungen in Volt, Strom in Milliampere.",
      {"u_quelle_v": NUM, "u_led_v": NUM, "strom_ma": NUM})
def led_vorwiderstand(u_quelle_v, u_led_v, strom_ma):
    """R = (Usupply - Uled) / I, rounded UP to the next E12 value so the LED current stays below the target."""
    if u_quelle_v <= u_led_v:
        raise ValueError("die Quellspannung muss größer als die LED-Spannung sein")
    i = strom_ma / 1000
    r = (u_quelle_v - u_led_v) / i
    decade = 10 ** math.floor(math.log10(r))                  # e.g. 150 -> 100
    mant = next((m for m in _E12 if m >= r / decade * (1 - 1e-6)), 10.0)   # first E12 value >= r
    r12 = mant * decade
    p = (u_quelle_v - u_led_v) * i                            # power burnt in the resistor
    return (f"Berechnet {_f(r)} Ohm; nächster E12-Wert nach oben: {_f(r12)} Ohm. "
            f"Verlustleistung am Widerstand etwa {_f(p)} W.")
