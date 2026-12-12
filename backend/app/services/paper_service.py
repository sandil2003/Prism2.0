import asyncio
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Sequence, Tuple
import httpx

from app.core.logging import logger
from app.core.security import compute_sha256, validate_pdf_file
from app.database.models.models import AnalysisJob, Citation, Paper
from app.repositories.bank_repository import IBankRepository
from app.repositories.citation_repository import ICitationRepository
from app.repositories.job_repository import IJobRepository
from app.repositories.paper_repository import IPaperRepository
from app.schemas.schemas import (
    CitationResponse,
    PaperMetadataUpdate,
    PaperResponse,
    PaperSectionResponse,
)
from app.services.document_parser.pdf_parser import IDocumentParser, build_document_parser
from app.services.storage.file_storage_service import IFileStorageService


class DuplicatePaperError(Exception):
    """Raised when an uploaded/imported PDF matches an existing paper SHA-256 for the user."""

    def __init__(self, existing_paper: Paper) -> None:
        super().__init__(f"Duplicate paper detected: {existing_paper.title}")
        self.existing_paper = existing_paper


class PaperNotFoundError(Exception):
    """Raised when a requested paper or folder is missing or belongs to another tenant."""


class IPaperService(ABC):
    """Abstract interface for paper lifecycle management and business operations."""

    @abstractmethod
    async def upload_paper(
        self,
        filename: str,
        content_type: str,
        file_bytes: bytes,
        user_id: Optional[str] = None,
        folder_id: Optional[str] = None,
        source_type: str = "UPLOAD",
        source_url: Optional[str] = None,
        metadata_override: Optional[dict] = None,
    ) -> AnalysisJob:
        pass

    @abstractmethod
    async def confirm_presigned_upload(
        self,
        object_key: str,
        filename: str,
        user_id: str,
        folder_id: Optional[str] = None,
    ) -> AnalysisJob:
        pass

    @abstractmethod
    async def import_paper(self, source: str, user_id: str, folder_id: Optional[str] = None) -> AnalysisJob:
        pass

    @abstractmethod
    async def list_papers(self, user_id: Optional[str] = None) -> List[PaperResponse]:
        pass

    @abstractmethod
    async def get_paper(self, paper_id: str, user_id: Optional[str] = None) -> Optional[PaperResponse]:
        pass

    @abstractmethod
    async def move_paper(self, paper_id: str, user_id: str, folder_id: Optional[str]) -> PaperResponse:
        pass

    @abstractmethod
    async def update_metadata(self, paper_id: str, user_id: str, data: PaperMetadataUpdate) -> PaperResponse:
        pass

    @abstractmethod
    async def delete_paper(self, paper_id: str, user_id: str) -> bool:
        pass

    @abstractmethod
    async def get_paper_sections(self, paper_id: str, user_id: str) -> List[PaperSectionResponse]:
        pass

    @abstractmethod
    async def get_paper_citations(self, paper_id: str, user_id: Optional[str] = None) -> List[CitationResponse]:
        pass

    @abstractmethod
    async def reextract_paper_citations(self, paper_id: str, user_id: str) -> List[CitationResponse]:
        pass


