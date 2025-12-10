# ingest_pdf_multi.py
import os, re, glob
from pathlib import Path
from typing import List, Dict
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct

# Tüm ayarları config.py ile aynı yerden çekelim
from config import QDRANT_URL, COLLECTION_NAME, EMBEDDING_MODEL_NAME, EMBEDDING_DIM

CHUNK_SIZE = 1200
OVERLAP = 180
MIN_LEN = 200


def clean_text(t: str) -> str:
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    # header/footer numaraları & çıplak tek satır sayfalar:
    t = re.sub(r"\n?\s*\d+\s*\n", "\n", t)
    return t.strip()


def split_by_sentences(text: str) -> List[str]:
    # basit cümle bölücü (nokta, noktalı virgül, soru)
    parts = re.split(r"(?<=[\.\?\!])\s+", text)
    out, cur = [], ""
    for s in parts:
        if len(cur) + len(s) + 1 < CHUNK_SIZE:
            cur = (cur + " " + s).strip()
        else:
            if len(cur) >= MIN_LEN:
                out.append(cur)
            cur = s
    if len(cur) >= MIN_LEN:
        out.append(cur)

    # overlap uygula
    with_overlap = []
    for i, ch in enumerate(out):
        if i == 0:
            with_overlap.append(ch)
        else:
            prev_tail = out[i - 1][-OVERLAP:]
            with_overlap.append((prev_tail + " " + ch).strip())
    return with_overlap


def extract_sections(pdf_path: Path) -> List[Dict]:
    reader = PdfReader(str(pdf_path))
    chunks = []
    for i, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        txt = clean_text(txt)
        if not txt:
            continue

        lines = [l.strip() for l in txt.split("\n") if l.strip()]
        if not lines:
            continue

        # kaba başlık yakalayıcı: ilk satır başlık olabilir
        title = lines[0][:120] if len(lines[0].split()) <= 14 else ""
        body = "\n".join(lines[1:]) if title else "\n".join(lines)

        for ch in split_by_sentences(body):
            if title:
                ch_txt = f"{title}\n\n{ch}"
            else:
                ch_txt = ch
            chunks.append({"text": ch_txt, "page": i, "title": title})
    return chunks


def main(input_dir: str | None = None):
    # DOCS_DIR env yoksa default: docs/raw_pdfs
    if input_dir is None:
        input_dir = os.getenv("DOCS_DIR", "docs/raw_pdfs")

    model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    client = QdrantClient(url=QDRANT_URL)

    # koleksiyon yoksa oluştur, varsa aynen kullan
    try:
        client.get_collection(COLLECTION_NAME)
        print(f"Collection {COLLECTION_NAME} already exists, reusing.")
    except Exception:
        print(f"Creating collection {COLLECTION_NAME} with dim={EMBEDDING_DIM}")
        client.recreate_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=EMBEDDING_DIM, distance=Distance.COSINE),
        )

    points = []
    pid = 1
    pdf_pattern = os.path.join(input_dir, "*.pdf")
    pdf_files = glob.glob(pdf_pattern)

    if not pdf_files:
        print(f"No PDFs found in: {input_dir}")
        return

    for pdf in pdf_files:
        src = Path(pdf).name  # dosya adı → kaynak_id gibi kullanacağız
        print(f"Processing: {src}")
        for ch in extract_sections(Path(pdf)):
            vec = model.encode(ch["text"]).tolist()

            # query.py'nin beklediği alan adları:
            payload = {
                "text": ch["text"],
                "kaynak_id": src,          # source_id olarak kullanılacak
                "vucut_bolgesi": None,     # şimdilik boş, istersen sonra catalog.csv'den doldururuz
                "yayin_yili": None,
                "kanit_duzeyi": None,
                "page": ch["page"],
                "section_title": ch["title"],
            }

            points.append(PointStruct(id=pid, vector=vec, payload=payload))
            pid += 1

    # batch insert
    for i in range(0, len(points), 256):
        client.upsert(collection_name=COLLECTION_NAME, points=points[i : i + 256])

    print(f"Upserted {len(points)} chunks into {COLLECTION_NAME}")


if __name__ == "__main__":
    main()
