"""Downloads the meaning model (about 130MB) into models/. Run: python ml/get_model.py"""
import hashlib
import urllib.request
from pathlib import Path

BASE = "https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/"
FILES = {"onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
         "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"}
MODELS = Path(__file__).parents[1] / "models"


def main():
    MODELS.mkdir(exist_ok=True)
    for name, wanted in FILES.items():
        target = MODELS / Path(name).name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == wanted:
            print(target.name, "is ready")
            continue
        with urllib.request.urlopen(BASE + name, timeout=120) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != wanted:
            raise SystemExit(f"{name}: the file is not the one we tested")
        target.write_bytes(data)
        print(target.name, len(data) // 1_000_000, "MB")


if __name__ == "__main__":
    main()
