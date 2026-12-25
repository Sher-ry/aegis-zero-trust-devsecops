package aegis.authz_test

import rego.v1
import data.aegis.authz

test_admin_rotate_with_mfa_allowed if {
    authz.allow with input as {
        "authenticated": true,
        "role": "admin",
        "action": "rotate_keys",
        "classification": "restricted",
        "mfa_verified": true,
        "csrf_valid": true,
        "source_quarantined": false,
        "risk_score": 0.12,
    }
}

test_admin_rotate_without_mfa_denied if {
    not authz.allow with input as {
        "authenticated": true,
        "role": "admin",
        "action": "rotate_keys",
        "classification": "restricted",
        "mfa_verified": false,
        "csrf_valid": true,
        "source_quarantined": false,
        "risk_score": 0.12,
    }
}

test_auditor_no_read_up_confidential if {
    not authz.allow with input as {
        "authenticated": true,
        "role": "auditor",
        "action": "read",
        "classification": "confidential",
        "mfa_verified": true,
        "csrf_valid": true,
        "source_quarantined": false,
        "risk_score": 0.10,
    }
}

test_analyst_read_confidential_allowed if {
    authz.allow with input as {
        "authenticated": true,
        "role": "analyst",
        "action": "read",
        "classification": "confidential",
        "mfa_verified": false,
        "csrf_valid": false,
        "source_quarantined": false,
        "risk_score": 0.25,
    }
}

test_high_risk_score_denied if {
    not authz.allow with input as {
        "authenticated": true,
        "role": "admin",
        "action": "read",
        "classification": "internal",
        "mfa_verified": true,
        "csrf_valid": true,
        "source_quarantined": false,
        "risk_score": 0.91,
    }
}

test_quarantined_ip_denied if {
    not authz.allow with input as {
        "authenticated": true,
        "role": "admin",
        "action": "read",
        "classification": "public",
        "mfa_verified": true,
        "csrf_valid": true,
        "source_quarantined": true,
        "risk_score": 0.05,
    }
}

test_write_without_csrf_denied if {
    not authz.allow with input as {
        "authenticated": true,
        "role": "operator",
        "action": "write",
        "classification": "internal",
        "mfa_verified": false,
        "csrf_valid": false,
        "source_quarantined": false,
        "risk_score": 0.15,
    }
}
