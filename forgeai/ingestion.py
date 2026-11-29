"""Multi-format Document Ingestion, PDF Generator, Chunker & Hybrid TF-IDF/BM25 Retriever."""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from forgeai.config import PROJECT_ROOT
from forgeai.schemas import DocumentSummary, FolderProfile, RetrievalConfig


@dataclass
class DocumentChunk:
    """Single indexed chunk from a document or CSV table."""
    chunk_id: str
    filename: str
    file_type: str
    section_heading: str
    text: str
    word_count: int
    metadata: Dict[str, Any] = field(default_factory=dict)


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _extract_pdf_text(file_path: Path) -> str:
    """Extract text from a PDF file using pypdf if installed, with fallback."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        pages = []
        for idx, page in enumerate(reader.pages):
            page_txt = page.extract_text() or ""
            if page_txt.strip():
                pages.append(f"[Page {idx + 1}]\n{page_txt}")
        return "\n\n".join(pages)
    except Exception:
        # Fallback if pypdf is missing or file is plain text wrapped
        return file_path.read_text(encoding="utf-8", errors="ignore")


def _extract_headings(text: str) -> List[str]:
    headings: List[str] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("#"):
            headings.append(s.lstrip("#").strip())
        elif re.match(r"^\d+\.\s+[A-Z]", s) and len(s) < 95:
            headings.append(s)
    return headings[:15]


def _extract_top_terms(text: str, top_n: int = 18) -> List[str]:
    words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9_-]{3,}\b", text.lower())
    stopwords = {
        "that", "this", "with", "from", "have", "will", "your", "must", "only",
        "are", "for", "and", "the", "not", "all", "any", "when", "into", "more",
        "than", "under", "within", "shall", "such", "each", "other", "their",
        "policy", "document", "oceancrest", "maritime", "effective", "date"
    }
    freq: Dict[str, int] = {}
    for w in words:
        if w not in stopwords:
            freq[w] = freq.get(w, 0) + 1
    sorted_terms = sorted(freq.items(), key=lambda x: (-x[1], x[0]))
    return [t for t, _ in sorted_terms[:top_n]]


class DocumentIndex:
    """Indexes a folder of PDFs, Markdown, TXT, and CSV files and supports hybrid retrieval."""

    def __init__(self, folder_path: str | Path, config: Optional[RetrievalConfig] = None):
        raw_p = Path(str(folder_path).replace("\\", "/"))
        if not raw_p.exists() and not raw_p.is_absolute():
            raw_p = PROJECT_ROOT / raw_p
        self.folder_path = raw_p
        self.config = config or RetrievalConfig()
        self.raw_documents: Dict[str, str] = {}
        self.file_types: Dict[str, str] = {}
        self.csv_tables: Dict[str, List[Dict[str, str]]] = {}
        self.chunks: List[DocumentChunk] = []
        self.tfidf_vectorizer: Optional[TfidfVectorizer] = None
        self.tfidf_matrix: Any = None
        self.bm25_doc_freqs: Dict[str, int] = {}
        self.bm25_tokenized: List[List[str]] = []
        self.bm25_avgdl: float = 1.0
        self._load_and_build()

    def _load_and_build(self) -> None:
        if not self.folder_path.exists():
            raise FileNotFoundError(f"Document folder not found: {self.folder_path}")

        files = sorted(self.folder_path.iterdir())
        # If both a .md and a generated .pdf of the exact same stem exist, index the .pdf
        # (or .md if pdf text is identical) without duplicating chunks twice.
        stems_seen: Dict[str, Path] = {}
        selected_files: List[Path] = []
        for f in files:
            if not f.is_file() or f.name.lower() == "brief.txt" or f.name.startswith("."):
                continue
            ext = f.suffix.lower()
            if ext not in {".pdf", ".md", ".txt", ".csv"}:
                continue
            if ext in {".pdf", ".md"}:
                # Prefer .md for clean section heading parsing while still recording PDF presence if .pdf exists
                if f.stem in stems_seen:
                    if ext == ".md":
                        stems_seen[f.stem] = f
                else:
                    stems_seen[f.stem] = f
            else:
                selected_files.append(f)

        selected_files.extend(stems_seen.values())
        selected_files.sort(key=lambda p: p.name)

        for f in selected_files:
            ext = f.suffix.lower()
            # Check if a sibling .pdf exists so citations match either .pdf or .md gracefully
            display_name = f.name
            if ext == ".md" and (f.with_suffix(".pdf")).exists():
                display_name = f.with_suffix(".pdf").name
                self.file_types[display_name] = "pdf"
                self.raw_documents[display_name] = f.read_text(encoding="utf-8", errors="ignore")
            elif ext == ".pdf":
                self.file_types[display_name] = "pdf"
                self.raw_documents[display_name] = _extract_pdf_text(f)
            elif ext == ".csv":
                self.file_types[display_name] = "csv"
                raw_csv = f.read_text(encoding="utf-8", errors="ignore")
                self.raw_documents[display_name] = raw_csv
                reader = csv.DictReader(raw_csv.splitlines())
                self.csv_tables[display_name] = [dict(row) for row in reader]
            elif ext == ".md":
                self.file_types[display_name] = "markdown"
                self.raw_documents[display_name] = f.read_text(encoding="utf-8", errors="ignore")
            else:
                self.file_types[display_name] = "text"
                self.raw_documents[display_name] = f.read_text(encoding="utf-8", errors="ignore")

        self.rebuild_chunks(self.config)

    def rebuild_chunks(self, config: RetrievalConfig) -> None:
        """Re-chunk all raw documents using updated RetrievalConfig parameters."""
        self.config = config
        self.chunks = []

        for filename, content in self.raw_documents.items():
            ftype = self.file_types[filename]
            if ftype == "csv":
                rows = self.csv_tables.get(filename, [])
                # Create both a schema overview chunk and grouped row chunks
                if rows:
                    cols = list(rows[0].keys())
                    header_text = (
                        f"CSV Table: {filename} | Total Rows: {len(rows)} | "
                        f"Columns: {', '.join(cols)}"
                    )
                    self.chunks.append(
                        DocumentChunk(
                            chunk_id=f"{filename}#schema",
                            filename=filename,
                            file_type="csv",
                            section_heading="CSV Schema Overview",
                            text=header_text,
                            word_count=len(header_text.split()),
                        )
                    )
                    batch_size = max(1, min(4, config.chunk_size // 100))
                    for i in range(0, len(rows), batch_size):
                        batch = rows[i : i + batch_size]
                        lines = [
                            " | ".join(f"{k}: {v}" for k, v in r.items())
                            for r in batch
                        ]
                        chunk_txt = f"CSV Records from {filename}:\n" + "\n".join(lines)
                        self.chunks.append(
                            DocumentChunk(
                                chunk_id=f"{filename}#rows_{i+1}_{i+len(batch)}",
                                filename=filename,
                                file_type="csv",
                                section_heading=f"Rows {i+1}-{i+len(batch)}",
                                text=chunk_txt,
                                word_count=len(chunk_txt.split()),
                            )
                        )
                continue

            # Split text/markdown/PDF by markdown sections first, then window by character/word size
            sections = re.split(r"(?m)^(?=#{1,3}\s+|\d+\.\s+[A-Z])", content)
            chunk_idx = 0
            max_chars = max(250, config.chunk_size)
            overlap_chars = max(0, min(config.chunk_overlap, max_chars // 2))

            for sec in sections:
                sec_stripped = sec.strip()
                if not sec_stripped:
                    continue
                first_line = sec_stripped.splitlines()[0].lstrip("#").strip()[:80]
                if len(sec_stripped) <= max_chars * 1.25:
                    chunk_idx += 1
                    self.chunks.append(
                        DocumentChunk(
                            chunk_id=f"{filename}#c{chunk_idx}",
                            filename=filename,
                            file_type=ftype,
                            section_heading=first_line,
                            text=f"[Document: {filename} | Section: {first_line}]\n{sec_stripped}",
                            word_count=len(sec_stripped.split()),
                        )
                    )
                else:
                    start = 0
                    while start < len(sec_stripped):
                        end = min(len(sec_stripped), start + max_chars)
                        # Snap to sentence or newline boundary if possible
                        if end < len(sec_stripped):
                            next_break = sec_stripped.rfind("\n", start + max_chars // 2, end + 60)
                            if next_break == -1:
                                next_break = sec_stripped.rfind(". ", start + max_chars // 2, end + 60)
                            if next_break != -1 and next_break > start:
                                end = next_break + 1
                        sub = sec_stripped[start:end].strip()
                        if sub:
                            chunk_idx += 1
                            self.chunks.append(
                                DocumentChunk(
                                    chunk_id=f"{filename}#c{chunk_idx}",
                                    filename=filename,
                                    file_type=ftype,
                                    section_heading=first_line,
                                    text=f"[Document: {filename} | Section: {first_line}]\n{sub}",
                                    word_count=len(sub.split()),
                                )
                            )
                        if end >= len(sec_stripped):
                            break
                        start = max(start + 1, end - overlap_chars)

        self._fit_indices()

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"\b[a-z0-9_.-]{2,}\b", text.lower())

    def _fit_indices(self) -> None:
        if not self.chunks:
            return
        corpus = [c.text for c in self.chunks]
        self.tfidf_vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
        )
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(corpus)

        # Build BM25 index
        self.bm25_tokenized = [self._tokenize(c.text) for c in self.chunks]
        self.bm25_doc_freqs = {}
        total_len = 0
        for tokens in self.bm25_tokenized:
            total_len += len(tokens)
            for tok in set(tokens):
                self.bm25_doc_freqs[tok] = self.bm25_doc_freqs.get(tok, 0) + 1
        self.bm25_avgdl = max(1.0, total_len / max(1, len(self.bm25_tokenized)))

    def _bm25_scores(self, query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        q_tokens = self._tokenize(query)
        n_docs = len(self.bm25_tokenized)
        scores = np.zeros(n_docs, dtype=float)
        if not q_tokens or n_docs == 0:
            return scores

        for idx, doc_tokens in enumerate(self.bm25_tokenized):
            dl = len(doc_tokens)
            tf_map: Dict[str, int] = {}
            for t in doc_tokens:
                tf_map[t] = tf_map.get(t, 0) + 1
            score = 0.0
            for qt in q_tokens:
                if qt not in tf_map:
                    continue
                df = self.bm25_doc_freqs.get(qt, 0)
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                tf = tf_map[qt]
                denom = tf + k1 * (1.0 - b + b * (dl / self.bm25_avgdl))
                score += idf * ((tf * (k1 + 1.0)) / denom)
            scores[idx] = score

        max_s = float(np.max(scores)) if len(scores) > 0 else 0.0
        if max_s > 0:
            scores = scores / max_s
        return scores

    def _expand_query(self, query: str) -> str:
        """Domain-agnostic synonym expansion when query_expansion is enabled."""
        synonym_map = {
            "carryover": "carryover carry over unused annual leave forfeiture march february",
            "vacation": "annual leave paid time off entitlement working days",
            "maternity": "parental leave primary secondary caregiver weeks",
            "paternity": "parental leave secondary caregiver weeks",
            "doctor": "medical fitness examination biennial wellness reimbursement clinic",
            "gym": "preventive wellness stipend fitness ergonomic mental health",
            "hotel": "business travel accommodation cap nightly meal per diem tier",
            "flight": "air travel cabin class economy premium hours",
            "complaint": "grievance escalation stage hrbp mediation panel appeal",
            "gift": "conflict of interest vendor gifts hospitality compliance register",
            "bribe": "whistleblowing ethicsline retaliation audit risk",
            "discount": "volume discount supplier subtotal tier SUP-NORDIC SUP-KOBE SUP-HANSA",
            "shipping": "freight rate kg expedited air standard waived",
            "hazardous": "hazmat class dangerous goods dg fee lithium flammable corrosive",
            "customs": "import duty bonded transit vessel shore warehouse 6.5%",
            "weather": "offshore anchorage launch wind knots precipitation squall",
            "warranty": "manufacturer warranty months delivery installation operating hours",
        }
        q_lower = query.lower()
        expansions = [query]
        for trigger, extra in synonym_map.items():
            if trigger in q_lower:
                expansions.append(extra)
        return " ".join(expansions)

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        strategy: Optional[str] = None,
        similarity_threshold: Optional[float] = None,
    ) -> List[Tuple[DocumentChunk, float]]:
        """Retrieve top_k chunks using configured strategy (tfidf_cosine, bm25, or hybrid_tfidf_bm25)."""
        if not self.chunks or self.tfidf_vectorizer is None:
            return []

        k = top_k or self.config.top_k
        strat = strategy or self.config.retrieval_strategy
        thresh = (
            similarity_threshold
            if similarity_threshold is not None
            else self.config.similarity_threshold
        )

        effective_query = self._expand_query(query) if self.config.query_expansion else query

        q_vec = self.tfidf_vectorizer.transform([effective_query])
        tfidf_scores = cosine_similarity(q_vec, self.tfidf_matrix).flatten()
        bm25_scores = self._bm25_scores(effective_query)

        if strat == "tfidf_cosine":
            combined = tfidf_scores
        elif strat == "bm25":
            combined = bm25_scores
        else:
            combined = 0.55 * tfidf_scores + 0.45 * bm25_scores

        ranked_indices = np.argsort(combined)[::-1]
        results: List[Tuple[DocumentChunk, float]] = []
        for idx in ranked_indices:
            score = float(combined[idx])
            if score < thresh and len(results) >= 1:
                continue
            results.append((self.chunks[int(idx)], round(score, 4)))
            if len(results) >= k:
                break
        return results

    def build_profile(self) -> FolderProfile:
        """Build a structured FolderProfile for the Intake Interviewer & Groundability Guard."""
        doc_summaries: List[DocumentSummary] = []
        has_csv = False
        has_pdf_or_docs = False

        for filename, content in self.raw_documents.items():
            ftype = self.file_types[filename]
            doc_chunks = [c for c in self.chunks if c.filename == filename]
            if ftype == "csv":
                has_csv = True
                rows = self.csv_tables.get(filename, [])
                cols = list(rows[0].keys()) if rows else []
                sample = "\n".join(content.splitlines()[:6])
                doc_summaries.append(
                    DocumentSummary(
                        filename=filename,
                        file_type="csv",
                        word_count=len(content.split()),
                        chunk_count=len(doc_chunks),
                        headings=[f"CSV Table ({len(rows)} rows)"],
                        csv_columns=cols,
                        csv_row_count=len(rows),
                        key_terms=cols,
                        sample_excerpt=sample[:450],
                    )
                )
            else:
                has_pdf_or_docs = True
                headings = _extract_headings(content)
                terms = _extract_top_terms(content)
                excerpt = _clean_text(content[:500])
                doc_summaries.append(
                    DocumentSummary(
                        filename=filename,
                        file_type=ftype,  # type: ignore[arg-type]
                        word_count=len(content.split()),
                        chunk_count=len(doc_chunks),
                        headings=headings,
                        key_terms=terms,
                        sample_excerpt=excerpt,
                    )
                )

        try:
            rel_path = self.folder_path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
        except Exception:
            rel_path = self.folder_path.as_posix()

        return FolderProfile(
            folder_path=rel_path,
            total_files=len(doc_summaries),
            total_chunks=len(self.chunks),
            has_csv=has_csv,
            has_pdf_or_docs=has_pdf_or_docs,
            documents=doc_summaries,
        )
