"""
QBF Intelligence Platform — QBF Routes
POST /api/qbf/parse
POST /api/qbf/validate
POST /api/qbf/analyze
POST /api/qbf/generate
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', '..', '..'))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models import User
from app.schemas import (
    QDIMACSParseRequest, QBFValidateRequest, QBFAnalyzeRequest,
    QBFGenerateRequest, QBFGenerateResponse, ParseValidateResponse, QBFFeaturesOut
)
from qbf_engine.parser import QDIMACSParser, QDIMACSParseError
from qbf_engine.validator import QBFValidator
from qbf_engine.feature_extractor import QBFFeatureExtractor
from qbf_engine.input_converter import (
    auto_convert, NaturalLanguageConverter, NumericalConverter, StructuredQBFConverter
)
from app.models import InputType

router = APIRouter(prefix="/api/qbf", tags=["qbf"])

parser = QDIMACSParser()
validator = QBFValidator()
extractor = QBFFeatureExtractor()
nl_converter = NaturalLanguageConverter()
num_converter = NumericalConverter()
struct_converter = StructuredQBFConverter()


def _ensure_qdimacs(raw: str) -> str:
    raw_s = (raw or "").strip()
    if ("\np cnf" in raw_s or raw_s.startswith("p cnf")) and (" 0" in raw_s):
        return raw_s if raw_s.endswith("\n") else raw_s + "\n"
    conv = auto_convert(raw_s)
    if not conv.success:
        raise HTTPException(status_code=422, detail=conv.error)
    return conv.qdimacs


@router.post("/parse")
def parse_qdimacs(body: QDIMACSParseRequest, current_user: User = Depends(get_current_user)):
    try:
        qdimacs_text = _ensure_qdimacs(body.qdimacs)
        formula = parser.parse(qdimacs_text)
        return {
            "success": True,
            "num_variables": formula.num_variables,
            "num_clauses": len(formula.clauses),
            "num_quantifier_blocks": formula.num_quantifier_blocks,
            "prefix_structure": [
                {"quantifier": b.quantifier, "variables": b.variables}
                for b in formula.prefix
            ],
            "comments": formula.comments,
        }
    except QDIMACSParseError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/validate", response_model=ParseValidateResponse)
def validate_qdimacs(body: QBFValidateRequest, current_user: User = Depends(get_current_user)):
    try:
        qdimacs_text = _ensure_qdimacs(body.qdimacs)
        formula = parser.parse(qdimacs_text)
    except (QDIMACSParseError, HTTPException) as e:
        detail = e.detail if isinstance(e, HTTPException) else str(e)
        return ParseValidateResponse(is_valid=False, errors=[detail])

    result = validator.validate(formula)
    return ParseValidateResponse(
        is_valid=result.is_valid,
        errors=result.errors,
        warnings=result.warnings,
        num_variables=formula.num_variables,
        num_clauses=len(formula.clauses),
        prefix_structure=[
            {"quantifier": b.quantifier, "count": len(b.variables)}
            for b in formula.prefix
        ],
    )


@router.post("/analyze")
def analyze_qdimacs(body: QBFAnalyzeRequest, current_user: User = Depends(get_current_user)):
    try:
        qdimacs_text = _ensure_qdimacs(body.qdimacs)
        formula = parser.parse(qdimacs_text)
    except QDIMACSParseError as e:
        raise HTTPException(status_code=422, detail=str(e))

    val = validator.validate(formula)
    features = extractor.extract(formula)
    return {
        "validation": {
            "is_valid": val.is_valid,
            "errors": val.errors,
            "warnings": val.warnings,
        },
        "features": features.to_dict(),
        "prefix_structure": features.prefix_structure,
    }


@router.post("/generate", response_model=QBFGenerateResponse)
def generate_qdimacs(body: QBFGenerateRequest, current_user: User = Depends(get_current_user)):
    if body.input_type == InputType.QDIMACS:
        # Validate and return as-is
        try:
            formula = parser.parse(body.raw_input)
            val = validator.validate(formula)
            if not val.is_valid:
                return QBFGenerateResponse(
                    success=False,
                    error=f"Invalid QDIMACS: {'; '.join(val.errors)}"
                )
            return QBFGenerateResponse(success=True, qdimacs=body.raw_input)
        except QDIMACSParseError as e:
            return QBFGenerateResponse(success=False, error=str(e))

    elif body.input_type == InputType.NATURAL_LANGUAGE:
        result = nl_converter.convert(body.raw_input)
        return QBFGenerateResponse(
            success=result.success,
            qdimacs=result.qdimacs,
            error=result.error,
            notes=result.notes,
        )

    elif body.input_type == InputType.NUMERICAL:
        result = num_converter.convert(body.raw_input)
        return QBFGenerateResponse(
            success=result.success,
            qdimacs=result.qdimacs,
            error=result.error,
            notes=result.notes,
        )

    elif body.input_type == InputType.STRUCTURED:
        result = struct_converter.convert(body.raw_input)
        return QBFGenerateResponse(
            success=result.success,
            qdimacs=result.qdimacs,
            error=result.error,
            notes=result.notes,
        )

    elif body.input_type == InputType.EXAMPLE:
        # Return a built-in example
        example_qdimacs = (
            "c Example: ∀x₁ ∃x₂ : (x₁ ∨ x₂) ∧ (¬x₁ ∨ ¬x₂)\n"
            "p cnf 2 2\n"
            "a 1 0\n"
            "e 2 0\n"
            "1 2 0\n"
            "-1 -2 0\n"
        )
        return QBFGenerateResponse(
            success=True,
            qdimacs=example_qdimacs,
            notes="Built-in example: ∀x₁ ∃x₂ : (x₁ ∨ x₂) ∧ (¬x₁ ∨ ¬x₂)"
        )

    return QBFGenerateResponse(success=False, error=f"Unknown input type: {body.input_type}")


@router.get("/instances")
def list_instances(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models import QBFInstance
    instances = db.query(QBFInstance).order_by(QBFInstance.created_at.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": inst.id,
            "qdimacs_hash": inst.qdimacs_hash,
            "qdimacs_text": inst.qdimacs_text,
            "num_variables": inst.num_variables,
            "num_clauses": inst.num_clauses,
            "is_valid": inst.is_valid,
            "source": inst.source,
            "created_at": inst.created_at,
        }
        for inst in instances
    ]
