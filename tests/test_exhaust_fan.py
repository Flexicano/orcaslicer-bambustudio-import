import bambustudio_import as bi
from helpers import FakePreset, index

FAN = "activate_air_filtration"
H2D = "Bambu Lab H2D 0.4 nozzle"
X1C = "Bambu Lab X1 Carbon 0.4 nozzle"
X1E = "Bambu Lab X1E 0.4 nozzle"


def preset(name, inherits, data):
    d = {"name": name, "inherits": inherits, **data}
    return bi.SourcePreset("filament", name, "/x.json", inherits, d, "")


def fan_index(value="0", compat=()):
    parent = FakePreset("Generic ABS", values={FAN: value})
    idx = index(filament={"Generic ABS"}, keys={"Generic ABS": {FAN}})
    idx.presets = {"filament": {"Generic ABS": parent}}
    idx.compat = {"filament": {"Generic ABS": list(compat)}}
    return idx


def fan(data, inherits="Generic ABS", idx=None, parents=None):
    out, _ = bi.convert(preset("My ABS", inherits, data), idx or fan_index(), parents or {})
    return out.get(FAN)


def test_exhaust_fan_goes_off_where_bambustudio_ignores_it():
    # BambuStudio only runs the exhaust fan on an X1E. Orca would run it on
    # the others too, and leave it running after the print.
    assert fan({FAN: ["1"], "compatible_printers": [H2D]}) == ["0"]
    assert fan({FAN: ["1"], "compatible_printers": [H2D, X1C]}) == ["0"]
    assert fan({FAN: ["1", "1"], "compatible_printers": [H2D]}) == ["0", "0"]
    assert fan({FAN: ["1"], "compatible_printers": [H2D]}, inherits="") == ["0"]


def test_exhaust_fan_stays_where_bambustudio_uses_it_or_may():
    assert fan({FAN: ["1"], "compatible_printers": [X1E]}) == ["1"]
    assert fan({FAN: ["1"], "compatible_printers": [X1C, X1E]}) == ["1"]
    assert fan({FAN: ["1"], "compatible_printers": ["Creality K1C 0.4 nozzle"]}) == ["1"]
    assert fan({FAN: ["1"]}) == ["1"]


def test_exhaust_fan_that_is_off_is_left_alone():
    assert fan({FAN: ["0"], "compatible_printers": [H2D]}) == ["0"]
    assert fan({"compatible_printers": [H2D]}) is None


def test_exhaust_fan_of_the_orca_parent_goes_off_too():
    assert fan({}, idx=fan_index("1", [H2D])) == ["0"]
    assert fan({}, idx=fan_index("1", [X1E])) is None
    # Switched off in BambuStudio wins over the parent.
    assert fan({FAN: ["0"]}, idx=fan_index("1", [H2D])) == ["0"]


def test_exhaust_fan_and_printer_from_a_bambu_parent():
    base = preset("My Base", "Generic ABS", {FAN: ["1"], "compatible_printers": [H2D]})
    assert fan({}, inherits="My Base", parents={"My Base": base}) == ["0"]
    assert fan({FAN: ["nil"]}, inherits="My Base", parents={"My Base": base}) == ["0"]


def test_exhaust_fan_unknown_to_orca_is_not_added():
    idx = index(filament={"Generic ABS"}, keys={"Generic ABS": {"nozzle_temperature"}})
    out, dropped = bi.convert(preset("My ABS", "Generic ABS", {FAN: ["1"], "compatible_printers": [H2D]}), idx, {})
    assert FAN not in out
    assert dropped == ["activate_air_filtration", "compatible_printers"]
