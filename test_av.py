"""Checks Hardy's calculators against hand-computed values (Ohm, voltage drop, dB, video links, DMX, LED)
and that a profile only gets the tools listed in its profile.toml."""
import config
import registry
import tools  # noqa: F401


def run(name, **kw):
    config.load("hardy")
    return registry.run(name, kw)


def test_ohm():
    assert "I = 0,5 A" in run("ohm", u=230, r=460) and "P = 115 W" in run("ohm", u=230, r=460)
    assert "fehler" in run("ohm", u=1).lower() or "error" in run("ohm", u=1)


def test_spannungsfall():
    assert "11,43 V" in run("spannungsfall", laenge_m=50, strom_a=16, querschnitt_mm2=2.5)


def test_pegel():
    assert "81,94 dB" in run("pegel_abstand", pegel_db=100, ref_abstand_m=1, abstand_m=8)
    assert "93,01 dB" in run("pegel_summe", pegel_db=[90, 90])


def test_dbu():
    assert "0,7746 V" in run("dbu_umrechnung", dbu=0)


def test_video():
    r = run("videodatenrate", breite_px=3840, hoehe_px=2160, bildrate=60)
    assert "HDMI 2.0: passt;" in r and "HDMI 1.4: passt nicht" in r
    r = run("videodatenrate", breite_px=1920, hoehe_px=1080, bildrate=60, bit_pro_kanal=10, chroma="422")
    assert "3G-SDI: passt" in r


def test_dmx_leistung_led():
    assert "1 Universum" in run("dmx_universen", anzahl_geraete=24, kanaele_pro_geraet=16)
    assert "2 Universum" in run("dmx_universen", anzahl_geraete=40, kanaele_pro_geraet=16)
    assert "mindestens 2 Stromkreis" in run("leistungsbilanz", watt_liste=[2000, 1500])
    assert "150 Ohm" in run("led_vorwiderstand", u_quelle_v=5, u_led_v=2, strom_ma=20)


def test_profiles_gate_tools():
    config.load("hardy")
    assert registry.run("curvature", {"coords": ["x"], "metric": [["1"]]}).startswith("error")
    assert config.LANGUAGE == "de"
    config.load("saeni")
    assert config.LANGUAGE == "en" and "ohm" not in registry.enabled()
    assert "curvature" in registry.enabled()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    config.load("saeni")
    print("av ok")
