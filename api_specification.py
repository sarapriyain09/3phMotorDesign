"""
OpenAPI 3.0 Specification for 3-Phase Induction Motor Design SaaS API
Version: 1.0
Date: 2026-01-16

Complete REST API specification with all endpoints, schemas, auth, and error handling.
This is the contract between frontend and backend.
"""

API_SPECIFICATION = {
    "openapi": "3.0.3",
    "info": {
        "title": "Induction Motor Design API",
        "version": "1.0.0",
        "description": """
Professional SaaS API for 3-phase induction motor design and analysis.

**Features:**
- Circuit Mode: Direct equivalent circuit input
- Design Mode: Geometry and winding input with automatic circuit derivation
- Performance curves: Torque-speed, current-speed, efficiency-load
- PDF report generation
- Project management and versioning
- Usage-based credit system

**Authentication:**
All endpoints (except auth endpoints) require Bearer token authentication.

**Rate Limiting:**
Based on credit system - each computational endpoint consumes credits.

**Versioning:**
API is versioned via URL path (/v1/...). Breaking changes will increment version.
        """,
        "contact": {
            "name": "API Support",
            "email": "support@motordesign.example.com"
        },
        "license": {
            "name": "Proprietary"
        }
    },
    
    "servers": [
        {
            "url": "https://api.motordesign.example.com/v1",
            "description": "Production server"
        },
        {
            "url": "https://staging-api.motordesign.example.com/v1",
            "description": "Staging server"
        },
        {
            "url": "http://localhost:8000/v1",
            "description": "Local development"
        }
    ],
    
    "tags": [
        {
            "name": "auth",
            "description": "Authentication and user management"
        },
        {
            "name": "solve",
            "description": "Motor design solving (rated point calculation)"
        },
        {
            "name": "curves",
            "description": "Performance curve generation"
        },
        {
            "name": "reports",
            "description": "PDF report generation"
        },
        {
            "name": "projects",
            "description": "Project CRUD operations"
        },
        {
            "name": "usage",
            "description": "Usage statistics and credits"
        },
        {
            "name": "billing",
            "description": "Subscription and billing (Stripe integration)"
        },
        {
            "name": "presets",
            "description": "Standard frames and material libraries"
        }
    ],
    
    "paths": {
        # ============================================================================
        # AUTH ENDPOINTS
        # ============================================================================
        "/auth/register": {
            "post": {
                "tags": ["auth"],
                "summary": "Register new user",
                "description": "Create a new user account with email and password",
                "operationId": "registerUser",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/UserRegisterRequest"}
                        }
                    }
                },
                "responses": {
                    "201": {
                        "description": "User created successfully",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/TokenResponse"}
                            }
                        }
                    },
                    "400": {
                        "description": "Invalid input or email already exists",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/APIError"}
                            }
                        }
                    }
                }
            }
        },
        
        "/auth/login": {
            "post": {
                "tags": ["auth"],
                "summary": "Login user",
                "description": "Authenticate user and receive JWT token",
                "operationId": "loginUser",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/UserLoginRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Login successful",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/TokenResponse"}
                            }
                        }
                    },
                    "401": {
                        "description": "Invalid credentials",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/APIError"}
                            }
                        }
                    }
                }
            }
        },
        
        "/auth/me": {
            "get": {
                "tags": ["auth"],
                "summary": "Get current user profile",
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {
                        "description": "User profile",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UserProfileResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        # ============================================================================
        # SOLVE ENDPOINT
        # ============================================================================
        "/solve": {
            "post": {
                "tags": ["solve"],
                "summary": "Solve motor design (rated point)",
                "description": """
Compute rated performance for induction motor.

**Circuit Mode**: Uses provided equivalent circuit parameters.
**Design Mode**: Derives equivalent circuit from geometry/winding, then computes performance.

Returns rated results plus optional starting and pull-out performance.
Consumes 1 credit per call.
                """,
                "operationId": "solveMotor",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/SolveRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Solution computed successfully",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/SolveResponse"}
                            }
                        }
                    },
                    "400": {
                        "description": "Invalid input parameters",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/APIError"}
                            }
                        }
                    },
                    "402": {
                        "description": "Insufficient credits",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/APIError"}
                            }
                        }
                    },
                    "500": {
                        "description": "Computation failed",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/APIError"}
                            }
                        }
                    }
                }
            }
        },
        
        # ============================================================================
        # CURVE ENDPOINTS
        # ============================================================================
        "/curves/torque-speed": {
            "post": {
                "tags": ["curves"],
                "summary": "Generate torque-speed curve",
                "description": "Compute torque vs speed characteristic. Consumes 1 credit.",
                "operationId": "getTorqueSpeedCurve",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/TorqueSpeedRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Curve generated",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/TorqueSpeedResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        "/curves/current-speed": {
            "post": {
                "tags": ["curves"],
                "summary": "Generate current-speed curve",
                "description": "Compute current vs speed characteristic. Consumes 1 credit.",
                "operationId": "getCurrentSpeedCurve",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/CurrentSpeedRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Curve generated",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/CurrentSpeedResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        "/curves/efficiency-load": {
            "post": {
                "tags": ["curves"],
                "summary": "Generate efficiency vs load curve",
                "description": "Compute efficiency and power factor vs load. Consumes 1 credit.",
                "operationId": "getEfficiencyLoadCurve",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/EfficiencyLoadRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Curves generated",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/EfficiencyLoadResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        # ============================================================================
        # REPORT ENDPOINT
        # ============================================================================
        "/reports/pdf": {
            "post": {
                "tags": ["reports"],
                "summary": "Generate PDF report",
                "description": """
Generate professional PDF report for motor design.
Includes all results, curves, warnings, and assumptions.
Consumes 2 credits.
                """,
                "operationId": "generatePDFReport",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ReportRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Report generated",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ReportResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        # ============================================================================
        # PROJECT ENDPOINTS
        # ============================================================================
        "/projects": {
            "get": {
                "tags": ["projects"],
                "summary": "List user's projects",
                "description": "Get paginated list of user's saved projects",
                "operationId": "listProjects",
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {
                        "name": "page",
                        "in": "query",
                        "schema": {"type": "integer", "default": 1}
                    },
                    {
                        "name": "page_size",
                        "in": "query",
                        "schema": {"type": "integer", "default": 20, "maximum": 100}
                    },
                    {
                        "name": "mode",
                        "in": "query",
                        "schema": {"type": "string", "enum": ["circuit", "design"]}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Projects list",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ProjectListResponse"}
                            }
                        }
                    }
                }
            },
            "post": {
                "tags": ["projects"],
                "summary": "Create new project",
                "description": "Save a new motor design project",
                "operationId": "createProject",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ProjectCreateRequest"}
                        }
                    }
                },
                "responses": {
                    "201": {
                        "description": "Project created",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ProjectResponse"}
                            }
                        }
                    },
                    "403": {
                        "description": "Project limit reached for plan"
                    }
                }
            }
        },
        
        "/projects/{project_id}": {
            "get": {
                "tags": ["projects"],
                "summary": "Get project by ID",
                "operationId": "getProject",
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {
                        "name": "project_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Project data",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ProjectResponse"}
                            }
                        }
                    },
                    "404": {"description": "Project not found"}
                }
            },
            "put": {
                "tags": ["projects"],
                "summary": "Update project",
                "operationId": "updateProject",
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {
                        "name": "project_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"}
                    }
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/ProjectUpdateRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Project updated",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ProjectResponse"}
                            }
                        }
                    }
                }
            },
            "delete": {
                "tags": ["projects"],
                "summary": "Delete project",
                "operationId": "deleteProject",
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {
                        "name": "project_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"}
                    }
                ],
                "responses": {
                    "204": {"description": "Project deleted"}
                }
            }
        },
        
        "/projects/{project_id}/export": {
            "get": {
                "tags": ["projects"],
                "summary": "Export project as JSON",
                "operationId": "exportProject",
                "security": [{"BearerAuth": []}],
                "parameters": [
                    {
                        "name": "project_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Project JSON",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Project"}
                            }
                        }
                    }
                }
            }
        },
        
        # ============================================================================
        # USAGE ENDPOINT
        # ============================================================================
        "/usage": {
            "get": {
                "tags": ["usage"],
                "summary": "Get usage statistics",
                "description": "Get current month's credit usage and breakdown",
                "operationId": "getUsageStats",
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {
                        "description": "Usage statistics",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/UsageStatsResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        # ============================================================================
        # BILLING ENDPOINTS
        # ============================================================================
        "/billing/plans": {
            "get": {
                "tags": ["billing"],
                "summary": "List available subscription plans",
                "operationId": "listPlans",
                "responses": {
                    "200": {
                        "description": "Available plans",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "array",
                                    "items": {"$ref": "#/components/schemas/SubscriptionPlan"}
                                }
                            }
                        }
                    }
                }
            }
        },
        
        "/billing/checkout": {
            "post": {
                "tags": ["billing"],
                "summary": "Create Stripe checkout session",
                "description": "Start subscription purchase flow",
                "operationId": "createCheckoutSession",
                "security": [{"BearerAuth": []}],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/CheckoutSessionRequest"}
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Checkout session created",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/CheckoutSessionResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        "/billing/subscription": {
            "get": {
                "tags": ["billing"],
                "summary": "Get current subscription status",
                "operationId": "getSubscriptionStatus",
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {
                        "description": "Subscription status",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/SubscriptionStatusResponse"}
                            }
                        }
                    }
                }
            }
        },
        
        "/billing/webhook": {
            "post": {
                "tags": ["billing"],
                "summary": "Stripe webhook handler",
                "description": "Internal endpoint for Stripe events (secured by webhook signature)",
                "operationId": "handleStripeWebhook",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"type": "object"}
                        }
                    }
                },
                "responses": {
                    "200": {"description": "Webhook processed"}
                }
            }
        },
        
        # ============================================================================
        # PRESETS ENDPOINT
        # ============================================================================
        "/presets": {
            "get": {
                "tags": ["presets"],
                "summary": "Get standard presets library",
                "description": "Get library of IEC frames, materials, slot/pole combinations",
                "operationId": "getPresets",
                "security": [{"BearerAuth": []}],
                "responses": {
                    "200": {
                        "description": "Presets library",
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/PresetsListResponse"}
                            }
                        }
                    }
                }
            }
        }
    },
    
    # ============================================================================
    # COMPONENTS (schemas, security, etc.)
    # ============================================================================
    "components": {
        "securitySchemes": {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "JWT token obtained from /auth/login or /auth/register"
            }
        },
        
        "schemas": {
            # Note: In actual OpenAPI YAML, these would be full schema definitions.
            # Since we already have Pydantic models, we reference them here.
            # In implementation, use pydantic.schema_json_of() to auto-generate.
            
            "APIError": {
                "type": "object",
                "properties": {
                    "error": {"type": "string"},
                    "message": {"type": "string"},
                    "details": {"type": "object"},
                    "timestamp": {"type": "string", "format": "date-time"}
                }
            },
            
            # Auth schemas
            "UserRegisterRequest": {"$ref": "api_schemas.UserRegisterRequest"},
            "UserLoginRequest": {"$ref": "api_schemas.UserLoginRequest"},
            "TokenResponse": {"$ref": "api_schemas.TokenResponse"},
            "UserProfileResponse": {"$ref": "api_schemas.UserProfileResponse"},
            
            # Solve schemas
            "SolveRequest": {"$ref": "api_schemas.SolveRequest"},
            "SolveResponse": {"$ref": "api_schemas.SolveResponse"},
            
            # Curve schemas
            "TorqueSpeedRequest": {"$ref": "api_schemas.TorqueSpeedRequest"},
            "TorqueSpeedResponse": {"$ref": "api_schemas.TorqueSpeedResponse"},
            "CurrentSpeedRequest": {"$ref": "api_schemas.CurrentSpeedRequest"},
            "CurrentSpeedResponse": {"$ref": "api_schemas.CurrentSpeedResponse"},
            "EfficiencyLoadRequest": {"$ref": "api_schemas.EfficiencyLoadRequest"},
            "EfficiencyLoadResponse": {"$ref": "api_schemas.EfficiencyLoadResponse"},
            
            # Report schemas
            "ReportRequest": {"$ref": "api_schemas.ReportRequest"},
            "ReportResponse": {"$ref": "api_schemas.ReportResponse"},
            
            # Project schemas
            "Project": {"$ref": "schemas.Project"},
            "ProjectCreateRequest": {"$ref": "api_schemas.ProjectCreateRequest"},
            "ProjectUpdateRequest": {"$ref": "api_schemas.ProjectUpdateRequest"},
            "ProjectResponse": {"$ref": "api_schemas.ProjectResponse"},
            "ProjectListResponse": {"$ref": "api_schemas.ProjectListResponse"},
            
            # Usage & Billing
            "UsageStatsResponse": {"$ref": "api_schemas.UsageStatsResponse"},
            "SubscriptionPlan": {"$ref": "api_schemas.SubscriptionPlan"},
            "CheckoutSessionRequest": {"$ref": "api_schemas.CheckoutSessionRequest"},
            "CheckoutSessionResponse": {"$ref": "api_schemas.CheckoutSessionResponse"},
            "SubscriptionStatusResponse": {"$ref": "api_schemas.SubscriptionStatusResponse"},
            
            # Presets
            "PresetsListResponse": {"$ref": "api_schemas.PresetsListResponse"}
        }
    }
}


