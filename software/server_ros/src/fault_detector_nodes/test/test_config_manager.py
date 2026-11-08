"""M13 Issue #1 — ConfigManager regression tests.

Run from software/server_ros/src/fault_detector_nodes:
    python3 -m pytest -q test/test_config_manager.py

Tests use pytest's temporary directories; they never edit production config.yaml.
"""

from copy import deepcopy
from pathlib import Path
import importlib

import pytest
import yaml

from fault_detector_nodes.management import ConfigManager

# Obtain the module that actually defines the ConfigManager class.
# Importing ConfigManager from the package gives the CLASS, not its module.
config_manager_module = importlib.import_module(ConfigManager.__module__)


@pytest.fixture
def minimal_config():
    return {
        "schema_version": 1,
        "server": {"receiver": {"host": "127.0.0.1", "port": 5000}},
        "printers": {},
        "devices": {},
    }


@pytest.fixture
def full_config(minimal_config):
    data = deepcopy(minimal_config)
    spaghetti = {
        "critical_spaghetti_confidence": 0.8,
        "spaghetti_frame_buffer_size": 5,
        "critical_spaghetti_count": 3,
    }
    defaults = {
        "detection": {
            "spaghetti": spaghetti,
            "filament": {"filament_motion_timeout_ms": 15000},
        },
        "alarms": {"telegram": True, "buzzer": True, "pc": False},
    }
    data["printers"] = {
        "printer01": {
            **deepcopy(defaults),
            "backend": "marlin",
            "connection": {"serial_port": "/dev/ttyUSB0", "baud_rate": 250000},
        },
        "printer02": {**deepcopy(defaults), "backend": "mock"},
    }
    data["devices"] = {
        "printer-client-01": {"printer_id": "printer01"},
        "printer-client-02": {"printer_id": "printer02"},
    }
    return data


def write_yaml(path: Path, data):
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def set_at_path(data, dotted_path: str, value):
    """Modify a nested field; '<DELETE>' removes it."""
    parts = dotted_path.split(".")
    target = data
    for part in parts[:-1]:
        target = target[part]
    if value == "<DELETE>":
        del target[parts[-1]]
    else:
        target[parts[-1]] = value


# --- Happy paths ------------------------------------------------------------

def test_load_minimal_config(tmp_path, minimal_config):
    path = tmp_path / "config.yaml"
    write_yaml(path, minimal_config)
    manager = ConfigManager(path)
    assert manager.load() == minimal_config
    assert manager.get_config() == minimal_config


def test_load_two_printers_and_devices(tmp_path, full_config):
    path = tmp_path / "config.yaml"
    write_yaml(path, full_config)
    loaded = ConfigManager(path).load()
    assert loaded == full_config
    assert loaded["devices"]["printer-client-02"]["printer_id"] == "printer02"


@pytest.mark.parametrize("host,port", [
    ("0.0.0.0", 1), ("localhost", 65535), ("127.0.0.1", 5000),
])
def test_valid_receiver_settings(host, port, minimal_config, tmp_path):
    minimal_config["server"]["receiver"].update(host=host, port=port)
    ConfigManager(tmp_path / "config.yaml").validate(minimal_config)


def test_printer_may_have_no_device(full_config, tmp_path):
    del full_config["devices"]["printer-client-02"]
    ConfigManager(tmp_path / "config.yaml").validate(full_config)


def test_devices_may_be_empty(full_config, tmp_path):
    full_config["devices"] = {}
    ConfigManager(tmp_path / "config.yaml").validate(full_config)


def test_supported_spaghetti_confidence_integer(full_config, tmp_path):
    full_config["printers"]["printer01"]["detection"]["spaghetti"]["critical_spaghetti_confidence"] = 1
    ConfigManager(tmp_path / "config.yaml").validate(full_config)


# --- Validation -------------------------------------------------------------

@pytest.mark.parametrize("bad_root,exception", [
    (None, TypeError), ([], TypeError), ("yaml", TypeError), (42, TypeError), ({}, ValueError),
])
def test_invalid_root_is_rejected(bad_root, exception, minimal_config, tmp_path):
    with pytest.raises(exception):
        ConfigManager(tmp_path / "config.yaml").validate(bad_root)


@pytest.mark.parametrize("field", ["schema_version", "server", "printers", "devices"])
def test_required_root_fields(minimal_config, field, tmp_path):
    del minimal_config[field]
    with pytest.raises(ValueError):
        ConfigManager(tmp_path / "config.yaml").validate(minimal_config)


