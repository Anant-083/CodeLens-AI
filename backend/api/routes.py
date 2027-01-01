from pathlib import Path

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.database.db import AnalysisDatabase
from backend.services.ai_analyzer import AIAnalyzer
from backend.services.analysis_engine import AnalysisEngine
from backend.services.repository import RepositoryProcessor


# ==========================================
# API ROUTER
# ==========================================

router = APIRouter(
    prefix="/api",
    tags=["Analysis"],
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

    use_ai: bool = False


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
        # Step 1: Download GitHub repository
        project_path, temp_dir = processor.download(
            request.github_url
        )

        # Step 2: Run Ruff, Bandit, and scoring
        report = engine.analyze(str(project_path))

        # Step 3: Remove temporary server path
        report.pop("project_path", None)

        # Step 4: Convert absolute paths to relative paths
        for finding in report.get("findings", []):

            file_path = finding.get("file", "")

            try:
                finding["file"] = str(
                    Path(file_path).relative_to(project_path)
                )

            except ValueError:
                finding["file"] = Path(file_path).name

        # ==================================
        # STEP 5: OPTIONAL AI ANALYSIS
        # ==================================

        if request.use_ai:

            ai_analyzer = AIAnalyzer()

            report["ai_analysis"] = (
                ai_analyzer.explain_findings(
                    report.get("findings", [])
                )
            )

        else:
            report["ai_analysis"] = {
                "enabled": False,
                "message": "AI analysis not requested.",
                "explanation": None,
            }

        # ==================================
        # STEP 6: SAVE ANALYSIS TO SQLITE
        # ==================================

        database = AnalysisDatabase()

        analysis_id = database.save_analysis(
            request.github_url,
            report,
        )

        # ==================================
        # STEP 7: RETURN COMPLETE REPORT
        # ==================================

        return {
            "status": "success",
            "analysis_id": analysis_id,
            "repository_url": request.github_url,
            "report": report,
        }

    # ======================================
    # ERROR HANDLING
    # ======================================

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
    second_id: int,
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