# -*- coding: utf-8 -*-
import re
from typing import List, Dict, Tuple
import fitz  # PyMuPDF
import tiktoken
import unicodedata

ENC = tiktoken.get_encoding("cl100k_base")

def normalize_text(s: str) -> str:
    # unicode normalize, çift boşluklar, kopmuş tireler, sayfa numaraları
    s = unicodedata.normalize("NFKC", s)
    # satır sonu tireleri → birleştir
    s = re.sub(r"(\w)-\n(\w)", r"\1\2", s)
    # sayfa baş/sonu header/footer sık yakalanan kalıpları temizle (genel)
    s = re.sub(r"\n\d+\s*/\s*\d+\s*\n", "\n", s)          # 12/34
    s = re.sub(r"\n?Page\s+\d+\s*(of\s*\d+)?\n?", "\n", s, flags=re.I)
    s = re.sub(r"\n?Sayfa\s+\d+\s*(/\s*\d+)?\n?", "\n", s, flags=re.I)
    # aşırı boşluk
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()

def extract_pdf(path: str) -> List[Dict]:
    doc = fitz.open(path)
    out = []
    for i, page in enumerate(doc):
        text = page.get_text("text")
        if not text:
            continue
        out.append({"page": i+1, "text": normalize_text(text)})
    doc.close()
    return out

def split_by_headings(text: str) -> List[Tuple[str,str]]:
    """
    Basit başlık-duyarlı bölücü:
    - Markdown-vari H1/H2/H3 benzeri kalıplar
    - Numaralı/harfli başlıklar
    Dönüş: [(section_title, section_text)]
    """
    lines = text.splitlines()
    sections = []
    cur_title = "Giriş"
    cur_buf = []

    def flush():
        if cur_buf:
            sections.append((cur_title, "\n".join(cur_buf).strip()))

    heading_re = re.compile(r"^(#{1,3}\s+.+|[0-9IVXivx]+\.\s+.+|[A-ZÇĞİÖŞÜ]\)\s+.+)$")

    for ln in lines:
        if heading_re.match(ln.strip()):
            flush()
            cur_title = ln.strip().lstrip("# ").strip()
            cur_buf = []
        else:
            cur_buf.append(ln)
    flush()
    return [(t, s) for t, s in sections if s]

def token_len(s: str) -> int:
    return len(ENC.encode(s))

def sliding_window_chunks(text: str, target: int, overlap: int, min_tokens: int) -> List[str]:
    toks = ENC.encode(text)
    chunks = []
    i = 0
    while i < len(toks):
        j = min(i + target, len(toks))
        sub = ENC.decode(toks[i:j])
        if token_len(sub) >= min_tokens:
            chunks.append(sub)
        if j == len(toks):
            break
        i = j - overlap
        if i < 0:
            i = 0
    return chunks

def smart_chunk_sections(sections: List[Tuple[str,str]],
                         target_tokens: int,
                         overlap_tokens: int,
                         min_tokens: int) -> List[Dict]:
    """
    Başlık bazlı böl, sonra pencere yöntemiyle parçalara ayır.
    Her parçada section_title metadataya girsin.
    """
    final = []
    for (title, body) in sections:
        body = normalize_text(body)
        if not body:
            continue
        # kısa ise tek parça bırak
        if token_len(body) <= target_tokens + overlap_tokens:
            final.append({"title": title, "text": body})
            continue
        # uzun ise sliding window
        parts = sliding_window_chunks(body, target_tokens, overlap_tokens, min_tokens)
        for idx, p in enumerate(parts, 1):
            final.append({"title": f"{title} (parça {idx})", "text": p})
    return final