# ============================================================================
# ERROR CODES REFERENCE
# ============================================================================

ERROR_CODES = {
    # Authentication errors (401)
    "INVALID_CREDENTIALS": "Invalid email or password",
    "TOKEN_EXPIRED": "JWT token has expired",
    "TOKEN_INVALID": "JWT token is invalid",
    "EMAIL_NOT_VERIFIED": "Email address not verified",
    
    # Authorization errors (403)
    "INSUFFICIENT_PERMISSIONS": "User does not have required permissions",
    "PROJECT_LIMIT_REACHED": "Maximum number of projects reached for plan",
    "FEATURE_NOT_AVAILABLE": "Feature not available on current plan",
    
    # Validation errors (400)
    "VALIDATION_ERROR": "Input validation failed",
    "INVALID_MODE": "Invalid mode specified",
    "MISSING_INPUTS": "Required inputs missing for mode",
    "INCONSISTENT_GEOMETRY": "Geometric parameters are inconsistent",
    "UNREALISTIC_PARAMETERS": "Parameters outside realistic range",
    
    # Credit errors (402)
    "INSUFFICIENT_CREDITS": "Not enough credits to perform operation",
    "CREDITS_EXHAUSTED": "Monthly credit limit exhausted",
    
    # Resource errors (404)
    "PROJECT_NOT_FOUND": "Project not found",
    "USER_NOT_FOUND": "User not found",
    
    # Computation errors (500)
    "COMPUTATION_FAILED": "Motor design computation failed",
    "CONVERGENCE_FAILED": "Iterative solver did not converge",
    "NUMERICAL_INSTABILITY": "Numerical instability detected",
    "REPORT_GENERATION_FAILED": "PDF report generation failed",
    
    # Rate limiting (429)
    "RATE_LIMIT_EXCEEDED": "Too many requests, please slow down",
    
    # Server errors (503)
    "SERVICE_UNAVAILABLE": "Service temporarily unavailable",
    "MAINTENANCE_MODE": "System under maintenance"
}


