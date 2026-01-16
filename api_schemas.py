"""
API Request/Response Schemas for Motor Design SaaS
Version: 1.0
Date: 2026-01-16

All Pydantic models for API endpoints (input validation and response formatting).
These are separate from the Project schema - they represent API contracts.
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, validator
from datetime import datetime

# Import project schemas
from schemas import (
    Project, RatedSpec, CircuitModeInputs, DesignModeInputs,
    RatedResults, Curves, Warning, ModeType, ValidationLimits,
    TorqueSpeedCurve, CurrentSpeedCurve, EfficiencyLoadCurve, PowerFactorLoadCurve
)


# ============================================================================
# COMMON API MODELS
# ============================================================================

class APIError(BaseModel):
    """Standard error response"""
    error: str
    message: str
    details: Optional[dict] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        schema_extra = {
            "example": {
                "error": "VALIDATION_ERROR",
                "message": "Invalid circuit parameters",
                "details": {
                    "field": "xm_ohm",
                    "issue": "Magnetizing reactance too low"
                },
                "timestamp": "2026-01-16T10:30:00Z"
            }
        }


class PaginationParams(BaseModel):
    """Standard pagination parameters"""
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel):
    """Standard paginated response wrapper"""
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[dict]


# ============================================================================
# SOLVE ENDPOINT (/v1/solve)
# ============================================================================

class SolveRequest(BaseModel):
    """
    Request to solve motor design (rated point).
    Can be used for both Circuit Mode and Design Mode.
    """
    mode: ModeType
    rated: RatedSpec
    circuit_inputs: Optional[CircuitModeInputs] = None
    design_inputs: Optional[DesignModeInputs] = None
    validation_limits: Optional[ValidationLimits] = Field(
        default_factory=ValidationLimits,
        description="Custom validation limits (optional)"
    )
    
    # Computational options
    compute_starting_performance: bool = Field(
        default=True,
        description="Compute starting current and torque"
    )
    compute_pullout_torque: bool = Field(
        default=True,
        description="Compute pull-out torque"
    )
    
    @validator('circuit_inputs', 'design_inputs', always=True)
    def validate_inputs(cls, v, values):
        """Ensure correct inputs for mode"""
        mode = values.get('mode')
        circuit = values.get('circuit_inputs')
        design = values.get('design_inputs')
        
        if mode == ModeType.CIRCUIT and not circuit:
            raise ValueError("Circuit mode requires circuit_inputs")
        if mode == ModeType.DESIGN and not design:
            raise ValueError("Design mode requires design_inputs")
        
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "mode": "circuit",
                "rated": {
                    "standard": "IEC",
                    "frequency_hz": 50,
                    "voltage_ll_v": 400,
                    "power_kw": 55,
                    "poles": 4,
                    "connection": "Y"
                },
                "circuit_inputs": {
                    "circuit": {
                        "r1_ohm": 0.12,
                        "x1_ohm": 0.35,
                        "r2p_ohm": 0.08,
                        "x2p_ohm": 0.25,
                        "xm_ohm": 12.0
                    }
                },
                "compute_starting_performance": True
            }
        }


class SolveResponse(BaseModel):
    """
    Response from solve endpoint.
    Includes results, derived parameters (if Design Mode), and warnings.
    """
    success: bool
    results: RatedResults
    derived: Optional[dict] = Field(None, description="Derived parameters (Design Mode only)")
    warnings: List[Warning]
    computation_time_ms: float = Field(..., description="Server computation time")
    credits_used: int = Field(default=1)
    
    class Config:
        schema_extra = {
            "example": {
                "success": True,
                "results": {
                    "sync_speed_rpm": 1500,
                    "rated_speed_rpm": 1475,
                    "slip_pu": 0.0167,
                    "rated_current_a": 98.2,
                    "rated_torque_nm": 356,
                    "efficiency_pct": 93.1,
                    "power_factor": 0.86,
                    "starting_current_a": 588,
                    "starting_torque_nm": 178,
                    "pullout_torque_nm": 890,
                    "losses": {
                        "stator_cu_w": 1200,
                        "rotor_cu_w": 900,
                        "core_w": 700,
                        "mechanical_w": 500,
                        "stray_w": 300
                    }
                },
                "warnings": [
                    {
                        "code": "START_CURRENT_HIGH",
                        "severity": "warning",
                        "message": "Starting current is high",
                        "value": 6.0,
                        "limit": 5.5,
                        "units": "x In"
                    }
                ],
                "computation_time_ms": 45.2,
                "credits_used": 1
            }
        }


# ============================================================================
# CURVE ENDPOINTS
# ============================================================================

class CurveRequest(BaseModel):
    """Base request for curve generation"""
    mode: ModeType
    rated: RatedSpec
    circuit_inputs: Optional[CircuitModeInputs] = None
    design_inputs: Optional[DesignModeInputs] = None
    
    # Curve generation options
    num_points: int = Field(default=50, ge=10, le=500, description="Number of points in curve")


class TorqueSpeedRequest(CurveRequest):
    """Request for torque-speed curve"""
    speed_range_pct: tuple = Field(
        default=(0, 120),
        description="Speed range as % of sync speed (min, max)"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "mode": "circuit",
                "rated": {"frequency_hz": 50, "poles": 4, "voltage_ll_v": 400, "power_kw": 55},
                "circuit_inputs": {
                    "circuit": {
                        "r1_ohm": 0.12, "x1_ohm": 0.35,
                        "r2p_ohm": 0.08, "x2p_ohm": 0.25, "xm_ohm": 12.0
                    }
                },
                "num_points": 100,
                "speed_range_pct": [0, 120]
            }
        }


class TorqueSpeedResponse(BaseModel):
    """Response with torque-speed curve"""
    curve: TorqueSpeedCurve
    key_points: dict = Field(
        ...,
        description="Key operating points (starting, rated, pullout)"
    )
    computation_time_ms: float
    credits_used: int = Field(default=1)
    
    class Config:
        schema_extra = {
            "example": {
                "curve": {
                    "rpm": [0, 300, 600, 900, 1200, 1475, 1500],
                    "torque_nm": [178, 250, 400, 650, 890, 356, 0]
                },
                "key_points": {
                    "starting": {"rpm": 0, "torque_nm": 178},
                    "rated": {"rpm": 1475, "torque_nm": 356},
                    "pullout": {"rpm": 1275, "torque_nm": 890}
                },
                "computation_time_ms": 38.5,
                "credits_used": 1
            }
        }


class CurrentSpeedRequest(CurveRequest):
    """Request for current-speed curve"""
    speed_range_pct: tuple = Field(
        default=(0, 110),
        description="Speed range as % of sync speed"
    )


class CurrentSpeedResponse(BaseModel):
    """Response with current-speed curve"""
    curve: CurrentSpeedCurve
    key_points: dict
    computation_time_ms: float
    credits_used: int = Field(default=1)


class EfficiencyLoadRequest(CurveRequest):
    """Request for efficiency vs load curve"""
    load_range_pct: tuple = Field(
        default=(25, 125),
        description="Load range as % of rated power"
    )


class EfficiencyLoadResponse(BaseModel):
    """Response with efficiency-load curve"""
    curve: EfficiencyLoadCurve
    pf_curve: Optional[PowerFactorLoadCurve] = Field(
        None,
        description="Power factor curve (included for efficiency)"
    )
    key_points: dict
    computation_time_ms: float
    credits_used: int = Field(default=1)


# ============================================================================
# REPORT ENDPOINT
# ============================================================================

class ReportRequest(BaseModel):
    """Request to generate PDF report"""
    project_id: Optional[str] = Field(None, description="Project ID (if saved)")
    project: Optional[Project] = Field(None, description="Full project data (if not saved)")
    
    # Report options
    include_curves: bool = Field(default=True)
    include_warnings: bool = Field(default=True)
    include_assumptions: bool = Field(default=True)
    company_name: Optional[str] = None
    company_logo_url: Optional[str] = None
    
    @validator('project', 'project_id', always=True)
    def validate_project_source(cls, v, values):
        """Must provide either project_id or project"""
        project_id = values.get('project_id')
        project = values.get('project')
        
        if not project_id and not project:
            raise ValueError("Must provide either project_id or project")
        
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "project_id": "proj_abc123",
                "include_curves": True,
                "include_warnings": True,
                "company_name": "ABC Engineering"
            }
        }


class ReportResponse(BaseModel):
    """Response with PDF report URL/data"""
    success: bool
    pdf_url: Optional[str] = Field(None, description="Temporary URL to download PDF")
    pdf_base64: Optional[str] = Field(None, description="Base64-encoded PDF (alternative)")
    filename: str
    file_size_kb: float
    computation_time_ms: float
    credits_used: int = Field(default=2)


# ============================================================================
# PROJECT ENDPOINTS
# ============================================================================

class ProjectCreateRequest(BaseModel):
    """Request to create a new project"""
    name: str = Field(..., min_length=1, max_length=200)
    mode: ModeType
    rated: RatedSpec
    circuit_inputs: Optional[CircuitModeInputs] = None
    design_inputs: Optional[DesignModeInputs] = None
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class ProjectUpdateRequest(BaseModel):
    """Request to update existing project"""
    name: Optional[str] = None
    rated: Optional[RatedSpec] = None
    circuit_inputs: Optional[CircuitModeInputs] = None
    design_inputs: Optional[DesignModeInputs] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    
    # Can also update computed results
    results: Optional[RatedResults] = None
    curves: Optional[Curves] = None
    warnings: Optional[List[Warning]] = None


class ProjectResponse(BaseModel):
    """Response with project data"""
    id: str
    user_id: str
    project: Project
    created_at: datetime
    updated_at: datetime
    
    class Config:
        schema_extra = {
            "example": {
                "id": "proj_abc123",
                "user_id": "user_xyz789",
                "project": {
                    "schema_version": "1.0",
                    "mode": "circuit",
                    "name": "55kW 4P Motor",
                    "rated": {"frequency_hz": 50, "poles": 4}
                },
                "created_at": "2026-01-16T10:00:00Z",
                "updated_at": "2026-01-16T10:30:00Z"
            }
        }


class ProjectListResponse(BaseModel):
    """Response with list of projects"""
    total: int
    page: int
    page_size: int
    projects: List[ProjectResponse]


class ProjectExportResponse(BaseModel):
    """Response with exported project JSON"""
    project: Project
    export_format: str = Field(default="json")
    schema_version: str


# ============================================================================
# USAGE & CREDITS ENDPOINTS
# ============================================================================

class UsageStatsResponse(BaseModel):
    """Response with user's usage statistics"""
    period: str = Field(..., description="Current billing period")
    credits_used: int
    credits_limit: int
    credits_remaining: int
    
    # Breakdown by endpoint
    breakdown: dict = Field(
        ...,
        description="Credits used per endpoint type"
    )
    
    # Recent usage
    recent_events: List[dict] = Field(default_factory=list)
    
    class Config:
        schema_extra = {
            "example": {
                "period": "2026-01",
                "credits_used": 47,
                "credits_limit": 200,
                "credits_remaining": 153,
                "breakdown": {
                    "solve": 20,
                    "curves": 15,
                    "reports": 12
                },
                "recent_events": [
                    {
                        "endpoint": "/v1/solve",
                        "credits": 1,
                        "timestamp": "2026-01-16T10:25:00Z"
                    }
                ]
            }
        }


# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

class UserRegisterRequest(BaseModel):
    """Request to register new user"""
    email: str = Field(..., regex=r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')
    password: str = Field(..., min_length=8, max_length=100)
    full_name: Optional[str] = None
    company: Optional[str] = None


class UserLoginRequest(BaseModel):
    """Request to login"""
    email: str
    password: str


class TokenResponse(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="Token expiry in seconds")
    refresh_token: Optional[str] = None


class UserProfileResponse(BaseModel):
    """User profile data"""
    id: str
    email: str
    full_name: Optional[str]
    company: Optional[str]
    plan: str = Field(..., description="Subscription plan (free, pro, enterprise)")
    created_at: datetime
    email_verified: bool


# ============================================================================
# BILLING ENDPOINTS
# ============================================================================

class SubscriptionPlan(BaseModel):
    """Subscription plan details"""
    plan_id: str
    name: str
    price_monthly_usd: float
    credits_per_month: int
    max_projects: int
    features: List[str]
    
    class Config:
        schema_extra = {
            "example": {
                "plan_id": "pro",
                "name": "Professional",
                "price_monthly_usd": 49.0,
                "credits_per_month": 200,
                "max_projects": 100,
                "features": ["Full curves", "PDF reports", "Priority support"]
            }
        }


class CheckoutSessionRequest(BaseModel):
    """Request to create Stripe checkout session"""
    plan_id: str
    success_url: str
    cancel_url: str


class CheckoutSessionResponse(BaseModel):
    """Stripe checkout session URL"""
    session_id: str
    checkout_url: str


class SubscriptionStatusResponse(BaseModel):
    """Current subscription status"""
    plan: str
    status: str = Field(..., description="active, canceled, past_due, etc.")
    current_period_end: datetime
    cancel_at_period_end: bool
    credits_per_month: int


# ============================================================================
# VALIDATION ENDPOINT (optional - for UI feedback)
# ============================================================================

class ValidateInputsRequest(BaseModel):
    """Request to validate inputs without solving"""
    mode: ModeType
    rated: RatedSpec
    circuit_inputs: Optional[CircuitModeInputs] = None
    design_inputs: Optional[DesignModeInputs] = None


class ValidateInputsResponse(BaseModel):
    """Validation response (quick checks before solve)"""
    valid: bool
    warnings: List[Warning]
    errors: List[Warning]
    suggestions: List[str] = Field(default_factory=list)


# ============================================================================
# PRESETS ENDPOINT (for library of standard frames, materials)
# ============================================================================

class PresetsListResponse(BaseModel):
    """List of available presets"""
    frames: List[dict] = Field(default_factory=list)
    materials: List[dict] = Field(default_factory=list)
    slot_pole_combinations: List[dict] = Field(default_factory=list)
    
    class Config:
        schema_extra = {
            "example": {
                "frames": [
                    {
                        "frame_code": "IEC132M",
                        "stator_id_mm": 180,
                        "stack_length_mm": 220,
                        "power_range_kw": [5.5, 11]
                    }
                ],
                "slot_pole_combinations": [
                    {"poles": 4, "stator_slots": 48, "rotor_slots": 40, "spp": 4}
                ]
            }
        }


# ============================================================================
# EXPORT
# ============================================================================

__all__ = [
    # Common
    'APIError',
    'PaginationParams',
    'PaginatedResponse',
    
    # Solve
    'SolveRequest',
    'SolveResponse',
    
    # Curves
    'TorqueSpeedRequest',
    'TorqueSpeedResponse',
    'CurrentSpeedRequest',
    'CurrentSpeedResponse',
    'EfficiencyLoadRequest',
    'EfficiencyLoadResponse',
    
    # Reports
    'ReportRequest',
    'ReportResponse',
    
    # Projects
    'ProjectCreateRequest',
    'ProjectUpdateRequest',
    'ProjectResponse',
    'ProjectListResponse',
    'ProjectExportResponse',
    
    # Usage
    'UsageStatsResponse',
    
    # Auth
    'UserRegisterRequest',
    'UserLoginRequest',
    'TokenResponse',
    'UserProfileResponse',
    
    # Billing
    'SubscriptionPlan',
    'CheckoutSessionRequest',
    'CheckoutSessionResponse',
    'SubscriptionStatusResponse',
    
    # Validation & Presets
    'ValidateInputsRequest',
    'ValidateInputsResponse',
    'PresetsListResponse',
]