# Each row checks a distinct rule in the existing YAML schema.
# Note: path setters intentionally mutate fresh fixture dictionaries only.
INVALID_MINIMAL_FIELDS = [
    ("schema_version", True, TypeError),
    ("schema_version", "1", TypeError),
    ("schema_version", 2, ValueError),
    ("server", [], TypeError),
    ("printers", [], TypeError),
    ("devices", [], TypeError),
    ("server.receiver", "<DELETE>", ValueError),
    ("server.receiver", [], TypeError),
    ("server.receiver.host", "<DELETE>", ValueError),
    ("server.receiver.host", "", ValueError),
    ("server.receiver.host", "   ", ValueError),
    ("server.receiver.host", 123, TypeError),
    ("server.receiver.port", "<DELETE>", ValueError),
    ("server.receiver.port", "5000", TypeError),
    ("server.receiver.port", True, TypeError),
    ("server.receiver.port", 0, ValueError),
    ("server.receiver.port", 65536, ValueError),
]


@pytest.mark.parametrize("path,value,error", INVALID_MINIMAL_FIELDS, ids=[x[0]+"="+str(x[1]) for x in INVALID_MINIMAL_FIELDS])
def test_invalid_global_configuration(minimal_config, tmp_path, path, value, error):
    set_at_path(minimal_config, path, value)
    with pytest.raises(error):
        ConfigManager(tmp_path / "config.yaml").validate(minimal_config)