# ============================================================================
# CREDIT COSTS
# ============================================================================

CREDIT_COSTS = {
    "/v1/solve": 1,
    "/v1/curves/torque-speed": 1,
    "/v1/curves/current-speed": 1,
    "/v1/curves/efficiency-load": 1,
    "/v1/reports/pdf": 2,
    
    # No credits for these
    "/v1/projects": 0,
    "/v1/usage": 0,
    "/v1/presets": 0
}


# ============================================================================
# SUBSCRIPTION PLANS
# ============================================================================

SUBSCRIPTION_PLANS = {
    "free": {
        "plan_id": "free",
        "name": "Free",
        "price_monthly_usd": 0,
        "credits_per_month": 10,
        "max_projects": 3,
        "features": [
            "Basic solve",
            "Torque-speed curve",
            "3 saved projects",
            "JSON export"
        ]
    },
    "pro": {
        "plan_id": "pro",
        "name": "Professional",
        "price_monthly_usd": 49,
        "credits_per_month": 200,
        "max_projects": 100,
        "features": [
            "Full solve (starting + pullout)",
            "All performance curves",
            "PDF reports",
            "100 saved projects",
            "Design Mode (geometry input)",
            "Priority support"
        ]
    },
    "enterprise": {
        "plan_id": "enterprise",
        "name": "Enterprise",
        "price_monthly_usd": 299,
        "credits_per_month": -1,  # Unlimited
        "max_projects": -1,  # Unlimited
        "features": [
            "Unlimited solves",
            "Unlimited projects",
            "API access",
            "Team workspace",
            "Custom branding on reports",
            "Dedicated support",
            "SLA guarantee"
        ]
    }
}


