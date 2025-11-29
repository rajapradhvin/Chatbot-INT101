import os, re, json
from typing import List, Dict
from PyPDF2 import PdfReader

KEEP_TXT_NAMES = {
    "assessment due dates.txt",
    "due dates.txt",
    "assessment dates.txt",
    "assessments.txt",
}

class KnowledgeBase:
    def __init__(self, root_dir: str = "INT101", data_path: str = "data.json"):
        self.root_dir = root_dir
        self.data_path = data_path
        self.entries: List[Dict] = self._build_from_files()
        self._save_to_json(self.data_path)
        self._prepare_terms()

    def _build_from_files(self) -> List[Dict]:
        entries: List[Dict] = []
        counter = 0
        for dirpath, _, filenames in os.walk(self.root_dir):
            for fname in filenames:
                low = fname.lower()
                fpath = os.path.join(dirpath, fname)
                rel = os.path.relpath(fpath, self.root_dir)

                text = ""
                if low.endswith(".pdf"):
                    text = self._read_pdf(fpath)
                elif low.endswith(".txt") and low in KEEP_TXT_NAMES:
                    text = self._read_txt(fpath)
                else:
                    continue

                text = re.sub(r"\s+", " ", text).strip()
                if not text:
                    continue

                for chunk in self._chunk_text(text, max_chars=1200, overlap=250):
                    entries.append({"id": counter, "source": rel, "content": chunk})
                    counter += 1
        print(f"Built knowledge base with {len(entries)} chunks.")
        return entries

    def _read_pdf(self, path: str) -> str:
        parts = []
        try:
            reader = PdfReader(path)
            for p in reader.pages:
                t = p.extract_text() or ""
                parts.append(t)
        except Exception as e:
            print("PDF error:", path, repr(e))
        return "\n".join(parts)

    def _read_txt(self, path: str) -> str:
        for enc in ("utf-8","utf-16","latin-1"):
            try:
                with open(path, "r", encoding=enc, errors="ignore") as f:
                    return f.read()
            except Exception:
                continue
        return ""

    def _chunk_text(self, text: str, max_chars=1200, overlap=250) -> List[str]:
        if len(text) <= max_chars:
            return [text]
        chunks = []
        n = len(text)
        start = 0
        while start < n:
            end = min(start + max_chars, n)
            if end < n:
                cut = text.rfind(".", start, end)
                if cut != -1 and cut > start + 200:
                    end = cut + 1
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            if end == n: break
            start = max(0, end - overlap)
        return chunks

    def _prepare_terms(self):
        for e in self.entries:
            e["terms"] = self._normalise_terms(e["content"])

    def _normalise_terms(self, text: str):
        words = re.findall(r"[a-zA-Z']+", text.lower())
        stop = {"the","a","an","in","on","at","of","and","or","to","for","is","are","was","were","it","as","by","with","from","be","been","being","this","that","i","you","we","they","he","she","them","his","her","their","our","your","what","when","where","which","who","how","why"}
        return set(w for w in words if w not in stop)

    def search(self, query: str, top_k: int = 6) -> List[Dict]:
        q = (query or "").strip()
        if not q: return []
        q_terms = self._normalise_terms(q)
        scored = []
        for e in self.entries:
            overlap = len(q_terms & e["terms"])
            if overlap:
                scored.append((overlap, e))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[:top_k]]

    def _save_to_json(self, path: str):
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.entries, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print("Save data.json error:", repr(e))