import copy

import bambustudio_import as bi
from helpers import index


def preset(name, inherits, data, kind="filament"):
    d = {"name": name, "inherits": inherits, **data}
    return bi.SourcePreset(kind, name, "/x.json", inherits, d, "")


def test_drops_unknown_keeps_known():
    p = preset("Mine", "Generic PLA", {"nozzle_temperature": ["220"], "filament_extruder_variant": ["Direct"]})
    out, dropped = bi.convert(p, index(filament={"Generic PLA"}, keys={"Generic PLA": {"nozzle_temperature"}}), {})
    assert out["nozzle_temperature"] == ["220"]
    assert "filament_extruder_variant" not in out
    assert dropped == ["filament_extruder_variant"]


def test_always_kept_and_from_user():
    p = preset("Mine", "Generic PLA", {"version": "1.7.0.18", "from": "Bambu"})
    out, _ = bi.convert(p, index(filament={"Generic PLA"}), {})
    assert out["name"] == "Mine"
    assert out["inherits"] == "Generic PLA"
    assert out["version"] == "1.7.0.18"
    assert out["from"] == "User"
    assert out["filament_settings_id"] == ["Mine"]


def test_settings_id_shape_per_kind():
    out, _ = bi.convert(preset("P", "0.20mm", {}, kind="process"), index(process={"0.20mm"}), {})
    assert out["print_settings_id"] == "P"
    out, _ = bi.convert(preset("M", "P2S", {}, kind="machine"), index(machine={"P2S"}), {})
    assert out["printer_settings_id"] == "M"


def test_meta_dropped_silently():
    p = preset("Mine", "Generic PLA", {"setting_id": "X", "base_id": "Y", "user_id": "1",
                                      "updated_time": "2", "instantiation": "true"})
    out, dropped = bi.convert(p, index(filament={"Generic PLA"}), {})
    for k in bi.ALWAYS_DROP:
        assert k not in out
    assert dropped == []


def test_chained_parent_uses_root_keys():
    base = preset("My Base", "Generic PLA", {})
    child = preset("Child", "My Base", {"nozzle_temperature": ["1"], "odd": ["2"]})
    out, dropped = bi.convert(child, index(filament={"Generic PLA"}, keys={"Generic PLA": {"nozzle_temperature"}}),
                              {"My Base": base})
    assert "nozzle_temperature" in out
    assert dropped == ["odd"]


def test_no_inherits_uses_union():
    p = preset("Root", "", {"a": "1", "c": "3"})
    out, dropped = bi.convert(p, index(filament={"X", "Y"}, keys={"X": {"a"}, "Y": {"b"}}), {})
    assert out["a"] == "1"
    assert dropped == ["c"]


def test_input_not_mutated():
    p = preset("Mine", "Generic PLA", {"odd": "1", "setting_id": "S"})
    before = copy.deepcopy(p.data)
    bi.convert(p, index(filament={"Generic PLA"}), {})
    assert p.data == before


def test_chain_is_flattened_onto_orca_parent():
    # Orca only lets presets inherit from system presets, so a Bambu
    # user parent is merged in and the preset inherits the Orca root.
    base = preset("My Base", "Generic PLA", {"nozzle_temperature": ["240"], "fan_min_speed": ["30"]})
    child = preset("Child", "My Base", {"nozzle_temperature": ["250"]})
    out, _ = bi.convert(child, index(filament={"Generic PLA"},
                                     keys={"Generic PLA": {"nozzle_temperature", "fan_min_speed"}}), {"My Base": base})
    assert out["inherits"] == "Generic PLA"
    assert out["nozzle_temperature"] == ["250"]
    assert out["fan_min_speed"] == ["30"]
    assert out["name"] == "Child"


def test_child_of_base_profile_becomes_standalone():
    base = preset("My Base", "", {"nozzle_temperature": ["240"], "filament_type": ["PETG"]})
    child = preset("Child", "My Base", {"nozzle_temperature": ["245"]})
    out, _ = bi.convert(child, index(filament={"X"}, keys={"X": {"nozzle_temperature", "filament_type"}}),
                        {"My Base": base})
    assert out["inherits"] == ""
    assert out["filament_type"] == ["PETG"]
    assert out["nozzle_temperature"] == ["245"]


CHAMBER = {"Generic ABS": {"chamber_temperature", "nozzle_temperature"}}


def test_chamber_temperature_is_renamed_not_dropped():
    # BambuStudio saves "chamber_temperatures"; Orca's presets only list
    # "chamber_temperature". Without it an H2D cools the chamber for ABS.
    p = preset("My ABS", "Generic ABS", {"chamber_temperatures": ["60"]})
    out, dropped = bi.convert(p, index(filament={"Generic ABS"}, keys=CHAMBER), {})
    assert out["chamber_temperature"] == ["60"]
    assert "chamber_temperatures" not in out
    assert dropped == []


def test_chamber_temperature_of_a_filament_without_parent():
    p = preset("My ABS", "", {"chamber_temperatures": ["60"]})
    out, dropped = bi.convert(p, index(filament={"Generic ABS"}, keys=CHAMBER), {})
    assert out["chamber_temperature"] == ["60"]
    assert dropped == []


def test_chamber_temperature_from_bambu_parent():
    base = preset("My Base", "Generic ABS", {"chamber_temperatures": ["45"]})
    idx = index(filament={"Generic ABS"}, keys=CHAMBER)
    out, _ = bi.convert(preset("Child", "My Base", {}), idx, {"My Base": base})
    assert out["chamber_temperature"] == ["45"]
    out, _ = bi.convert(preset("Child", "My Base", {"chamber_temperatures": ["60"]}), idx, {"My Base": base})
    assert out["chamber_temperature"] == ["60"]
    out, _ = bi.convert(preset("Child", "My Base", {"chamber_temperatures": ["nil"]}), idx, {"My Base": base})
    assert out["chamber_temperature"] == ["45"]


def test_orca_name_wins_over_bambu_name():
    p = preset("My ABS", "Generic ABS", {"chamber_temperature": ["55"], "chamber_temperatures": ["60"]})
    out, _ = bi.convert(p, index(filament={"Generic ABS"}, keys=CHAMBER), {})
    assert out["chamber_temperature"] == ["55"]
