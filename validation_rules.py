"""
Validation Rules and Warning/Error System
Version: 1.0
Date: 2026-01-16

Complete validation framework for motor design checks.
Includes limits, warning codes, severity classification, and validation logic.
"""

from typing import List, Dict, Optional, Callable
from dataclasses import dataclass
from enum import Enum

from schemas import Warning, WarningCode, SeverityLevel, ValidationLimits


# ============================================================================
# VALIDATION LIMIT PRESETS
# ============================================================================

class LimitPresets:
    """Standard validation limit presets for different applications"""
    
    GENERAL_PURPOSE = ValidationLimits(
        # Current limits
        starting_current_max_pu=7.0,
        starting_current_min_pu=4.0,
        
        # Torque limits
        starting_torque_min_pu=0.5,
        pullout_torque_min_pu=2.0,
        
        # Operating point
        rated_slip_max_pu=0.05,
        power_factor_min=0.75,
        efficiency_min_pct=80.0,
        
        # Design limits
        current_density_max_a_mm2=6.0,
        flux_density_tooth_max_t=2.0,
        flux_density_yoke_max_t=1.6,
        fill_factor_max=0.65,
        airgap_min_mm=0.3
    )
    
    HIGH_EFFICIENCY = ValidationLimits(
        starting_current_max_pu=6.5,
        starting_current_min_pu=4.5,
        starting_torque_min_pu=0.6,
        pullout_torque_min_pu=2.2,
        rated_slip_max_pu=0.03,
        power_factor_min=0.85,
        efficiency_min_pct=92.0,
        current_density_max_a_mm2=5.0,
        flux_density_tooth_max_t=1.8,
        flux_density_yoke_max_t=1.5,
        fill_factor_max=0.60,
        airgap_min_mm=0.4
    )
    
    LOW_STARTING_CURRENT = ValidationLimits(
        starting_current_max_pu=5.5,
        starting_current_min_pu=3.5,
        starting_torque_min_pu=0.4,
        pullout_torque_min_pu=1.8,
        rated_slip_max_pu=0.05,
        power_factor_min=0.75,
        efficiency_min_pct=88.0,
        current_density_max_a_mm2=6.0,
        flux_density_tooth_max_t=2.0,
        flux_density_yoke_max_t=1.6,
        fill_factor_max=0.65,
        airgap_min_mm=0.3
    )


# ============================================================================
# VALIDATION RULES DEFINITION
# ============================================================================

@dataclass
class ValidationRule:
    """Single validation rule"""
    code: WarningCode
    name: str
    description: str
    check_function: str  # Name of function to call
    severity_function: str  # Name of function to determine severity
    message_template: str
    applies_to_mode: List[str]  # ["circuit", "design"] or ["both"]
    category: str  # "current", "torque", "efficiency", "design", "sanity"


