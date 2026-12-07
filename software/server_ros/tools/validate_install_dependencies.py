# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""CPU dependency smoke checks; no ROS nodes, printer commands or live config."""

import argparse
import importlib
import importlib.metadata as metadata
import importlib.util
import math
from pathlib import Path
import sys
import time


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path, help="Trusted local project best.pt")
    args = parser.parse_args()
    model = args.model.resolve(strict=True)
    require(model.is_file() and model.stat().st_size > 0, "Model missing or empty")
    require(sys.prefix != sys.base_prefix, "Not running in a virtual environment")
    print("Python:", sys.executable, flush=True)
    print("Search path:", *sys.path, sep="\n", flush=True)

    expected = {
        "numpy": ("numpy", "1.26.4"),
        "cv2": ("opencv-python", "4.11.0.86"),
        "scipy": ("scipy", "1.11.4"),
        "torch": ("torch", "2.14.0+cpu"),
        "torchvision": ("torchvision", "0.29.0+cpu"),
        "ultralytics": ("ultralytics", "8.4.116"),
        "flask": ("Flask", "3.0.3"),
        "waitress": ("waitress", "3.0.2"),
        "yaml": ("PyYAML", "6.0.1"),
        "serial": ("pyserial", "3.5"),
        "requests": ("requests", "2.31.0"),
        "PIL": ("Pillow", "10.2.0"),
        "setuptools": ("setuptools", "79.0.1"),
        "sympy": ("sympy", "1.14.0"),
    }
    # These must resolve to the candidate venv, not an older system package.
    venv_required = {"cv2", "torch", "torchvision", "ultralytics", "setuptools", "sympy"}
    modules = {}
    for name, (distribution, wanted) in expected.items():
        module = importlib.import_module(name)
        modules[name] = module
        installed = metadata.version(distribution)
        actual = getattr(module, "__version__", None) if name != "flask" else None
        origin = Path(module.__file__).resolve()
        print(f"{name}: metadata={installed}, runtime={actual}, path={origin}", flush=True)
        require(installed == wanted, f"{name}: expected metadata {wanted}, got {installed}")
        # OpenCV runtime version omits the wheel build suffix.
        runtime_wanted = "4.11.0" if name == "cv2" else wanted
        if actual is not None:
            require(actual == runtime_wanted, f"{name}: wrong imported version {actual}")
        if name in venv_required:
            require(origin.is_relative_to(Path(sys.prefix).resolve()),
                    f"{name}: candidate package shadowed by {origin}")
    opencv_names = {"opencv-python", "opencv-contrib-python", "opencv-python-headless",
                    "opencv-contrib-python-headless"}
    installed_cv = {dist.metadata["Name"].lower().replace("_", "-")
                    for dist in metadata.distributions() if dist.metadata.get("Name")
                    and dist.metadata["Name"].lower().replace("_", "-") in opencv_names}
    require(installed_cv == {"opencv-python"}, f"Unexpected OpenCV distributions: {installed_cv}")
    print("PASS: candidate imports and package precedence", flush=True)

    np, cv2, torch = (modules[name] for name in ("numpy", "cv2", "torch"))
    image = np.zeros((480, 640, 3), dtype=np.uint8)
    require(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).shape == (480, 640), "Color conversion")
    ok, encoded = cv2.imencode(".jpg", image)
    require(ok, "JPEG encoding")
    require(cv2.imdecode(encoded, cv2.IMREAD_COLOR).shape == image.shape, "JPEG decoding")
    print("PASS: OpenCV / NumPy / JPEG", flush=True)

    from scipy.linalg import det
    require(np.isclose(det(np.eye(3)), 1.0), "SciPy determinant")
    print("PASS: SciPy / NumPy", flush=True)
    require(torch.version.cuda is None and not torch.cuda.is_available(), "Not a CPU-only torch build")
    array = np.ones(3, dtype=np.float32)
    tensor = torch.from_numpy(array)
    require(tensor.sum().item() == 3.0 and np.array_equal(tensor.numpy(), array), "Torch / NumPy")
    from torchvision.ops import nms
    require(nms(torch.tensor([[0., 0., 1., 1.]]), torch.tensor([1.]), 0.5).tolist() == [0],
            "Torchvision compiled CPU operator")
    print("PASS: PyTorch / NumPy / Torchvision CPU operator", flush=True)

    from rclpy.type_support import check_for_type_support
    from fault_detector_interfaces.msg import FilamentTelemetry
    from fault_detector_interfaces.srv import GetPrinterStatus
    from std_srvs.srv import Trigger
    for interface in (FilamentTelemetry, GetPrinterStatus, Trigger):
        check_for_type_support(interface)
    FilamentTelemetry()
    GetPrinterStatus.Request()
    print("PASS: existing ROS generated message and service type support", flush=True)

    # Exercise the actual production detector, not a downloaded example model.
    from ultralytics import settings
    settings.update({"sync": False})
    detector_path = model.parent / "ai_detector.py"
    spec = importlib.util.spec_from_file_location("candidate_ai_detector", detector_path)
    require(spec is not None and spec.loader is not None, "Cannot load detector source")
    detector_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(detector_module)
    started = time.perf_counter()
    detector = detector_module.SpaghettiDetector()
    load_ms = (time.perf_counter() - started) * 1000
    started = time.perf_counter()
    detector.predict(encoded.tobytes())
    first_ms = (time.perf_counter() - started) * 1000
    require(detector.result["detection_valid"] is True, "Detector rejected JPEG")
    confidence = float(detector.result["spaghetti_confidence"])
    require(math.isfinite(confidence) and 0 <= confidence <= 1, "Invalid confidence")
    print(f"PASS: local model CPU inference; load={load_ms:.1f} ms, first frame={first_ms:.1f} ms",
          flush=True)
    times = []
    for _ in range(3):
        started = time.perf_counter()
        detector.predict(encoded.tobytes())
        times.append((time.perf_counter() - started) * 1000)
        require(detector.result["detection_valid"] is True, "Repeat inference failed")
    print("Warm inference (ms):", ", ".join(f"{value:.1f}" for value in times), flush=True)
    print("PASS: runtime smoke checks (not detection-accuracy or throughput validation)", flush=True)


if __name__ == "__main__":
    main()