INVALID_PRINTER_FIELDS = [
    ("printers.printer01", [], TypeError),
    ("printers.printer01.backend", "<DELETE>", ValueError),
    ("printers.printer01.backend", "klipper", ValueError),
    ("printers.printer01.connection", "<DELETE>", ValueError),
    ("printers.printer01.connection", [], TypeError),
    ("printers.printer01.connection.serial_port", "<DELETE>", ValueError),
    ("printers.printer01.connection.serial_port", "  ", ValueError),
    ("printers.printer01.connection.serial_port", 9, TypeError),
    ("printers.printer01.connection.baud_rate", "<DELETE>", ValueError),
    ("printers.printer01.connection.baud_rate", "250000", TypeError),
    ("printers.printer01.connection.baud_rate", True, TypeError),
    ("printers.printer01.connection.baud_rate", 0, ValueError),
    ("printers.printer02.connection", {"serial_port": "/dev/ttyUSB1"}, ValueError),
    ("printers.printer01.detection", "<DELETE>", ValueError),
    ("printers.printer01.detection", 4, TypeError),
    ("printers.printer01.detection.spaghetti", "<DELETE>", ValueError),
    ("printers.printer01.detection.spaghetti", [], TypeError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", "<DELETE>", ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", True, TypeError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", "0.8", TypeError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", 0, ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", 1.2, ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", float("nan"), ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_confidence", float("inf"), ValueError),
    ("printers.printer01.detection.spaghetti.spaghetti_frame_buffer_size", "<DELETE>", ValueError),
    ("printers.printer01.detection.spaghetti.spaghetti_frame_buffer_size", True, TypeError),
    ("printers.printer01.detection.spaghetti.spaghetti_frame_buffer_size", 0, ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_count", "<DELETE>", ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_count", False, TypeError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_count", 0, ValueError),
    ("printers.printer01.detection.spaghetti.critical_spaghetti_count", 6, ValueError),
    ("printers.printer01.detection.filament", "<DELETE>", ValueError),
    ("printers.printer01.detection.filament", [], TypeError),
    ("printers.printer01.detection.filament.filament_motion_timeout_ms", "<DELETE>", ValueError),
    ("printers.printer01.detection.filament.filament_motion_timeout_ms", True, TypeError),
    ("printers.printer01.detection.filament.filament_motion_timeout_ms", -1, ValueError),
    ("printers.printer01.alarms", "<DELETE>", ValueError),
    ("printers.printer01.alarms", [], TypeError),
    ("printers.printer01.alarms.telegram", "<DELETE>", ValueError),
    ("printers.printer01.alarms.telegram", 1, TypeError),
    ("printers.printer01.alarms.buzzer", "<DELETE>", ValueError),
    ("printers.printer01.alarms.pc", "false", TypeError),
]


@pytest.mark.parametrize("path,value,error", INVALID_PRINTER_FIELDS, ids=[x[0]+"="+str(x[1]) for x in INVALID_PRINTER_FIELDS])
def test_invalid_printer_configuration(full_config, tmp_path, path, value, error):
    set_at_path(full_config, path, value)
    with pytest.raises(error):
        ConfigManager(tmp_path / "config.yaml").validate(full_config)


@pytest.mark.parametrize("bad_id", ["", "printer 03", "printer/03", "a"*65, 123])
def test_invalid_printer_identifier(full_config, tmp_path, bad_id):
    full_config["printers"][bad_id] = full_config["printers"].pop("printer02")
    with pytest.raises((ValueError, TypeError)):
        ConfigManager(tmp_path / "config.yaml").validate(full_config)


@pytest.mark.parametrize("bad_id", ["", "client 03", "client/03", "a"*65, 123])
def test_invalid_device_identifier(full_config, tmp_path, bad_id):
    full_config["devices"][bad_id] = full_config["devices"].pop("printer-client-02")
    with pytest.raises((ValueError, TypeError)):
        ConfigManager(tmp_path / "config.yaml").validate(full_config)


@pytest.mark.parametrize("path,value,error", [
    ("devices.printer-client-01", [], TypeError),
    ("devices.printer-client-01", {}, ValueError),
    ("devices.printer-client-01.printer_id", "<DELETE>", ValueError),
    ("devices.printer-client-01.printer_id", True, TypeError),
    ("devices.printer-client-01.printer_id", "printer 01", ValueError),
    ("devices.printer-client-01.printer_id", "missing-printer", ValueError),
    ("devices.printer-client-02.printer_id", "printer01", ValueError),
])
def test_invalid_device_mapping(full_config, tmp_path, path, value, error):
    set_at_path(full_config, path, value)
    with pytest.raises(error):
        ConfigManager(tmp_path / "config.yaml").validate(full_config)


# --- YAML parser and load state --------------------------------------------

@pytest.mark.parametrize("text", [
    "schema_version: 1\nschema_version: 2\n",
    "printers:\n  printer01: {}\n  printer01: {}\n",
    "printers:\n  printer01:\n    backend: marlin\n    backend: mock\n",
])
def test_duplicate_yaml_key_is_rejected(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=r"Duplicate YAML key .* at line \d+"):
        ConfigManager(path).load()


def test_malformed_yaml_is_rejected(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("printers: [broken\n", encoding="utf-8")
    with pytest.raises(yaml.YAMLError):
        ConfigManager(path).load()


def test_missing_config_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        ConfigManager(tmp_path / "does-not-exist.yaml").load()


def test_invalid_reload_preserves_last_good_config(tmp_path, minimal_config):
    path = tmp_path / "config.yaml"
    write_yaml(path, minimal_config)
    manager = ConfigManager(path)
    manager.load()
    broken = deepcopy(minimal_config)
    broken["schema_version"] = 999
    write_yaml(path, broken)
    with pytest.raises(ValueError):
        manager.load()
    assert manager.get_config() == minimal_config
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["schema_version"] == 999


def test_invalid_yaml_reload_preserves_last_good_config(tmp_path, minimal_config):
    path = tmp_path / "config.yaml"
    write_yaml(path, minimal_config)
    manager = ConfigManager(path)
    manager.load()
    path.write_text("schema_version: 1\nschema_version: 2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        manager.load()
    assert manager.get_config() == minimal_config


def test_get_config_returns_deep_copy(tmp_path, full_config):
    path = tmp_path / "config.yaml"
    write_yaml(path, full_config)
    manager = ConfigManager(path)
    manager.load()
    result = manager.get_config()
    result["printers"]["printer01"]["detection"]["spaghetti"]["critical_spaghetti_count"] = 99
    assert manager.get_config() == full_config


def test_load_returns_deep_copy(tmp_path, full_config):
    path = tmp_path / "config.yaml"
    write_yaml(path, full_config)
    manager = ConfigManager(path)
    loaded = manager.load()
    loaded["printers"]["printer01"]["detection"]["spaghetti"]["critical_spaghetti_count"] = 99
    assert manager.get_config() == full_config


# --- Save, atomicity, failures ---------------------------------------------

def test_save_round_trip_and_cleanup(tmp_path, full_config):
    path = tmp_path / "config.yaml"
    manager = ConfigManager(path)
    manager.save(full_config)
    assert path.exists()
    assert manager.get_config() == full_config
    assert ConfigManager(path).load() == full_config
    assert list(yaml.safe_load(path.read_text(encoding="utf-8"))) == ["schema_version", "server", "printers", "devices"]
    assert not list(tmp_path.glob("*.tmp"))


def test_save_copy_is_independent_of_input(tmp_path, full_config):
    manager = ConfigManager(tmp_path / "config.yaml")
    manager.save(full_config)
    full_config["server"]["receiver"]["port"] = 9999
    assert manager.get_config()["server"]["receiver"]["port"] == 5000


def test_invalid_save_does_not_touch_file_or_memory(tmp_path, full_config):
    path = tmp_path / "config.yaml"
    manager = ConfigManager(path)
    manager.save(full_config)
    original_bytes = path.read_bytes()
    saved = manager.get_config()
    invalid = deepcopy(full_config)
    invalid["server"]["receiver"]["port"] = -1
    with pytest.raises(ValueError):
        manager.save(invalid)
    assert path.read_bytes() == original_bytes
    assert manager.get_config() == saved
    assert not list(tmp_path.glob("*.tmp"))


def test_replace_failure_preserves_file_memory_and_cleans_temp(tmp_path, full_config, monkeypatch):
    path = tmp_path / "config.yaml"
    manager = ConfigManager(path)
    manager.save(full_config)
    old_content = path.read_bytes()
    old_config = manager.get_config()
    modified = deepcopy(full_config)
    modified["server"]["receiver"]["port"] = 8080

    def fail_replace(source, destination):
        assert Path(source).parent == path.parent
        assert Path(destination) == path
        raise PermissionError("simulated os.replace failure")

    monkeypatch.setattr(config_manager_module.os, "replace", fail_replace)
    with pytest.raises(PermissionError, match="simulated"):
        manager.save(modified)
    assert path.read_bytes() == old_content
    assert manager.get_config() == old_config
    assert not list(tmp_path.glob("*.tmp"))


def test_temp_file_fsync_failure_preserves_file_memory_and_cleans_temp(tmp_path, full_config, monkeypatch):
    path = tmp_path / "config.yaml"
    manager = ConfigManager(path)
    manager.save(full_config)
    old_content = path.read_bytes()
    old_config = manager.get_config()
    modified = deepcopy(full_config)
    modified["server"]["receiver"]["port"] = 8080

    def fail_fsync(fd):
        raise OSError("simulated temp file fsync failure")

    monkeypatch.setattr(config_manager_module.os, "fsync", fail_fsync)
    with pytest.raises(OSError, match="temp file fsync"):
        manager.save(modified)
    assert path.read_bytes() == old_content
    assert manager.get_config() == old_config
    assert not list(tmp_path.glob("*.tmp"))


def test_parent_directory_fsync_failure_keeps_new_visible_state(tmp_path, full_config, monkeypatch):
    """Post-rename failure is not a rollback: new bytes are already visible."""
    path = tmp_path / "config.yaml"
    manager = ConfigManager(path)
    manager.save(full_config)
    modified = deepcopy(full_config)
    modified["server"]["receiver"]["port"] = 8080
    original_fsync = config_manager_module.os.fsync
    calls = 0

    def fail_second_fsync(fd):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("simulated directory fsync failure")
        return original_fsync(fd)

    monkeypatch.setattr(config_manager_module.os, "fsync", fail_second_fsync)
    with pytest.raises(OSError, match="directory fsync"):
        manager.save(modified)
    assert calls == 2
    assert manager.get_config()["server"]["receiver"]["port"] == 8080
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["server"]["receiver"]["port"] == 8080
    assert not list(tmp_path.glob("*.tmp"))


def test_save_repeatedly_leaves_no_temp_files(tmp_path, full_config):
    path = tmp_path / "config.yaml"
    manager = ConfigManager(path)
    for port in [5000, 5001, 5002]:
        full_config["server"]["receiver"]["port"] = port
        manager.save(full_config)
    assert manager.get_config()["server"]["receiver"]["port"] == 5002
    assert not list(tmp_path.glob("*.tmp"))


def test_save_uses_temp_file_in_same_directory(tmp_path, minimal_config, monkeypatch):
    path = tmp_path / "config.yaml"
    actual_replace = config_manager_module.os.replace
    observed = []

    def replace_spy(source, destination):
        observed.append((Path(source), Path(destination)))
        return actual_replace(source, destination)

    monkeypatch.setattr(config_manager_module.os, "replace", replace_spy)
    ConfigManager(path).save(minimal_config)
    assert len(observed) == 1
    assert observed[0][0].parent == path.parent
    assert observed[0][1] == path
