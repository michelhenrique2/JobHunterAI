import re
from collections import Counter
from pathlib import Path
from typing import List, Set

try:
    from PyPDF2 import PdfReader
except Exception:
    PdfReader = None


STOPWORDS = {
    'de','a','o','e','do','da','dos','das','em','um','uma','para','com','por','no','na','nos','nas',
    'and','or','the','of','in','on','at','is','are','be','to','for','by','from'
}


def extract_text_from_pdf(path: str) -> str:
    p = Path(path)
    if not p.exists():
        return ""
    if PdfReader is None:
        raise RuntimeError("PyPDF2 not installed")
    text_parts = []
    try:
        reader = PdfReader(str(p))
        for page in reader.pages:
            try:
                text = page.extract_text() or ''
            except Exception:
                text = ''
            text_parts.append(text)
    except Exception:
        return ''
    return '\n'.join(text_parts)


def extract_keywords_from_text(text: str, top_n: int = 40) -> List[str]:
    if not text:
        return []
    text = text.lower()
    # keep words and numbers
    tokens = re.findall(r"[a-z0-9çãáéíóúâêô]+", text)
    tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 2]
    counts = Counter(tokens)
    most = [w for w, _ in counts.most_common(top_n)]
    return most


def extract_keywords_from_pdf(path: str, top_n: int = 40) -> List[str]:
    text = extract_text_from_pdf(path)
    return extract_keywords_from_text(text, top_n=top_n)