# ============================================================================
# RATE LIMITING
# ============================================================================

RATE_LIMITS = {
    "free": {
        "requests_per_minute": 10,
        "requests_per_hour": 100
    },
    "pro": {
        "requests_per_minute": 60,
        "requests_per_hour": 1000
    },
    "enterprise": {
        "requests_per_minute": -1,  # Unlimited
        "requests_per_hour": -1
    }
}


# ============================================================================
# EXAMPLE USAGE
# ============================================================================

EXAMPLE_WORKFLOWS = """
# Example 1: Circuit Mode - Quick solve

POST /v1/solve
Authorization: Bearer <token>

{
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
  "compute_starting_performance": true
}

Response: SolveResponse with results, warnings, credits_used=1

---

# Example 2: Generate full workflow (solve + curves + report)

# Step 1: Solve
POST /v1/solve -> get results

# Step 2: Get curves in parallel (recommended)
POST /v1/curves/torque-speed &
POST /v1/curves/current-speed &
POST /v1/curves/efficiency-load &
wait

# Step 3: Save project
POST /v1/projects
{
  "name": "55kW 4P Motor v1",
  "mode": "circuit",
  "rated": {...},
  "circuit_inputs": {...}
}
-> project_id

# Step 4: Generate report
POST /v1/reports/pdf
{
  "project_id": "proj_abc123",
  "include_curves": true
}
-> PDF URL

Total credits: 1 (solve) + 3 (curves) + 2 (report) = 6 credits

---

# Example 3: Design Mode workflow

POST /v1/solve
{
  "mode": "design",
  "rated": {
    "frequency_hz": 50,
    "voltage_ll_v": 400,
    "power_kw": 55,
    "poles": 4
  },
  "design_inputs": {
    "geometry": {
      "stator_id_mm": 180,
      "rotor_od_mm": 178,
      "stack_length_mm": 220,
      "airgap_mm": 1.0,
      "stator_slots": 48,
      "rotor_slots": 40
    },
    "winding": {
      "spp": 4,
      "turns_per_phase": 72,
      "parallel_paths": 2,
      "coil_pitch_slots": 10,
      "conductor_area_mm2": 3.5,
      "fill_factor": 0.45
    }
  }
}

Response includes:
- derived.equivalent_circuit (computed from geometry)
- results (same as circuit mode)
- warnings (including design-specific: current density, flux density)
"""

