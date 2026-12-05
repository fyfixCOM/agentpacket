"""QR-code transport for AgentPacket.

A packed `.packet` file is split into numbered, checksummed text chunks
(see `packet.split_text`); each chunk becomes one QR PNG. The PNGs can be
shown on screen / printed / photographed and scanned back on another
machine, where `import_qr` reassembles and integrity-checks the packet.

QR support is an *optional* extra so the core package stays zero-dependency:

    pip install "agentpacket[qr]"        # export (qrcode + Pillow)
    pip install opencv-python-headless   # …plus this to scan PNGs back

Decoding tries pyzbar first (needs the system zbar library), then OpenCV.
"""

from __future__ import annotations

import os
import re

from .packet import SPLIT_MAGIC, join_text, split_text

_BLOCK_RE = re.compile(
    re.escape(SPLIT_MAGIC) + r" part=\d+/\d+ sha256=[0-9a-f]{64}\n.*?\nAGENTPACKET-ENDPART",
    re.DOTALL,
)

_INSTALL_HINT = (
    "QR transport needs the optional 'qr' extra:\n"
    "    pip install \"agentpacket[qr]\"\n"
    "(scanning PNGs back additionally needs a decoder: "
    "pip install opencv-python-headless)"
)


def _require_qrcode():
    try:
        import qrcode
    except ImportError as exc:
        raise RuntimeError(_INSTALL_HINT) from exc
    return qrcode


def export_qr(data: bytes, out_dir: str, chunk_size: int = 600, prefix: str = "part") -> list[str]:
    """Write one QR PNG per split chunk of `data` into `out_dir`. Returns paths."""
    qrcode = _require_qrcode()
    text = split_text(data, chunk_size=chunk_size)
    blocks = _BLOCK_RE.findall(text)
    if not blocks:
        raise ValueError("no split parts found (internal error)")
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for i, block in enumerate(blocks, start=1):
        qr = qrcode.QRCode(
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=2,
        )
        qr.add_data(block)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        path = os.path.join(out_dir, f"{prefix}-{i:03d}.png")
        img.save(path)
        paths.append(path)
    return paths


def _decode_one(path: str) -> str:
    # Backend 1: pyzbar (needs system libzbar).
    try:
        from PIL import Image
        from pyzbar.pyzbar import decode as zbar_decode

        results = zbar_decode(Image.open(path))
        if results:
            return results[0].data.decode("utf-8")
    except Exception:
        pass
    # Backend 2: OpenCV — try several detectors/image variants, since the
    # stock detector can be flaky on dense codes or noisy photos.
    try:
        import cv2

        img = cv2.imread(path)
        if img is None:
            raise ValueError(f"cannot read image: {path}")
        variants = [img]
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            variants.append(gray)
            _ret, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            variants.append(bw)
        except Exception:
            pass
        detectors = []
        for make in (getattr(cv2, "QRCodeDetector", None), getattr(cv2, "QRCodeDetectorAruco", None)):
            if make is not None:
                try:
                    detectors.append(make())
                except Exception:
                    pass
        for detector in detectors:
            for variant in variants:
                decoded, _points, _straight = detector.detectAndDecode(variant)
                if decoded:
                    return decoded
    except ImportError:
        pass
    raise RuntimeError(
        f"could not decode QR image {path!r}. Install a decoder backend:\n"
        "    pip install opencv-python-headless\n"
        "(or pyzbar + the system zbar library)"
    )


def import_qr(dir_path: str) -> bytes:
    """Decode every QR PNG in `dir_path`, reassemble and integrity-check."""
    if not os.path.isdir(dir_path):
        raise ValueError(f"not a directory: {dir_path}")
    files = sorted(
        f for f in os.listdir(dir_path) if f.lower().endswith((".png", ".jpg", ".jpeg"))
    )
    if not files:
        raise ValueError(f"no QR images (*.png/*.jpg) found in {dir_path}")
    texts = [_decode_one(os.path.join(dir_path, f)) for f in files]
    return join_text("\n".join(texts))
