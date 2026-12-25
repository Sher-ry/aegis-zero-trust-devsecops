package aegis.authz

import rego.v1

default allow := false

# Resource classification hierarchy (Bell-LaPadula inspired)
classification_level := {
    "public": 1,
    "internal": 2,
    "confidential": 3,
    "restricted": 4,
}

# Clearance level per role
role_clearance := {
    "auditor": 2,
    "operator": 3,
    "analyst": 3,
    "admin": 4,
}

# Risk score threshold from AI/ML engine
risk_acceptable if {
    input.risk_score < 0.75
}

# Source IP must not be quarantined by SOAR
ip_allowed if {
    not input.source_quarantined
}

# Read access: subject clearance >= resource classification (no read-up)
allow if {
    ip_allowed
    risk_acceptable
    input.action == "read"
    role_clearance[input.role] >= classification_level[input.classification]
    input.authenticated == true
}

# Write access to internal/confidential resources (Clark-Wilson constrained actions)
allow if {
    ip_allowed
    risk_acceptable
    input.action == "write"
    input.role in {"operator", "analyst", "admin"}
    role_clearance[input.role] >= classification_level[input.classification]
    input.authenticated == true
    input.csrf_valid == true
}

# Binary telemetry parsing endpoint allowed for operator, analyst, admin
allow if {
    ip_allowed
    risk_acceptable
    input.action == "parse_binary"
    input.role in {"operator", "analyst", "admin"}
    input.authenticated == true
}

# Administrative key rotation strictly requires admin role AND MFA claim
allow if {
    ip_allowed
    risk_acceptable
    input.action == "rotate_keys"
    input.role == "admin"
    input.mfa_verified == true
    input.authenticated == true
    input.csrf_valid == true
}

# Webhook SSRF check allowed for analyst and admin
allow if {
    ip_allowed
    risk_acceptable
    input.action == "verify_webhook"
    input.role in {"analyst", "admin"}
    input.authenticated == true
}

# AI scoring accessible to authenticated non-quarantined services/analysts
allow if {
    ip_allowed
    input.action == "ai_score"
    input.role in {"operator", "analyst", "admin", "auditor"}
    input.authenticated == true
}

deny_reasons contains "source_ip_quarantined" if {
    input.source_quarantined == true
}

deny_reasons contains "ai_risk_score_exceeded" if {
    input.risk_score >= 0.75
}

deny_reasons contains "mfa_required_for_admin_action" if {
    input.action == "rotate_keys"
    input.mfa_verified != true
}

deny_reasons contains "insufficient_clearance_blp" if {
    input.action in {"read", "write"}
    role_clearance[input.role] < classification_level[input.classification]
}

deny_reasons contains "csrf_token_missing_or_invalid" if {
    input.action in {"write", "rotate_keys"}
    input.csrf_valid != true
}