# Define all validation rules
VALIDATION_RULES = [
    # ============================================================================
    # CURRENT CHECKS
    # ============================================================================
    ValidationRule(
        code=WarningCode.START_CURRENT_HIGH,
        name="Starting Current Too High",
        description="Starting current exceeds recommended limit",
        check_function="check_starting_current_high",
        severity_function="severity_starting_current",
        message_template="Starting current ({value:.1f} x In) exceeds limit ({limit:.1f} x In)",
        applies_to_mode=["both"],
        category="current"
    ),
    
    ValidationRule(
        code=WarningCode.START_CURRENT_LOW,
        name="Starting Current Too Low",
        description="Starting current unusually low (may indicate input errors)",
        check_function="check_starting_current_low",
        severity_function="severity_starting_current_low",
        message_template="Starting current ({value:.1f} x In) is unusually low (< {limit:.1f} x In)",
        applies_to_mode=["both"],
        category="current"
    ),
    
    ValidationRule(
        code=WarningCode.CURRENT_DENSITY_HIGH,
        name="Current Density Too High",
        description="Conductor current density exceeds safe limit (thermal risk)",
        check_function="check_current_density",
        severity_function="severity_current_density",
        message_template="Current density ({value:.1f} A/mm²) exceeds limit ({limit:.1f} A/mm²)",
        applies_to_mode=["design"],
        category="design"
    ),
    
    # ============================================================================
    # TORQUE CHECKS
    # ============================================================================
    ValidationRule(
        code=WarningCode.START_TORQUE_LOW,
        name="Starting Torque Too Low",
        description="Starting torque may be insufficient for application",
        check_function="check_starting_torque",
        severity_function="severity_starting_torque",
        message_template="Starting torque ({value:.2f} x Tn) below recommended ({limit:.2f} x Tn)",
        applies_to_mode=["both"],
        category="torque"
    ),
    
    ValidationRule(
        code=WarningCode.PULLOUT_TORQUE_LOW,
        name="Pull-out Torque Too Low",
        description="Insufficient overload capacity",
        check_function="check_pullout_torque",
        severity_function="severity_pullout_torque",
        message_template="Pull-out torque ({value:.2f} x Tn) below recommended ({limit:.2f} x Tn)",
        applies_to_mode=["both"],
        category="torque"
    ),
    
    # ============================================================================
    # EFFICIENCY & POWER FACTOR
    # ============================================================================
    ValidationRule(
        code=WarningCode.EFFICIENCY_LOW,
        name="Efficiency Too Low",
        description="Rated efficiency below expected level",
        check_function="check_efficiency",
        severity_function="severity_efficiency",
        message_template="Efficiency ({value:.1f}%) below target ({limit:.1f}%)",
        applies_to_mode=["both"],
        category="efficiency"
    ),
    
    ValidationRule(
        code=WarningCode.PF_LOW,
        name="Power Factor Too Low",
        description="Low power factor may require reactive power compensation",
        check_function="check_power_factor",
        severity_function="severity_power_factor",
        message_template="Power factor ({value:.2f}) below recommended ({limit:.2f})",
        applies_to_mode=["both"],
        category="efficiency"
    ),
    
    ValidationRule(
        code=WarningCode.RATED_SLIP_HIGH,
        name="Rated Slip Too High",
        description="High slip indicates high rotor losses",
        check_function="check_rated_slip",
        severity_function="severity_rated_slip",
        message_template="Rated slip ({value:.1%}) exceeds limit ({limit:.1%})",
        applies_to_mode=["both"],
        category="efficiency"
    ),
    
    # ============================================================================
    # DESIGN CHECKS (Design Mode only)
    # ============================================================================
    ValidationRule(
        code=WarningCode.FLUX_DENSITY_TOOTH_HIGH,
        name="Tooth Flux Density Too High",
        description="Tooth saturation risk - will increase core losses",
        check_function="check_tooth_flux_density",
        severity_function="severity_tooth_flux",
        message_template="Tooth flux density ({value:.2f} T) exceeds limit ({limit:.2f} T)",
        applies_to_mode=["design"],
        category="design"
    ),
    
    ValidationRule(
        code=WarningCode.FLUX_DENSITY_YOKE_HIGH,
        name="Yoke Flux Density Too High",
        description="Yoke saturation risk",
        check_function="check_yoke_flux_density",
        severity_function="severity_yoke_flux",
        message_template="Yoke flux density ({value:.2f} T) exceeds limit ({limit:.2f} T)",
        applies_to_mode=["design"],
        category="design"
    ),
    
    ValidationRule(
        code=WarningCode.FILL_FACTOR_HIGH,
        name="Fill Factor Too High",
        description="Slot fill factor too high - winding may be difficult",
        check_function="check_fill_factor",
        severity_function="severity_fill_factor",
        message_template="Fill factor ({value:.1%}) exceeds practical limit ({limit:.1%})",
        applies_to_mode=["design"],
        category="design"
    ),
    
    ValidationRule(
        code=WarningCode.AIRGAP_SMALL,
        name="Airgap Too Small",
        description="Airgap may be too small for manufacturing tolerances",
        check_function="check_airgap",
        severity_function="severity_airgap",
        message_template="Airgap ({value:.2f} mm) below recommended minimum ({limit:.2f} mm)",
        applies_to_mode=["design"],
        category="design"
    ),
    
    # ============================================================================
    # SANITY CHECKS
    # ============================================================================
    ValidationRule(
        code=WarningCode.NEGATIVE_LOSSES,
        name="Negative Losses Detected",
        description="Computed losses are negative (input error or numerical issue)",
        check_function="check_negative_losses",
        severity_function="severity_negative_losses",
        message_template="Negative losses detected: {value} W",
        applies_to_mode=["both"],
        category="sanity"
    ),
    
    ValidationRule(
        code=WarningCode.XM_UNREALISTIC,
        name="Unrealistic Magnetizing Reactance",
        description="Magnetizing reactance seems unrealistic relative to leakage reactances",
        check_function="check_xm_ratio",
        severity_function="severity_xm_ratio",
        message_template="Xm/Xl ratio ({value:.1f}) is unusually low (expected > {limit:.1f})",
        applies_to_mode=["circuit"],
        category="sanity"
    ),
]


