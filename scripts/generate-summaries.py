import argparse
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import onnxruntime as ort
from kokoro_onnx import Kokoro
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "summaries"
ASSETS = ROOT / "app/src/main/assets/books"
INK = HexColor("#17283C")
MUTED = HexColor("#41546A")
ACCENT = HexColor("#9C3E13")
PAGE_WIDTH, PAGE_HEIGHT = 390, 700
FRAME = 30


def parse_summary(path):
    front, *sections = re.split(r"(?m)^## ", path.read_text(encoding="utf-8"))
    title, author = front.strip().splitlines()
    chapters = []
    for section in sections:
        heading, _, content = section.strip().partition("\n")
        paragraphs = [" ".join(block.split()) for block in content.strip().split("\n\n") if block.strip()]
        if not paragraphs:
            raise ValueError(f"{path}: {heading!r} needs text")
        chapters.append((heading, paragraphs))
    if not title.startswith("# ") or not chapters:
        raise ValueError(f"{path}: expected a title, author and chapter headings")
    return title[2:], author, chapters


def write_pdf(path, title, author, chapters):
    document = canvas.Canvas(str(path), pagesize=(PAGE_WIDTH, PAGE_HEIGHT), invariant=1, pageCompression=1)
    document.setTitle(f"{title} - Shruti summary")
    document.setAuthor("Shruti")
    body_style = ParagraphStyle(
        "Body", fontName="Helvetica", fontSize=12.5, leading=17.5, alignment=TA_LEFT, textColor=INK,
    )
    heading_style = ParagraphStyle("Chapter", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=INK)

    for index, (heading, paragraphs) in enumerate(chapters, 1):
        document.setFillColor(HexColor("#FFFCF6"))
        document.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
        document.setFillColor(ACCENT)
        document.setFont("Helvetica-Bold", 9)
        document.drawString(FRAME, PAGE_HEIGHT - 39, "SHRUTI  /  ORIGINAL SUMMARY")
        document.setFillColor(INK)
        document.setFont("Helvetica-Bold", 26)
        document.drawString(FRAME, PAGE_HEIGHT - 78, title)
        document.setFillColor(MUTED)
        document.setFont("Helvetica", 10)
        document.drawString(FRAME, PAGE_HEIGHT - 100, f"Based on the book by {author}")
        document.setStrokeColor(HexColor("#D8CEC1"))
        document.line(FRAME, PAGE_HEIGHT - 119, PAGE_WIDTH - FRAME, PAGE_HEIGHT - 119)
        cursor = PAGE_HEIGHT - 141
        blocks = [(heading, heading_style, 16)] + [(text, body_style, 11) for text in paragraphs]
        for text, style, space in blocks:
            paragraph = Paragraph(escape(text), style)
            _, height = paragraph.wrap(PAGE_WIDTH - 2 * FRAME, PAGE_HEIGHT)
            cursor -= height
            if cursor < 49:
                raise ValueError(f"{title}: text does not fit on the page for {heading!r}")
            paragraph.drawOn(document, FRAME, cursor)
            cursor -= space
        document.setFillColor(MUTED)
        document.setFont("Helvetica", 9)
        document.drawString(FRAME, 27, "Companion to Shruti's synthetic narration")
        document.drawRightString(PAGE_WIDTH - FRAME, 27, f"{index} / {len(chapters)}")
        document.showPage()
    document.save()


def write_audio(path, narrator, heading, paragraphs):
    segments = []
    for text in [f"{heading}.", *paragraphs]:
        samples, rate = narrator.create(text, voice="af_heart", speed=0.95, lang="en-us")
        segments.extend([samples, np.zeros(int(rate * 0.38), dtype=np.float32)])
    audio = np.concatenate(segments).astype("<f4")
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-f", "f32le", "-ar", str(rate),
         "-ac", "1", "-i", "pipe:0", "-af", "loudnorm=I=-17:TP=-2:LRA=7", "-ar", str(rate),
         "-c:a", "libmp3lame", "-b:a", "64k", "-metadata", f"title={heading}", str(path)],
        input=audio.tobytes(), check=True,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate Shruti's offline summary PDFs and MP3s")
    parser.add_argument("--model", required=True)
    parser.add_argument("--voices", required=True)
    args = parser.parse_args()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    session = ort.InferenceSession(args.model, sess_options=options, providers=["CPUExecutionProvider"])
    narrator = Kokoro.from_session(session, args.voices)

    for path in sorted(INPUTS.glob("*-summary.md")):
        title, author, chapters = parse_summary(path)
        destination = ASSETS / path.stem
        audio_dir = destination / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        write_pdf(destination / "summary.pdf", title, author, chapters)
        expected = set()
        for index, (heading, paragraphs) in enumerate(chapters, 1):
            name = f"{index:02d} {heading}.mp3"
            print(f"{title}: {name}", flush=True)
            write_audio(audio_dir / name, narrator, heading, paragraphs)
            expected.add(name)
        for stale in audio_dir.glob("*.mp3"):
            if stale.name not in expected:
                stale.unlink()


if __name__ == "__main__":
    main()
