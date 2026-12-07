"""Download Google's MediaPipe browser files (Apache-2.0) from the npm registry. Needed once; about 40 MB."""
import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

VENDOR = Path(__file__).resolve().parent.parent / "static" / "vendor"
PACKAGES = [
    ("holistic", "0.5.1675471629", "holistic", "8a3c0632e40e761e637d020738e96dc54d9bbbd4330ce2b206469fe467fd708b",
     ['holistic.binarypb', 'holistic.js', 'holistic_solution_packed_assets.data', 'holistic_solution_packed_assets_loader.js', 'holistic_solution_simd_wasm_bin.data', 'holistic_solution_simd_wasm_bin.js', 'holistic_solution_simd_wasm_bin.wasm', 'holistic_solution_wasm_bin.js', 'holistic_solution_wasm_bin.wasm', 'pose_landmark_full.tflite']),
    ("hands", "0.4.1675469240", "hands", "bdd5be939c60cbd72a49f4b6141407683cf2a67263598e1a44757d70b3dfcb8a",
     ['hand_landmark_full.tflite', 'hands.binarypb', 'hands.js', 'hands_solution_packed_assets.data', 'hands_solution_packed_assets_loader.js', 'hands_solution_simd_wasm_bin.data', 'hands_solution_simd_wasm_bin.js', 'hands_solution_simd_wasm_bin.wasm', 'hands_solution_wasm_bin.js', 'hands_solution_wasm_bin.wasm']),
    ("drawing_utils", "0.3.1675466124", "drawing", "db231c42f05956d6726452cd06f7cf5dd7014a0837fc2f9e0d6ce52b9bb273a6",
     ['drawing_utils.js']),
]


def main():
    for name, version, folder, checksum, files in PACKAGES:
        target = VENDOR / folder
        if all((target / f).exists() for f in files):
            continue
        url = f"https://registry.npmjs.org/@mediapipe/{name}/-/{name}-{version}.tgz"
        print(f"Downloading tracking files: {name} ...", flush=True)
        try:
            data = urllib.request.urlopen(url, timeout=180).read()
        except Exception as error:
            sys.exit(f"Download failed: {error}\nCheck your internet connection and run setup again.")
        if hashlib.sha256(data).hexdigest() != checksum:
            sys.exit("Downloaded file does not match the expected checksum. Run setup again.")
        target.mkdir(parents=True, exist_ok=True)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for f in files:  # only the listed names are written
                (target / f).write_bytes(archive.extractfile("package/" + f).read())
    print("Tracking files are ready.")


if __name__ == "__main__":
    main()