# ============================================================================
# VALIDATION CHECK FUNCTIONS
# ============================================================================

class MotorValidator:
    """
    Main validator class - runs all applicable checks on motor design results.
    """
    
    def __init__(self, limits: ValidationLimits = LimitPresets.GENERAL_PURPOSE):
        self.limits = limits
        self.warnings: List[Warning] = []
    
    # ========================================
    # CURRENT CHECKS
    # ========================================
    
    def check_starting_current_high(self, results, inputs) -> Optional[Warning]:
        """Check if starting current is too high"""
        if not results.starting_current_a:
            return None
        
        starting_pu = results.starting_current_a / results.rated_current_a
        
        if starting_pu > self.limits.starting_current_max_pu:
            severity = self._severity_starting_current(starting_pu)
            return Warning(
                code=WarningCode.START_CURRENT_HIGH,
                severity=severity,
                message=f"Starting current ({starting_pu:.1f} x In) exceeds limit ({self.limits.starting_current_max_pu:.1f} x In)",
                value=starting_pu,
                limit=self.limits.starting_current_max_pu,
                units="x In"
            )
        return None
    
    def check_starting_current_low(self, results, inputs) -> Optional[Warning]:
        """Check if starting current is unusually low"""
        if not results.starting_current_a:
            return None
        
        starting_pu = results.starting_current_a / results.rated_current_a
        
        if starting_pu < self.limits.starting_current_min_pu:
            return Warning(
                code=WarningCode.START_CURRENT_LOW,
                severity=SeverityLevel.WARNING,
                message=f"Starting current ({starting_pu:.1f} x In) unusually low (< {self.limits.starting_current_min_pu:.1f} x In)",
                value=starting_pu,
                limit=self.limits.starting_current_min_pu,
                units="x In"
            )
        return None
    
    def check_current_density(self, results, inputs) -> Optional[Warning]:
        """Check current density (Design Mode only)"""
        if not hasattr(inputs, 'derived') or not inputs.derived:
            return None
        
        current_density = inputs.derived.current_density_a_mm2
        if not current_density:
            return None
        
        if current_density > self.limits.current_density_max_a_mm2:
            severity = self._severity_current_density(current_density)
            return Warning(
                code=WarningCode.CURRENT_DENSITY_HIGH,
                severity=severity,
                message=f"Current density ({current_density:.1f} A/mm²) exceeds limit ({self.limits.current_density_max_a_mm2:.1f} A/mm²)",
                value=current_density,
                limit=self.limits.current_density_max_a_mm2,
                units="A/mm²"
            )
        return None
    
    # ========================================
    # TORQUE CHECKS
    # ========================================
    
    def check_starting_torque(self, results, inputs) -> Optional[Warning]:
        """Check if starting torque is sufficient"""
        if not results.starting_torque_nm:
            return None
        
        starting_pu = results.starting_torque_nm / results.rated_torque_nm
        
        if starting_pu < self.limits.starting_torque_min_pu:
            severity = self._severity_starting_torque(starting_pu)
            return Warning(
                code=WarningCode.START_TORQUE_LOW,
                severity=severity,
                message=f"Starting torque ({starting_pu:.2f} x Tn) below recommended ({self.limits.starting_torque_min_pu:.2f} x Tn)",
                value=starting_pu,
                limit=self.limits.starting_torque_min_pu,
                units="x Tn"
            )
        return None
    
    def check_pullout_torque(self, results, inputs) -> Optional[Warning]:
        """Check if pull-out torque provides sufficient margin"""
        if not results.pullout_torque_nm:
            return None
        
        pullout_pu = results.pullout_torque_nm / results.rated_torque_nm
        
        if pullout_pu < self.limits.pullout_torque_min_pu:
            severity = self._severity_pullout_torque(pullout_pu)
            return Warning(
                code=WarningCode.PULLOUT_TORQUE_LOW,
                severity=severity,
                message=f"Pull-out torque ({pullout_pu:.2f} x Tn) below recommended ({self.limits.pullout_torque_min_pu:.2f} x Tn)",
                value=pullout_pu,
                limit=self.limits.pullout_torque_min_pu,
                units="x Tn"
            )
        return None
    
    # ========================================
    # EFFICIENCY CHECKS
    # ========================================
    
    def check_efficiency(self, results, inputs) -> Optional[Warning]:
        """Check if efficiency meets target"""
        if results.efficiency_pct < self.limits.efficiency_min_pct:
            severity = self._severity_efficiency(results.efficiency_pct)
            return Warning(
                code=WarningCode.EFFICIENCY_LOW,
                severity=severity,
                message=f"Efficiency ({results.efficiency_pct:.1f}%) below target ({self.limits.efficiency_min_pct:.1f}%)",
                value=results.efficiency_pct,
                limit=self.limits.efficiency_min_pct,
                units="%"
            )
        return None
    
    def check_power_factor(self, results, inputs) -> Optional[Warning]:
        """Check power factor"""
        if results.power_factor < self.limits.power_factor_min:
            severity = self._severity_power_factor(results.power_factor)
            return Warning(
                code=WarningCode.PF_LOW,
                severity=severity,
                message=f"Power factor ({results.power_factor:.2f}) below recommended ({self.limits.power_factor_min:.2f})",
                value=results.power_factor,
                limit=self.limits.power_factor_min,
                units=""
            )
        return None
    
    def check_rated_slip(self, results, inputs) -> Optional[Warning]:
        """Check rated slip"""
        if results.slip_pu > self.limits.rated_slip_max_pu:
            severity = self._severity_rated_slip(results.slip_pu)
            return Warning(
                code=WarningCode.RATED_SLIP_HIGH,
                severity=severity,
                message=f"Rated slip ({results.slip_pu:.1%}) exceeds limit ({self.limits.rated_slip_max_pu:.1%})",
                value=results.slip_pu * 100,
                limit=self.limits.rated_slip_max_pu * 100,
                units="%"
            )
        return None
    
    # ========================================
    # DESIGN CHECKS
    # ========================================
    
    def check_tooth_flux_density(self, results, inputs) -> Optional[Warning]:
        """Check tooth flux density"""
        if not hasattr(inputs, 'derived') or not inputs.derived:
            return None
        
        tooth_b = inputs.derived.tooth_flux_density_t
        if not tooth_b:
            return None
        
        if tooth_b > self.limits.flux_density_tooth_max_t:
            severity = self._severity_tooth_flux(tooth_b)
            return Warning(
                code=WarningCode.FLUX_DENSITY_TOOTH_HIGH,
                severity=severity,
                message=f"Tooth flux density ({tooth_b:.2f} T) exceeds limit ({self.limits.flux_density_tooth_max_t:.2f} T)",
                value=tooth_b,
                limit=self.limits.flux_density_tooth_max_t,
                units="T"
            )
        return None
    
    def check_yoke_flux_density(self, results, inputs) -> Optional[Warning]:
        """Check yoke flux density"""
        if not hasattr(inputs, 'derived') or not inputs.derived:
            return None
        
        yoke_b = inputs.derived.yoke_flux_density_t
        if not yoke_b:
            return None
        
        if yoke_b > self.limits.flux_density_yoke_max_t:
            severity = self._severity_yoke_flux(yoke_b)
            return Warning(
                code=WarningCode.FLUX_DENSITY_YOKE_HIGH,
                severity=severity,
                message=f"Yoke flux density ({yoke_b:.2f} T) exceeds limit ({self.limits.flux_density_yoke_max_t:.2f} T)",
                value=yoke_b,
                limit=self.limits.flux_density_yoke_max_t,
                units="T"
            )
        return None
    
    def check_fill_factor(self, results, inputs) -> Optional[Warning]:
        """Check slot fill factor"""
        if not hasattr(inputs, 'design_inputs') or not inputs.design_inputs:
            return None
        
        fill_factor = inputs.design_inputs.winding.fill_factor
        
        if fill_factor > self.limits.fill_factor_max:
            severity = self._severity_fill_factor(fill_factor)
            return Warning(
                code=WarningCode.FILL_FACTOR_HIGH,
                severity=severity,
                message=f"Fill factor ({fill_factor:.1%}) exceeds practical limit ({self.limits.fill_factor_max:.1%})",
                value=fill_factor * 100,
                limit=self.limits.fill_factor_max * 100,
                units="%"
            )
        return None
    
    def check_airgap(self, results, inputs) -> Optional[Warning]:
        """Check airgap size"""
        if not hasattr(inputs, 'design_inputs') or not inputs.design_inputs:
            return None
        
        airgap = inputs.design_inputs.geometry.airgap_mm
        
        if airgap < self.limits.airgap_min_mm:
            severity = self._severity_airgap(airgap)
            return Warning(
                code=WarningCode.AIRGAP_SMALL,
                severity=severity,
                message=f"Airgap ({airgap:.2f} mm) below recommended minimum ({self.limits.airgap_min_mm:.2f} mm)",
                value=airgap,
                limit=self.limits.airgap_min_mm,
                units="mm"
            )
        return None
    
    # ========================================
    # SANITY CHECKS
    # ========================================
    
    def check_negative_losses(self, results, inputs) -> Optional[Warning]:
        """Check for negative losses (indicates error)"""
        losses = results.losses
        negative_losses = []
        
        if losses.stator_cu_w < 0:
            negative_losses.append(f"stator Cu: {losses.stator_cu_w:.1f} W")
        if losses.rotor_cu_w < 0:
            negative_losses.append(f"rotor Cu: {losses.rotor_cu_w:.1f} W")
        if losses.core_w < 0:
            negative_losses.append(f"core: {losses.core_w:.1f} W")
        if losses.mechanical_w < 0:
            negative_losses.append(f"mechanical: {losses.mechanical_w:.1f} W")
        
        if negative_losses:
            return Warning(
                code=WarningCode.NEGATIVE_LOSSES,
                severity=SeverityLevel.ERROR,
                message=f"Negative losses detected: {', '.join(negative_losses)}",
                value=None,
                limit=None,
                units="W"
            )
        return None
    
    def check_xm_ratio(self, results, inputs) -> Optional[Warning]:
        """Check magnetizing reactance is realistic"""
        if not hasattr(inputs, 'circuit_inputs') or not inputs.circuit_inputs:
            return None
        
        circuit = inputs.circuit_inputs.circuit
        xl = circuit.x1_ohm + circuit.x2p_ohm
        xm = circuit.xm_ohm
        
        ratio = xm / xl
        min_ratio = 5.0  # Typical Xm should be > 5 * Xl
        
        if ratio < min_ratio:
            return Warning(
                code=WarningCode.XM_UNREALISTIC,
                severity=SeverityLevel.WARNING,
                message=f"Xm/Xl ratio ({ratio:.1f}) unusually low (expected > {min_ratio:.1f})",
                value=ratio,
                limit=min_ratio,
                units=""
            )
        return None
    
    # ========================================
    # SEVERITY DETERMINATION
    # ========================================
    
    def _severity_starting_current(self, value: float) -> SeverityLevel:
        """Determine severity based on how much limit is exceeded"""
        limit = self.limits.starting_current_max_pu
        if value > limit * 1.3:
            return SeverityLevel.ERROR
        elif value > limit * 1.15:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_current_density(self, value: float) -> SeverityLevel:
        limit = self.limits.current_density_max_a_mm2
        if value > limit * 1.2:
            return SeverityLevel.ERROR
        elif value > limit * 1.1:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_starting_torque(self, value: float) -> SeverityLevel:
        limit = self.limits.starting_torque_min_pu
        if value < limit * 0.7:
            return SeverityLevel.ERROR
        elif value < limit * 0.85:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_pullout_torque(self, value: float) -> SeverityLevel:
        limit = self.limits.pullout_torque_min_pu
        if value < limit * 0.8:
            return SeverityLevel.ERROR
        elif value < limit * 0.9:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_efficiency(self, value: float) -> SeverityLevel:
        limit = self.limits.efficiency_min_pct
        if value < limit - 5:
            return SeverityLevel.ERROR
        elif value < limit - 2:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_power_factor(self, value: float) -> SeverityLevel:
        limit = self.limits.power_factor_min
        if value < limit - 0.1:
            return SeverityLevel.ERROR
        elif value < limit - 0.05:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_rated_slip(self, value: float) -> SeverityLevel:
        limit = self.limits.rated_slip_max_pu
        if value > limit * 1.5:
            return SeverityLevel.ERROR
        elif value > limit * 1.2:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_tooth_flux(self, value: float) -> SeverityLevel:
        limit = self.limits.flux_density_tooth_max_t
        if value > limit * 1.15:
            return SeverityLevel.ERROR
        elif value > limit * 1.05:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_yoke_flux(self, value: float) -> SeverityLevel:
        limit = self.limits.flux_density_yoke_max_t
        if value > limit * 1.15:
            return SeverityLevel.ERROR
        elif value > limit * 1.05:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_fill_factor(self, value: float) -> SeverityLevel:
        limit = self.limits.fill_factor_max
        if value > limit * 1.2:
            return SeverityLevel.ERROR
        elif value > limit * 1.1:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    def _severity_airgap(self, value: float) -> SeverityLevel:
        limit = self.limits.airgap_min_mm
        if value < limit * 0.7:
            return SeverityLevel.ERROR
        elif value < limit * 0.85:
            return SeverityLevel.WARNING
        else:
            return SeverityLevel.INFO
    
    # ========================================
    # MAIN VALIDATION RUNNER
    # ========================================
    
    def validate(self, results, inputs, mode: str) -> List[Warning]:
        """
        Run all applicable validation checks.
        
        Args:
            results: RatedResults object
            inputs: Project inputs (circuit or design)
            mode: "circuit" or "design"
        
        Returns:
            List of Warning objects
        """
        self.warnings = []
        
        # Get all check methods
        check_methods = [
            self.check_starting_current_high,
            self.check_starting_current_low,
            self.check_starting_torque,
            self.check_pullout_torque,
            self.check_efficiency,
            self.check_power_factor,
            self.check_rated_slip,
            self.check_negative_losses,
        ]
        
        # Add circuit-specific checks
        if mode == "circuit":
            check_methods.append(self.check_xm_ratio)
        
        # Add design-specific checks
        if mode == "design":
            check_methods.extend([
                self.check_current_density,
                self.check_tooth_flux_density,
                self.check_yoke_flux_density,
                self.check_fill_factor,
                self.check_airgap,
            ])
        
        # Run all checks
        for check_method in check_methods:
            try:
                warning = check_method(results, inputs)
                if warning:
                    self.warnings.append(warning)
            except Exception as e:
                # Log error but don't fail validation
                print(f"Warning: Check {check_method.__name__} failed: {e}")
        
        return self.warnings
    
    def get_warnings_by_severity(self, severity: SeverityLevel) -> List[Warning]:
        """Filter warnings by severity"""
        return [w for w in self.warnings if w.severity == severity]
    
    def has_errors(self) -> bool:
        """Check if any errors present"""
        return any(w.severity == SeverityLevel.ERROR for w in self.warnings)
    
    def get_health_score(self) -> float:
        """
        Calculate design health score (0-100).
        100 = perfect, decreases with warnings/errors.
        """
        score = 100.0
        
        for warning in self.warnings:
            if warning.severity == SeverityLevel.ERROR:
                score -= 15
            elif warning.severity == SeverityLevel.WARNING:
                score -= 5
            elif warning.severity == SeverityLevel.INFO:
                score -= 1
        
        return max(0, score)


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

