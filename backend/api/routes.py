import httpx

from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.database.db import AnalysisDatabase
from backend.services.repository import RepositoryProcessor
from backend.services.analysis_engine import AnalysisEngine


# Initialize API Router
router = APIRouter(
    prefix="/api",
    tags=["Analysis"]
)


# ==========================================
# REQUEST MODEL
# ==========================================

class RepositoryRequest(BaseModel):
    github_url: str = Field(
        ...,
        min_length=20,
        max_length=300,
        description="Public GitHub repository URL",
    )


# ==========================================
# HEALTH CHECK
# ==========================================

@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CodeLens-AI",
    }


# ==========================================
# ANALYZE GITHUB REPOSITORY
# ==========================================

@router.post("/analyze")
def analyze_repository(request: RepositoryRequest):

    processor = RepositoryProcessor()
    engine = AnalysisEngine()

    temp_dir = None

    try:
        # Download repository
        project_path, temp_dir = processor.download(
            request.github_url
        )

        # Run Ruff + Bandit + Scoring
        report = engine.analyze(str(project_path))

        # Remove temporary server path
        report.pop("project_path", None)

        # Convert absolute file paths to relative paths
        for finding in report.get("findings", []):

            file_path = finding.get("file", "")

            try:
                finding["file"] = str(
                    Path(file_path).relative_to(project_path)
                )

            except ValueError:
                finding["file"] = Path(file_path).name

        # ==================================
        # SAVE ANALYSIS TO SQLITE
        # ==================================

        database = AnalysisDatabase()

        analysis_id = database.save_analysis(
            request.github_url,
            report,
        )

        # Return complete analysis
        return {
            "status": "success",
            "analysis_id": analysis_id,
            "repository_url": request.github_url,
            "report": report,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except httpx.HTTPStatusError as exc:

        status = exc.response.status_code

        if status == 404:
            message = "Repository not found."

        elif status == 403:
            message = "GitHub API access denied or rate limited."

        else:
            message = "GitHub request failed."

        raise HTTPException(
            status_code=502,
            detail=message,
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Repository analysis failed.",
        ) from exc

    finally:
        if temp_dir is not None:
            temp_dir.cleanup()


# ==========================================
# GET ANALYSIS HISTORY
# ==========================================

@router.get("/history")
def get_history(repository_url: str | None = None):

    database = AnalysisDatabase()

    return {
        "history": database.get_history(
            repository_url
        )
    }


# ==========================================
# GET SINGLE ANALYSIS
# ==========================================

@router.get("/history/{analysis_id}")
def get_analysis_details(analysis_id: int):

    database = AnalysisDatabase()

    analysis = database.get_analysis(
        analysis_id
    )

    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found.",
        )

    return analysis


# ==========================================
# COMPARE TWO ANALYSES
# ==========================================

@router.get("/compare/{first_id}/{second_id}")
def compare_analyses(
    first_id: int,
    second_id: int
):

    database = AnalysisDatabase()

    try:
        comparison = database.compare_analyses(
            first_id,
            second_id,
        )

        return {
            "status": "success",
            "comparison": comparison,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc