import os, re

class DueDateHelper:
    def __init__(self, base_dir: str = "INT101"):
        self.candidates = [
            "Assessment Due Dates.txt",
            "Due Dates.txt",
            "Assessments.txt",
        ]
        self.path = None
        for cand in self.candidates:
            p = os.path.join(base_dir, cand)
            if os.path.exists(p):
                self.path = p
                break
        self.assessments = self._load()

    def _load(self):
        data = {}
        if not self.path: return data
        try:
            with open(self.path, "r", encoding="utf-8", errors="ignore") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
        except Exception:
            return data
        for ln in lines:
            m = re.search(r"assessment\s*(\d+)\s*due\s*(.+)", ln, re.IGNORECASE)
            if not m:
                continue
            idx, info = m.group(1), m.group(2).strip()
            info = re.sub(r"\s+", " ", info)
            data[idx] = info
        return data

    def lookup(self, query: str):
        if not query: return None
        m = re.search(r"assessment\s+(\d+)", query.lower())
        if not m: return None
        idx = m.group(1)
        if idx in self.assessments:
            return f"Assessment {idx} is due {self.assessments[idx]}."
        return None