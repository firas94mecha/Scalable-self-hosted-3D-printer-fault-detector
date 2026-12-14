# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Copy tracked package inputs and check an isolated ROS build without running nodes."""

import argparse
import filecmp
import importlib
from pathlib import Path
import shutil
import subprocess
import sys


PACKAGES = ("fault_detector_interfaces", "fault_detector_nodes")
ENTRY_POINTS = {
    "http_receiver": "http_receiver",
    "vision_detector": "vision_detector",
    "filament_monitor": "filament_monitor",
    "fault_manager": "fault_manager",
    "printer_motion_detector": "printer_motion_srv",
    "alarm_manager": "alarm_manager",
    "printer_controller": "printer_controller",
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def copy_sources(workspace, target):
    # An allowlist of package inputs: source, manifests, resources, model and
    # frontend assets. Do not export arbitrary tracked runtime files.
    names = {"package.xml", "CMakeLists.txt", "setup.py", "setup.cfg", "LICENSE"}
    paths = subprocess.check_output(
        ["git", "-C", str(workspace), "ls-files", "-z", "--", "src"]
    ).split(b"\0")
    count = 0
    for raw in filter(None, paths):
        relative = Path(raw.decode())
        if len(relative.parts) < 3 or relative.parts[:1] != ("src",) or relative.parts[1] not in PACKAGES:
            continue
        tail = relative.parts[2:]
        allowed = (
            (len(tail) == 1 and relative.name in names)
            or (relative.parts[1] == PACKAGES[0] and tail[0] in {"msg", "srv"}
                and relative.suffix in {".msg", ".srv"})
            or tail == ("resource", "fault_detector_nodes")
            or tail == ("launch", "launch.py")
            or (tail[0] == "fault_detector_nodes" and relative.suffix == ".py"
                and relative.name != "config.py")
            or tail == ("fault_detector_nodes", "vision", "best.pt")
            or (tail[:3] == ("fault_detector_nodes", "management", "web_ui")
                and relative.suffix in {".html", ".css", ".js"})
        )
        if not allowed:
            continue
        source = workspace / relative
        require(source.is_file() and not source.is_symlink()
                and source.resolve().is_relative_to(workspace.resolve()), f"Invalid tracked input: {relative}")
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        count += 1
    for package in PACKAGES:
        require((target / "src" / package / "package.xml").is_file(), f"Missing {package} manifest")
    source_package = target / "src" / PACKAGES[1] / PACKAGES[1]
    require((source_package / "vision/best.pt").stat().st_size > 0, "Missing trained model")
    require((source_package / "management/web_ui/templates/dashboard.html").is_file(), "Missing Web UI assets")
    print(f"PASS: copied {count} tracked build inputs to independent workspace", flush=True)


def check_build(root, venv):
    from ament_index_python.packages import get_package_prefix, get_package_share_directory
    from rclpy.type_support import check_for_type_support

    require(Path(sys.prefix).resolve() == venv.resolve(), "Unexpected Python environment")
    for package in PACKAGES:
        prefix = Path(get_package_prefix(package)).resolve()
        require(prefix == (root / "install" / package).resolve(), f"Wrong package prefix: {prefix}")
        module = importlib.import_module(package)
        require(Path(module.__file__).resolve().is_relative_to(root), f"Old overlay imported: {package}")
        print(f"PASS: {package} resolved from independent overlay: {prefix}", flush=True)
    cache = (root / "build" / PACKAGES[0] / "CMakeCache.txt").read_text()
    python_values = [line.split("=", 1)[1] for line in cache.splitlines()
                     if line.startswith(("Python3_EXECUTABLE:", "_Python3_EXECUTABLE:"))]
    require(python_values and all(Path(value).parent == venv / "bin" for value in python_values),
            f"CMake Python selection is not candidate venv: {python_values}")
    print(f"PASS: CMake Python interpreter: {python_values}", flush=True)

    count = 0
    for kind in ("msg", "srv"):
        generated = importlib.import_module(f"{PACKAGES[0]}.{kind}")
        definitions = sorted((root / "src" / PACKAGES[0] / kind).glob(f"*.{kind}"))
        require(definitions, f"No {kind} definitions")
        for definition in definitions:
            cls = getattr(generated, definition.stem)
            check_for_type_support(cls)
            if kind == "msg":
                cls()
            else:
                cls.Request()
                cls.Response()
            count += 1
    print(f"PASS: all {count} generated message/service types", flush=True)

    executable_dir = root / "install" / PACKAGES[1] / "lib" / PACKAGES[1]
    for entry, module_name in ENTRY_POINTS.items():
        executable = executable_dir / entry
        with executable.open("rb") as stream:
            shebang = stream.readline().decode().strip()
        require(shebang.startswith("#!"), f"Missing shebang: {entry}")
        interpreter = Path(shebang[2:])
        # Do not resolve the interpreter symlink to /usr/bin/python3: the
        # lexical venv path is what selects pyvenv.cfg at runtime.
        require(interpreter.parent == venv / "bin" and interpreter.name.startswith("python")
                and interpreter.is_file(), f"Wrong interpreter: {entry}: {shebang}")
        module = importlib.import_module(f"{PACKAGES[1]}.{module_name}")
        require(Path(module.__file__).resolve().is_relative_to(root) and callable(module.main),
                f"Invalid node entry point: {entry}")
        print(f"PASS: {entry}: {shebang}", flush=True)

    share = Path(get_package_share_directory(PACKAGES[1]))
    require((share / "launch/launch.py").is_file(), "Installed launch file missing")
    package = importlib.import_module(PACKAGES[1])
    installed = Path(package.__file__).parent
    source = root / "src" / PACKAGES[1] / PACKAGES[1]
    assets = [source / "vision/best.pt"]
    assets.extend(p for p in (source / "management/web_ui").rglob("*")
                  if p.is_file() and p.suffix in {".html", ".css", ".js"})
    for asset in assets:
        actual = installed / asset.relative_to(source)
        require(actual.is_file() and actual.resolve().is_relative_to(root)
                and filecmp.cmp(asset, actual, shallow=False), f"Missing or incorrect packaged asset: {actual}")
    print(f"PASS: installed launch file, model and {len(assets) - 1} Web UI assets", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("copy", "check"))
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    if args.mode == "copy":
        copy_sources(args.first.resolve(), args.second.resolve())
    else:
        check_build(args.first.resolve(), args.second.resolve())


if __name__ == "__main__":
    main()
