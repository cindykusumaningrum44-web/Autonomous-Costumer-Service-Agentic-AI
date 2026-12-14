"""Uji save_uploaded_image() dari streamlit_app.py terhadap kasus pinggir."""

import sys
sys.path.insert(0, ".")
import types
import importlib.util
from pathlib import Path

from PIL import Image


class _Stub:
    """Stub streamlit minimal supaya streamlit_app.py bisa di-import."""

    def __getattr__(self, name):
        return _Stub()

    def __call__(self, *a, **k):
        return _Stub()

    def __iter__(self):
        return iter([_Stub(), _Stub(), _Stub()])

    def __getitem__(self, i):
        return _Stub()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __bool__(self):
        return False


def build_module():
    st = _Stub()
    st.cache_resource = lambda *a, **k: (lambda f: f)
    st.tabs = lambda *a, **k: [_Stub(), _Stub(), _Stub()]
    st.columns = lambda n=4, *a, **k: [_Stub() for _ in range(n if isinstance(n, int) else 4)]
    st.secrets = {}
    st.session_state = {}
    sys.modules["streamlit"] = st

    spec = importlib.util.spec_from_file_location("app_mod", "streamlit_app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeUpload:
    def __init__(self, data, name):
        self._d = data
        self.name = name

    def getvalue(self):
        return self._d


def make_cases(tmp: Path):
    cases = []

    # 1. JPG normal
    p = tmp / "normal.jpg"
    Image.new("RGB", (200, 200), (200, 150, 100)).save(p, "JPEG")
    cases.append(("JPG normal", p.read_bytes()))

    # 2. PNG
    p = tmp / "gambar.png"
    Image.new("RGB", (200, 200), (100, 150, 200)).save(p, "PNG")
    cases.append(("PNG", p.read_bytes()))

    # 3. PNG transparan (RGBA)
    p = tmp / "transparan.png"
    Image.new("RGBA", (200, 200), (255, 0, 0, 128)).save(p, "PNG")
    cases.append(("PNG RGBA", p.read_bytes()))

    # 4. WebP
    p = tmp / "foto.webp"
    Image.new("RGB", (200, 200), (10, 200, 10)).save(p, "WEBP")
    cases.append(("WebP", p.read_bytes()))

    # 5. BMP
    p = tmp / "gambar.bmp"
    Image.new("RGB", (200, 200), (10, 10, 200)).save(p, "BMP")
    cases.append(("BMP", p.read_bytes()))

    # 6. PNG tapi dinamai .jpg
    p = tmp / "nipu.png"
    Image.new("RGB", (200, 200), (99, 99, 99)).save(p, "PNG")
    cases.append(("PNG bernama .jpg", p.read_bytes()))

    # 7. Melebihi 5 MB
    import io
    buf = io.BytesIO()
    big = Image.effect_noise((3000, 3000), 100).convert("RGB")
    big.save(buf, "JPEG", quality=100)
    data = buf.getvalue()
    if len(data) <= 5 * 1024 * 1024:
        # paksa lebih besar dengan padding
        data = data + b"\x00" * (5 * 1024 * 1024 + 1024 - len(data) + 1)
    cases.append(("Lebih dari 5 MB", data))

    # 8. Bukan gambar
    cases.append(("File teks", b"ini bukan gambar sama sekali"))

    # 9. File kosong
    cases.append(("Kosong", b""))

    return cases


def main():
    tmp = Path(".tmp_test/edge")
    tmp.mkdir(parents=True, exist_ok=True)

    try:
        mod = build_module()
    except Exception as exc:
        print("GAGAL import streamlit_app.py:", type(exc).__name__, exc)
        return

    fn = mod.save_uploaded_image
    print(f"{'kasus':22s} {'hasil':8s} keterangan")
    print("-" * 78)

    for label, data in make_cases(tmp):
        try:
            path = fn(FakeUpload(data, "x"))
            print(f"{label:22s} {'OK':8s} -> {Path(path).suffix}")
        except ValueError as exc:
            print(f"{label:22s} {'DITOLAK':8s} ValueError: {exc}")
        except Exception as exc:
            print(f"{label:22s} {'CRASH':8s} {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