if __name__ == "__main__":
    # To export as YAML (for use with Swagger/OpenAPI tools):
    import yaml
    import json
    
    print("=== API Specification Summary ===\n")
    print(f"API Version: {API_SPECIFICATION['info']['version']}")
    print(f"Base URL: {API_SPECIFICATION['servers'][0]['url']}")
    print(f"\nEndpoints: {len(API_SPECIFICATION['paths'])}")
    print(f"Error Codes: {len(ERROR_CODES)}")
    print(f"Subscription Plans: {len(SUBSCRIPTION_PLANS)}")
    
    print("\n=== Endpoints ===")
    for path, methods in API_SPECIFICATION['paths'].items():
        for method in methods.keys():
            print(f"  {method.upper():6} {path}")
    
    print("\n=== Credit Costs ===")
    for endpoint, credits in CREDIT_COSTS.items():
        print(f"  {endpoint:40} {credits} credits")
    
    print("\n=== Subscription Plans ===")
    for plan_id, plan in SUBSCRIPTION_PLANS.items():
        print(f"  {plan['name']:15} ${plan['price_monthly_usd']:6.2f}/mo  "
              f"{plan['credits_per_month']:4} credits  "
              f"{plan['max_projects']:4} projects")
    
    # Export to file
    print("\n✓ Save this file and run to export OpenAPI YAML for Swagger UI")
