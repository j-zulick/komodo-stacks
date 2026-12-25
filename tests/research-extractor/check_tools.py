"""Runs inside the image: PDF text, a scanned page and an image are still read. Pages in a browser are checked live."""
import pathlib, subprocess, sys, tempfile
sys.path.append("/usr/lib/python3/dist-packages")
from PIL import Image, ImageDraw, ImageFont

WORDS = "Harbor Bridge closed on March 3"


def out(*args):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30, check=True).stdout.decode()


def text_pdf(path):
    draw = b"BT /F1 24 Tf 72 700 Td (" + WORDS.encode() + b") Tj ET"
    parts = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
             b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
             b"/Resources << /Font << /F1 5 0 R >> >> >>",
             b"<< /Length %d >>stream\n%s\nendstream" % (len(draw), draw),
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    data, at = b"%PDF-1.4\n", []
    for n, part in enumerate(parts, 1):
        at.append(len(data)); data += b"%d 0 obj%s endobj\n" % (n, part)
    start = len(data)
    data += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % a for a in at)
    path.write_bytes(data + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % start)


def ocr(png):
    return out("tesseract", str(png), "stdout", "-l", "eng", "--psm", "3")


with tempfile.TemporaryDirectory() as d:
    root = pathlib.Path(d)
    text_pdf(root / "text.pdf")
    assert "Pages:" in out("pdfinfo", str(root / "text.pdf")), "pdfinfo"
    assert WORDS in out("pdftotext", "-layout", str(root / "text.pdf"), "-"), "pdftotext"
    picture = Image.new("RGB", (1200, 300), "white")
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 48)
    ImageDraw.Draw(picture).text((60, 110), WORDS, fill="black", font=font)
    picture.save(root / "image.png"); picture.save(root / "scan.pdf")
    assert WORDS in ocr(root / "image.png"), "OCR of an image"
    assert WORDS not in out("pdftotext", str(root / "scan.pdf"), "-"), "the scan must have no text layer"
    out("pdftoppm", "-singlefile", "-scale-to", "1800", "-png", str(root / "scan.pdf"), str(root / "page"))
    assert WORDS in ocr(root / "page.png"), "OCR of a scanned page"
    print("PDF text, image and scanned page: all read")