USAGE_EXAMPLE = """
# Example: Validate a motor design

from validation_rules import MotorValidator, LimitPresets

# Create validator with high efficiency limits
validator = MotorValidator(limits=LimitPresets.HIGH_EFFICIENCY)

# Run validation after solve
warnings = validator.validate(results, inputs, mode="circuit")

# Check results
print(f"Health Score: {validator.get_health_score():.0f}/100")
print(f"Errors: {len(validator.get_warnings_by_severity(SeverityLevel.ERROR))}")
print(f"Warnings: {len(validator.get_warnings_by_severity(SeverityLevel.WARNING))}")

# Display warnings
for warning in warnings:
    print(f"[{warning.severity.value.upper()}] {warning.message}")

# Block if errors
if validator.has_errors():
    print("❌ Design has critical errors - cannot proceed")
else:
    print("✓ Design passed validation")
"""

if __name__ == "__main__":
    print("=== Validation System Summary ===\n")
    
    print(f"Total Validation Rules: {len(VALIDATION_RULES)}\n")
    
    # Group by category
    categories = {}
    for rule in VALIDATION_RULES:
        categories.setdefault(rule.category, []).append(rule)
    
    for category, rules in categories.items():
        print(f"{category.upper()} ({len(rules)} rules):")
        for rule in rules:
            modes = "both" if "both" in rule.applies_to_mode else ", ".join(rule.applies_to_mode)
            print(f"  • {rule.name} [{modes}]")
        print()
    
    print("Limit Presets:")
    print("  • GENERAL_PURPOSE (default)")
    print("  • HIGH_EFFICIENCY (strict)")
    print("  • LOW_STARTING_CURRENT (for grid-friendly designs)")
    
    print("\n✓ Validation framework ready for implementation")
