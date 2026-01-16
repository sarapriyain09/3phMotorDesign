"""
Pydantic schemas for 3-Phase Induction Motor Design SaaS
Version: 1.0
Date: 2026-01-16

Complete data models for Circuit Mode and Design Mode workflows.
All schemas are versioned and validated for production SaaS use.
"""

from typing import Literal, Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field, validator, root_validator
from datetime import datetime


# ============================================================================
# ENUMS AND CONSTANTS
# ============================================================================

class ModeType(str, Enum):
    """Operating mode for motor design"""
    CIRCUIT = "circuit"
    DESIGN = "design"


class StandardType(str, Enum):
    """Electrical standard"""
    IEC = "IEC"
    NEMA = "NEMA"  # Future


class ConnectionType(str, Enum):
    """Motor winding connection"""
    WYE = "Y"
    DELTA = "Δ"


class SeverityLevel(str, Enum):
    """Warning/error severity"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class WarningCode(str, Enum):
    """Standard warning codes"""
    START_CURRENT_HIGH = "START_CURRENT_HIGH"
    START_CURRENT_LOW = "START_CURRENT_LOW"
    START_TORQUE_LOW = "START_TORQUE_LOW"
    PULLOUT_TORQUE_LOW = "PULLOUT_TORQUE_LOW"
    RATED_SLIP_HIGH = "RATED_SLIP_HIGH"
    PF_LOW = "PF_LOW"
    EFFICIENCY_LOW = "EFFICIENCY_LOW"
    CURRENT_DENSITY_HIGH = "CURRENT_DENSITY_HIGH"
    FLUX_DENSITY_TOOTH_HIGH = "FLUX_DENSITY_TOOTH_HIGH"
    FLUX_DENSITY_YOKE_HIGH = "FLUX_DENSITY_YOKE_HIGH"
    NEGATIVE_LOSSES = "NEGATIVE_LOSSES"
    XM_UNREALISTIC = "XM_UNREALISTIC"
    FILL_FACTOR_HIGH = "FILL_FACTOR_HIGH"
    AIRGAP_SMALL = "AIRGAP_SMALL"


# ============================================================================
# RATED SPECIFICATION (common to both modes)
# ============================================================================

class RatedSpec(BaseModel):
    """Rated specification and operating conditions"""
    standard: StandardType = Field(default=StandardType.IEC)
    frequency_hz: Literal[50, 60] = Field(default=50)
    voltage_ll_v: float = Field(..., gt=0, le=15000, description="Line-to-line voltage (V)")
    power_kw: float = Field(..., gt=0, le=50000, description="Rated power (kW)")
    poles: int = Field(..., ge=2, le=24, description="Number of poles (must be even)")
    connection: ConnectionType = Field(default=ConnectionType.WYE)
    rated_speed_rpm: Optional[float] = Field(None, gt=0, description="Rated speed (optional, computed if null)")
    duty: str = Field(default="S1", description="Duty cycle (S1, S2, etc.)")
    ambient_c: float = Field(default=40, ge=-20, le=60, description="Ambient temperature (°C)")
    altitude_m: float = Field(default=0, ge=0, le=5000, description="Altitude (m)")
    
    @validator('poles')
    def poles_must_be_even(cls, v):
        if v % 2 != 0:
            raise ValueError('Number of poles must be even')
        return v
    
    @property
    def sync_speed_rpm(self) -> float:
        """Calculate synchronous speed"""
        return (120 * self.frequency_hz) / self.poles


# ============================================================================
# CIRCUIT MODE INPUTS
# ============================================================================

class EquivalentCircuit(BaseModel):
    """Equivalent circuit parameters (per phase)"""
    r1_ohm: float = Field(..., gt=0, description="Stator resistance (Ω)")
    x1_ohm: float = Field(..., gt=0, description="Stator leakage reactance (Ω)")
    r2p_ohm: float = Field(..., gt=0, description="Rotor resistance referred to stator (Ω)")
    x2p_ohm: float = Field(..., gt=0, description="Rotor leakage reactance referred to stator (Ω)")
    xm_ohm: float = Field(..., gt=0, description="Magnetizing reactance (Ω)")
    rc_ohm: Optional[float] = Field(None, gt=0, description="Core loss resistance (Ω)")
    
    @root_validator
    def validate_reactances(cls, values):
        """Validate that magnetizing reactance is significantly larger than leakage reactances"""
        xm = values.get('xm_ohm')
        x1 = values.get('x1_ohm')
        x2p = values.get('x2p_ohm')
        
        if xm and x1 and x2p:
            if xm < 5 * (x1 + x2p):
                # This is a warning, not an error - will be caught in validation service
                pass
        
        return values


class LossModel(BaseModel):
    """Loss model parameters"""
    mechanical_w: float = Field(default=0, ge=0, description="Mechanical losses (W)")
    stray_load_loss_pct: float = Field(default=0.5, ge=0, le=5, description="Stray load loss (% of rated power)")


class CircuitModeInputs(BaseModel):
    """Complete inputs for Circuit Mode"""
    circuit: EquivalentCircuit
    loss_model: LossModel = Field(default_factory=LossModel)


# ============================================================================
# DESIGN MODE INPUTS
# ============================================================================

class Geometry(BaseModel):
    """Geometric parameters"""
    stator_id_mm: float = Field(..., gt=0, description="Stator inner diameter (mm)")
    rotor_od_mm: float = Field(..., gt=0, description="Rotor outer diameter (mm)")
    stack_length_mm: float = Field(..., gt=0, le=5000, description="Stack length (mm)")
    airgap_mm: float = Field(..., gt=0, le=10, description="Airgap (mm)")
    stator_slots: int = Field(..., ge=6, le=200, description="Number of stator slots")
    rotor_slots: int = Field(..., ge=6, le=200, description="Number of rotor slots")
    skew_slots: float = Field(default=0, ge=0, le=5, description="Rotor skew (slots)")
    
    @root_validator
    def validate_geometry(cls, values):
        """Validate geometric constraints"""
        stator_id = values.get('stator_id_mm')
        rotor_od = values.get('rotor_od_mm')
        airgap = values.get('airgap_mm')
        
        if stator_id and rotor_od and airgap:
            calculated_airgap = (stator_id - rotor_od) / 2
            if abs(calculated_airgap - airgap) > 0.1:
                raise ValueError(
                    f"Inconsistent airgap: stator_id={stator_id}, rotor_od={rotor_od}, "
                    f"calculated airgap={(stator_id - rotor_od)/2:.2f}, specified={airgap}"
                )
        
        return values


class Winding(BaseModel):
    """Winding design parameters"""
    spp: int = Field(..., ge=1, le=20, description="Slots per pole per phase")
    turns_per_phase: int = Field(..., ge=1, description="Turns per phase")
    parallel_paths: int = Field(default=1, ge=1, le=8, description="Number of parallel paths")
    coil_pitch_slots: int = Field(..., ge=1, description="Coil pitch (slots)")
    conductor_area_mm2: float = Field(..., gt=0, description="Conductor cross-sectional area (mm²)")
    fill_factor: float = Field(..., gt=0, le=1, description="Slot fill factor")
    
    @validator('fill_factor')
    def validate_fill_factor(cls, v):
        if v > 0.75:
            # Warning will be generated, but not blocking
            pass
        return v


class Materials(BaseModel):
    """Material properties"""
    copper_resistivity_20c: float = Field(
        default=1.724e-8, 
        gt=0, 
        description="Copper resistivity at 20°C (Ω·m)"
    )
    temp_coeff_per_c: float = Field(
        default=0.00393, 
        gt=0, 
        description="Temperature coefficient of copper (1/°C)"
    )
    steel_grade: Optional[str] = Field(None, description="Electrical steel grade (future)")
    
    @property
    def resistivity_at_temp(self, temp_c: float) -> float:
        """Calculate resistivity at operating temperature"""
        return self.copper_resistivity_20c * (1 + self.temp_coeff_per_c * (temp_c - 20))


class DesignModeInputs(BaseModel):
    """Complete inputs for Design Mode"""
    geometry: Geometry
    winding: Winding
    materials: Materials = Field(default_factory=Materials)


# ============================================================================
# DERIVED PARAMETERS (Design Mode output)
# ============================================================================

class DerivedParameters(BaseModel):
    """Parameters derived from design mode calculations"""
    equivalent_circuit: EquivalentCircuit
    loss_model: Optional[LossModel] = None
    winding_factor: Optional[float] = Field(None, ge=0, le=1, description="Winding factor")
    flux_per_pole_wb: Optional[float] = Field(None, gt=0, description="Flux per pole (Wb)")
    air_gap_flux_density_t: Optional[float] = Field(None, gt=0, description="Air gap flux density (T)")
    tooth_flux_density_t: Optional[float] = Field(None, gt=0, description="Tooth flux density (T)")
    yoke_flux_density_t: Optional[float] = Field(None, gt=0, description="Yoke flux density (T)")
    current_density_a_mm2: Optional[float] = Field(None, gt=0, description="Current density (A/mm²)")


# ============================================================================
# RESULTS
# ============================================================================

class LossesBreakdown(BaseModel):
    """Detailed loss breakdown"""
    stator_cu_w: float = Field(..., ge=0, description="Stator copper losses (W)")
    rotor_cu_w: float = Field(..., ge=0, description="Rotor copper losses (W)")
    core_w: float = Field(default=0, ge=0, description="Core losses (W)")
    mechanical_w: float = Field(default=0, ge=0, description="Mechanical losses (W)")
    stray_w: float = Field(default=0, ge=0, description="Stray losses (W)")
    
    @property
    def total_w(self) -> float:
        return self.stator_cu_w + self.rotor_cu_w + self.core_w + self.mechanical_w + self.stray_w


class RatedResults(BaseModel):
    """Rated performance results"""
    sync_speed_rpm: float = Field(..., description="Synchronous speed (rpm)")
    rated_speed_rpm: float = Field(..., description="Rated speed (rpm)")
    slip_pu: float = Field(..., description="Slip (per unit)")
    rated_current_a: float = Field(..., gt=0, description="Rated line current (A)")
    rated_torque_nm: float = Field(..., gt=0, description="Rated torque (N·m)")
    efficiency_pct: float = Field(..., ge=0, le=100, description="Efficiency (%)")
    power_factor: float = Field(..., ge=0, le=1, description="Power factor")
    losses: LossesBreakdown
    
    # Additional performance points
    starting_current_a: Optional[float] = Field(None, gt=0, description="Starting current (A)")
    starting_torque_nm: Optional[float] = Field(None, gt=0, description="Starting torque (N·m)")
    pullout_torque_nm: Optional[float] = Field(None, gt=0, description="Pull-out torque (N·m)")
    pullout_slip_pu: Optional[float] = Field(None, description="Pull-out slip (pu)")
    
    @property
    def starting_current_pu(self) -> Optional[float]:
        """Starting current in per unit (x In)"""
        if self.starting_current_a:
            return self.starting_current_a / self.rated_current_a
        return None
    
    @property
    def starting_torque_pu(self) -> Optional[float]:
        """Starting torque in per unit (x Tn)"""
        if self.starting_torque_nm:
            return self.starting_torque_nm / self.rated_torque_nm
        return None


# ============================================================================
# CURVES
# ============================================================================

class TorqueSpeedCurve(BaseModel):
    """Torque-speed characteristic"""
    rpm: List[float] = Field(..., min_items=2)
    torque_nm: List[float] = Field(..., min_items=2)
    
    @root_validator
    def validate_lengths(cls, values):
        rpm = values.get('rpm', [])
        torque = values.get('torque_nm', [])
        if len(rpm) != len(torque):
            raise ValueError("rpm and torque_nm must have same length")
        return values


class CurrentSpeedCurve(BaseModel):
    """Current-speed characteristic"""
    rpm: List[float] = Field(..., min_items=2)
    current_a: List[float] = Field(..., min_items=2)
    
    @root_validator
    def validate_lengths(cls, values):
        rpm = values.get('rpm', [])
        current = values.get('current_a', [])
        if len(rpm) != len(current):
            raise ValueError("rpm and current_a must have same length")
        return values


class EfficiencyLoadCurve(BaseModel):
    """Efficiency vs load characteristic"""
    load_pct: List[float] = Field(..., min_items=2, description="Load (% of rated)")
    efficiency_pct: List[float] = Field(..., min_items=2)
    
    @root_validator
    def validate_lengths(cls, values):
        load = values.get('load_pct', [])
        eff = values.get('efficiency_pct', [])
        if len(load) != len(eff):
            raise ValueError("load_pct and efficiency_pct must have same length")
        return values


class PowerFactorLoadCurve(BaseModel):
    """Power factor vs load characteristic"""
    load_pct: List[float] = Field(..., min_items=2)
    power_factor: List[float] = Field(..., min_items=2)
    
    @root_validator
    def validate_lengths(cls, values):
        load = values.get('load_pct', [])
        pf = values.get('power_factor', [])
        if len(load) != len(pf):
            raise ValueError("load_pct and power_factor must have same length")
        return values


class Curves(BaseModel):
    """Complete set of performance curves"""
    torque_speed: Optional[TorqueSpeedCurve] = None
    current_speed: Optional[CurrentSpeedCurve] = None
    efficiency_load: Optional[EfficiencyLoadCurve] = None
    pf_load: Optional[PowerFactorLoadCurve] = None


# ============================================================================
# WARNINGS & CHECKS
# ============================================================================

class Warning(BaseModel):
    """Design warning or check result"""
    code: WarningCode
    severity: SeverityLevel
    message: str
    value: Optional[float] = None
    limit: Optional[float] = None
    units: Optional[str] = None
    
    class Config:
        schema_extra = {
            "example": {
                "code": "START_CURRENT_HIGH",
                "severity": "warning",
                "message": "Starting current exceeds recommended limit",
                "value": 6.1,
                "limit": 5.5,
                "units": "x In"
            }
        }


# ============================================================================
# PROJECT METADATA
# ============================================================================

class ProjectMeta(BaseModel):
    """Project metadata"""
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    version_history: List[str] = Field(default_factory=list)


# ============================================================================
# MAIN PROJECT SCHEMA
# ============================================================================

class Project(BaseModel):
    """
    Complete project schema for induction motor design.
    Versioned and supports both Circuit Mode and Design Mode.
    """
    schema_version: str = Field(default="1.0", description="Schema version for future compatibility")
    mode: ModeType
    name: str = Field(..., min_length=1, max_length=200)
    
    # Common rated specification
    rated: RatedSpec
    
    # Mode-specific inputs (only one should be populated)
    circuit_inputs: Optional[CircuitModeInputs] = None
    design_inputs: Optional[DesignModeInputs] = None
    
    # Derived parameters (populated for Design Mode)
    derived: Optional[DerivedParameters] = None
    
    # Results (populated after solve)
    results: Optional[RatedResults] = None
    
    # Curves (populated after curve generation)
    curves: Optional[Curves] = None
    
    # Warnings and checks
    warnings: List[Warning] = Field(default_factory=list)
    
    # Metadata
    meta: Optional[ProjectMeta] = None
    
    @root_validator
    def validate_mode_inputs(cls, values):
        """Ensure correct inputs are provided for the selected mode"""
        mode = values.get('mode')
        circuit_inputs = values.get('circuit_inputs')
        design_inputs = values.get('design_inputs')
        
        if mode == ModeType.CIRCUIT:
            if not circuit_inputs:
                raise ValueError("Circuit Mode requires circuit_inputs")
            if design_inputs:
                raise ValueError("Circuit Mode should not have design_inputs")
        
        elif mode == ModeType.DESIGN:
            if not design_inputs:
                raise ValueError("Design Mode requires design_inputs")
            if circuit_inputs:
                raise ValueError("Design Mode should not have circuit_inputs")
        
        return values
    
    class Config:
        schema_extra = {
            "example": {
                "schema_version": "1.0",
                "mode": "circuit",
                "name": "IM 55kW 4P 400V 50Hz",
                "rated": {
                    "standard": "IEC",
                    "frequency_hz": 50,
                    "voltage_ll_v": 400,
                    "power_kw": 55,
                    "poles": 4,
                    "connection": "Y",
                    "ambient_c": 40,
                    "altitude_m": 0
                },
                "circuit_inputs": {
                    "circuit": {
                        "r1_ohm": 0.12,
                        "x1_ohm": 0.35,
                        "r2p_ohm": 0.08,
                        "x2p_ohm": 0.25,
                        "xm_ohm": 12.0
                    },
                    "loss_model": {
                        "mechanical_w": 500,
                        "stray_load_loss_pct": 0.5
                    }
                }
            }
        }


# ============================================================================
# VALIDATION LIMITS (for checks)
# ============================================================================

class ValidationLimits(BaseModel):
    """Configurable validation limits for design checks"""
    
    # Current limits
    starting_current_max_pu: float = Field(default=7.0, description="Max starting current (x In)")
    starting_current_min_pu: float = Field(default=4.0, description="Min starting current (x In)")
    
    # Torque limits
    starting_torque_min_pu: float = Field(default=0.5, description="Min starting torque (x Tn)")
    pullout_torque_min_pu: float = Field(default=2.0, description="Min pull-out torque (x Tn)")
    
    # Operating point limits
    rated_slip_max_pu: float = Field(default=0.05, description="Max rated slip")
    power_factor_min: float = Field(default=0.75, description="Min power factor")
    efficiency_min_pct: float = Field(default=80.0, description="Min efficiency (%)")
    
    # Design limits (Design Mode)
    current_density_max_a_mm2: float = Field(default=6.0, description="Max current density (A/mm²)")
    flux_density_tooth_max_t: float = Field(default=2.0, description="Max tooth flux density (T)")
    flux_density_yoke_max_t: float = Field(default=1.6, description="Max yoke flux density (T)")
    fill_factor_max: float = Field(default=0.65, description="Max fill factor")
    airgap_min_mm: float = Field(default=0.3, description="Min airgap (mm)")
    
    class Config:
        schema_extra = {
            "example": {
                "starting_current_max_pu": 6.5,
                "pullout_torque_min_pu": 2.2,
                "efficiency_min_pct": 92.0
            }
        }


# ============================================================================
# EXPORT
# ============================================================================

__all__ = [
    # Enums
    'ModeType',
    'StandardType',
    'ConnectionType',
    'SeverityLevel',
    'WarningCode',
    
    # Main models
    'Project',
    'RatedSpec',
    'CircuitModeInputs',
    'DesignModeInputs',
    'DerivedParameters',
    'RatedResults',
    'Curves',
    'Warning',
    'ValidationLimits',
    
    # Sub-models
    'EquivalentCircuit',
    'LossModel',
    'Geometry',
    'Winding',
    'Materials',
    'LossesBreakdown',
    'TorqueSpeedCurve',
    'CurrentSpeedCurve',
    'EfficiencyLoadCurve',
    'PowerFactorLoadCurve',
    'ProjectMeta',
]