class PaperService(IPaperService):
    """Concrete implementation of IPaperService enforcing tenant isolation, dedup, and manual Bank placement."""

    def __init__(
        self,
        paper_repo: IPaperRepository,
        job_repo: IJobRepository,
        citation_repo: ICitationRepository,
        storage_service: IFileStorageService,
        bank_repo: Optional[IBankRepository] = None,
        document_parser: Optional[IDocumentParser] = None,
    ) -> None:
        self._paper_repo = paper_repo
        self._job_repo = job_repo
        self._citation_repo = citation_repo
        self._storage_service = storage_service
        self._bank_repo = bank_repo
        self._document_parser = document_parser

    @staticmethod
    def _to_response(paper: Paper, latest_job: Optional[AnalysisJob]) -> PaperResponse:
        return PaperResponse(
            id=paper.id,
            title=paper.title,
            authors=paper.authors or [],
            abstract=paper.abstract,
            file_size_bytes=paper.file_size_bytes,
            page_count=paper.page_count,
            publication_year=paper.publication_year,
            doi=paper.doi,
            venue=paper.venue,
            folder_id=paper.folder_id,
            source_type=paper.source_type or "UPLOAD",
            ocr_applied=bool(paper.ocr_applied),
            status=latest_job.status if latest_job else "COMPLETED",
            progress_percentage=latest_job.progress_percentage if latest_job else 100.0,
            created_at=paper.created_at or datetime.utcnow(),
        )

    async def _validate_manual_folder(self, user_id: Optional[str], folder_id: Optional[str]) -> None:
        """Verify user-owned folder exists without ever auto-creating folders (US-5)."""
        if folder_id is None or user_id is None or self._bank_repo is None:
            return
        folder = await self._bank_repo.get_user_folder(user_id, folder_id)
        if not folder:
            raise ValueError("Selected Paper Bank folder does not exist.")
        if folder.folder_type != "YEAR":
            raise ValueError("Papers can only be placed inside a Year subfolder or left Unfiled.")

    async def _persist_paper_and_job(
        self,
        clean_filename: str,
        file_path: str,
        content_hash: str,
        file_size_bytes: int,
        user_id: Optional[str],
        folder_id: Optional[str],
        source_type: str,
        source_url: Optional[str],
        metadata_override: Optional[dict] = None,
    ) -> AnalysisJob:
        meta = metadata_override or {}
        paper_title = meta.get("title") or clean_filename.replace(".pdf", "").replace("_", " ").title()
        paper = Paper(
            user_id=user_id,
            folder_id=folder_id,
            title=paper_title,
            authors=meta.get("authors") or [],
            abstract=meta.get("abstract") or "",
            file_path=file_path,
            content_sha256=content_hash,
            file_size_bytes=file_size_bytes,
            page_count=1,
            publication_year=meta.get("publication_year"),
            doi=meta.get("doi"),
            venue=meta.get("venue"),
            source_type=source_type,
            source_url=source_url,
        )
        await self._paper_repo.add(paper)

        job = AnalysisJob(
            paper_id=paper.id,
            status="UPLOADING",
            current_step="Uploaded PDF file",
            progress_percentage=5.0,
        )
        await self._job_repo.add(job)
        logger.info(f"Initialized Paper ID {paper.id} (Job {job.id})")
        return job

    async def upload_paper(
        self,
        filename: str,
        content_type: str,
        file_bytes: bytes,
        user_id: Optional[str] = None,
        folder_id: Optional[str] = None,
        source_type: str = "UPLOAD",
        source_url: Optional[str] = None,
        metadata_override: Optional[dict] = None,
    ) -> AnalysisJob:
        if not validate_pdf_file(content_type, file_bytes):
            raise ValueError("Invalid file format or size exceeds 50MB limit. PDF files only.")

        await self._validate_manual_folder(user_id, folder_id)

        content_hash = compute_sha256(file_bytes)
        if user_id is not None:
            existing = await self._paper_repo.get_by_sha256(user_id, content_hash)
            if existing:
                raise DuplicatePaperError(existing)

        clean_filename = filename or "paper.pdf"
        _, file_path = await self._storage_service.save_file(clean_filename, file_bytes)
        return await self._persist_paper_and_job(
            clean_filename=clean_filename,
            file_path=file_path,
            content_hash=content_hash,
            file_size_bytes=len(file_bytes),
            user_id=user_id,
            folder_id=folder_id,
            source_type=source_type,
            source_url=source_url,
            metadata_override=metadata_override,
        )

    async def confirm_presigned_upload(
        self,
        object_key: str,
        filename: str,
        user_id: str,
        folder_id: Optional[str] = None,
    ) -> AnalysisJob:
        """Verify tenant-scoped object in S3/Backblaze B2, check %PDF- & SHA-256 dedup, and enqueue job."""
        expected_prefix = f"uploads/{user_id}/"
        if not object_key.startswith(expected_prefix) or ".." in object_key:
            raise ValueError("Invalid upload object key for current user.")

        await self._validate_manual_folder(user_id, folder_id)
        file_bytes = await self._storage_service.read_file(object_key)
        if not validate_pdf_file("application/pdf", file_bytes):
            await self._storage_service.delete_file(object_key)
            raise ValueError("Uploaded object is not a valid PDF or exceeds 50MB limit.")

        content_hash = compute_sha256(file_bytes)
        existing = await self._paper_repo.get_by_sha256(user_id, content_hash)
        if existing:
            await self._storage_service.delete_file(object_key)
            raise DuplicatePaperError(existing)

        to_uri = getattr(self._storage_service, "to_uri", None)
        stored_path = to_uri(object_key) if callable(to_uri) else object_key
        return await self._persist_paper_and_job(
            clean_filename=filename or "paper.pdf",
            file_path=stored_path,
            content_hash=content_hash,
            file_size_bytes=len(file_bytes),
            user_id=user_id,
            folder_id=folder_id,
            source_type="UPLOAD",
            source_url=None,
        )

    async def import_paper(self, source: str, user_id: str, folder_id: Optional[str] = None) -> AnalysisJob:
        """Import an open-access PDF via arXiv ID/URL or DOI string/URL."""
        clean = source.strip()
        arxiv_match = re.search(r"(\d{4}\.\d{4,5}(?:v\d+)?)", clean)
        if "arxiv.org" in clean.lower() or arxiv_match:
            arxiv_id = arxiv_match.group(1) if arxiv_match else clean
            return await self._import_from_arxiv(arxiv_id, user_id, folder_id)

        doi = clean.replace("https://doi.org/", "").replace("http://doi.org/", "").strip()
        return await self._import_from_doi(doi, user_id, folder_id)

    async def _import_from_arxiv(self, arxiv_id: str, user_id: str, folder_id: Optional[str]) -> AnalysisJob:
        meta = {"title": f"arXiv:{arxiv_id}", "authors": [], "abstract": ""}
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            try:
                api_resp = await client.get(f"https://export.arxiv.org/api/query?id_list={arxiv_id}")
                if api_resp.status_code == 200:
                    root = ET.fromstring(api_resp.text)
                    ns = {"atom": "http://www.w3.org/2005/Atom"}
                    entry = root.find("atom:entry", ns)
                    if entry is not None:
                        title_el = entry.find("atom:title", ns)
                        sum_el = entry.find("atom:summary", ns)
                        pub_el = entry.find("atom:published", ns)
                        if title_el is not None and title_el.text:
                            meta["title"] = " ".join(title_el.text.split())
                        if sum_el is not None and sum_el.text:
                            meta["abstract"] = " ".join(sum_el.text.split())
                        if pub_el is not None and pub_el.text:
                            meta["publication_year"] = int(pub_el.text[:4])
                        meta["authors"] = [
                            a.find("atom:name", ns).text.strip()
                            for a in entry.findall("atom:author", ns)
                            if a.find("atom:name", ns) is not None and a.find("atom:name", ns).text
                        ]
            except Exception as exc:
                logger.warning(f"arXiv metadata lookup failed for {arxiv_id}: {exc}")

            pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
            pdf_resp = await client.get(pdf_url)
            if pdf_resp.status_code != 200 or not pdf_resp.content.startswith(b"%PDF"):
                raise ValueError("Unable to download open-access PDF from arXiv. Please upload the PDF manually.")

        return await self.upload_paper(
            filename=f"{arxiv_id}.pdf",
            content_type="application/pdf",
            file_bytes=pdf_resp.content,
            user_id=user_id,
            folder_id=folder_id,
            source_type="ARXIV",
            source_url=pdf_url,
            metadata_override=meta,
        )

    async def _import_from_doi(self, doi: str, user_id: str, folder_id: Optional[str]) -> AnalysisJob:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            cr_resp = await client.get(f"https://api.crossref.org/works/{doi}")
            if cr_resp.status_code != 200:
                raise ValueError(f"Could not resolve DOI '{doi}'. Please upload the PDF manually.")
            msg = cr_resp.json().get("message", {})
            pdf_links = [
                lnk.get("URL")
                for lnk in msg.get("link", [])
                if "pdf" in str(lnk.get("content-type", "")).lower() and lnk.get("URL")
            ]
            if not pdf_links:
                raise ValueError("DOI resolved, but no open-access PDF link is available. Please upload the PDF manually.")

            pdf_resp = await client.get(pdf_links[0])
            if pdf_resp.status_code != 200 or not pdf_resp.content.startswith(b"%PDF"):
                raise ValueError("Target publisher PDF could not be fetched (paywalled or protected). Please upload manually.")

            titles = msg.get("title") or [doi]
            authors = [
                f"{a.get('given', '')} {a.get('family', '')}".strip()
                for a in msg.get("author", [])
            ]
            year = None
            date_parts = (msg.get("published-print") or msg.get("published-online") or {}).get("date-parts", [[]])
            if date_parts and date_parts[0]:
                year = int(date_parts[0][0])

            meta = {
                "title": titles[0],
                "authors": [a for a in authors if a],
                "doi": doi,
                "publication_year": year,
                "venue": (msg.get("container-title") or [None])[0],
            }
            return await self.upload_paper(
                filename=f"{doi.replace('/', '_')}.pdf",
                content_type="application/pdf",
                file_bytes=pdf_resp.content,
                user_id=user_id,
                folder_id=folder_id,
                source_type="DOI",
                source_url=pdf_links[0],
                metadata_override=meta,
            )

    async def list_papers(self, user_id: Optional[str] = None) -> List[PaperResponse]:
        items = await self._paper_repo.list_papers_with_latest_jobs(user_id=user_id)
        return [self._to_response(paper, job) for paper, job in items]

    async def get_paper(self, paper_id: str, user_id: Optional[str] = None) -> Optional[PaperResponse]:
        result = await self._paper_repo.get_paper_with_latest_job(paper_id, user_id=user_id)
        if not result:
            return None
        return self._to_response(*result)

    async def move_paper(self, paper_id: str, user_id: str, folder_id: Optional[str]) -> PaperResponse:
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            raise PaperNotFoundError("Paper not found.")
        await self._validate_manual_folder(user_id, folder_id)
        paper.folder_id = folder_id
        await self._paper_repo.update(paper)
        result = await self._paper_repo.get_paper_with_latest_job(paper_id, user_id=user_id)
        return self._to_response(*result)  # type: ignore

    async def update_metadata(self, paper_id: str, user_id: str, data: PaperMetadataUpdate) -> PaperResponse:
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            raise PaperNotFoundError("Paper not found.")
        for field in ("title", "authors", "abstract", "publication_year", "doi", "venue"):
            val = getattr(data, field)
            if val is not None:
                setattr(paper, field, val)
        await self._paper_repo.update(paper)
        result = await self._paper_repo.get_paper_with_latest_job(paper_id, user_id=user_id)
        return self._to_response(*result)  # type: ignore

    async def delete_paper(self, paper_id: str, user_id: str) -> bool:
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            return False
        if paper.file_path:
            await self._storage_service.delete_file(paper.file_path)
        return await self._paper_repo.delete(paper.id)

    async def get_paper_sections(self, paper_id: str, user_id: str) -> List[PaperSectionResponse]:
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            raise PaperNotFoundError("Paper not found.")
        sections = await self._paper_repo.get_sections_by_paper_id(paper_id)
        return [
            PaperSectionResponse(
                id=s.id,
                section_number=s.section_number,
                title=s.title,
                level=s.level,
                order_index=s.order_index,
                start_page=s.start_page,
                end_page=s.end_page,
                raw_content=s.raw_content,
            )
            for s in sections
        ]

    @staticmethod
    def _citation_sort_key(item: Tuple[int, Citation]) -> Tuple[int, int, str]:
        idx, cit = item
        key = (cit.citation_key or "").strip().strip("[]()")
        if key.isdigit():
            return (0, int(key), "")
        return (1, idx, (cit.citation_key or cit.title or "").lower())

    @classmethod
    def _sort_citations(cls, citations: Sequence[Citation]) -> List[Citation]:
        return [cit for _, cit in sorted(enumerate(citations), key=cls._citation_sort_key)]

    @staticmethod
    def _citation_to_response(c: Citation) -> CitationResponse:
        return CitationResponse(
            id=c.id,
            paper_id=c.paper_id,
            citation_key=c.citation_key,
            title=c.title,
            authors=c.authors or [],
            year=c.year,
            venue=c.venue,
            doi=c.doi,
            url=c.url,
            raw_reference=c.raw_reference,
            citation_context=c.citation_context,
        )

    async def get_paper_citations(self, paper_id: str, user_id: Optional[str] = None) -> List[CitationResponse]:
        if user_id is not None:
            paper = await self._paper_repo.get_user_paper(paper_id, user_id)
            if not paper:
                raise PaperNotFoundError("Paper not found.")
        citations = self._sort_citations(await self._citation_repo.get_by_paper_id(paper_id))
        return [self._citation_to_response(c) for c in citations]

    async def reextract_paper_citations(self, paper_id: str, user_id: str) -> List[CitationResponse]:
        """Re-run deterministic Docling citation extraction (zero LLM) on a stored PDF and refresh DB rows."""
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            raise PaperNotFoundError("Paper not found.")

        parser = self._document_parser or build_document_parser()
        if paper.file_path.startswith("s3://") or not os.path.exists(paper.file_path):
            pdf_bytes = await self._storage_service.read_file(paper.file_path)
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_pdf = os.path.join(tmp_dir, "input.pdf")
                with open(tmp_pdf, "wb") as f:
                    f.write(pdf_bytes)
                doc = await asyncio.to_thread(parser.parse, tmp_pdf)
        else:
            doc = await asyncio.to_thread(parser.parse, paper.file_path)

        await self._citation_repo.delete_by_paper_id(paper_id)
        new_rows = [
            Citation(
                paper_id=paper_id,
                citation_key=cit.get("citation_key"),
                title=cit.get("title", "Cited Reference"),
                authors=cit.get("authors") or [],
                year=cit.get("year"),
                venue=cit.get("venue"),
                doi=cit.get("doi"),
                url=cit.get("url"),
                citation_context=cit.get("citation_context"),
                raw_reference=cit.get("raw_reference", ""),
            )
            for cit in doc.citations
        ]
        if new_rows:
            await self._citation_repo.add_batch(new_rows)

        sorted_rows = self._sort_citations(new_rows)
        logger.info(f"Re-extracted {len(sorted_rows)} citations for Paper {paper_id} via Docling.")
        return [self._citation_to_response(c) for c in sorted_rows]
