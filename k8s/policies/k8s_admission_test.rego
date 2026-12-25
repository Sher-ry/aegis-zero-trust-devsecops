package aegis.k8s.admission_test

import rego.v1
import data.aegis.k8s.admission

test_hardened_deployment_passes if {
    count(admission.deny) == 0 with input as {
        "kind": "Deployment",
        "spec": {
            "template": {
                "spec": {
                    "containers": [{
                        "name": "aegis-api",
                        "image": "ghcr.io/comsats-cyc386/aegis-api:1.0.0",
                        "securityContext": {
                            "readOnlyRootFilesystem": true,
                            "allowPrivilegeEscalation": false,
                            "capabilities": {"drop": ["ALL"]},
                        },
                    }]
                }
            }
        },
    }
}

test_insecure_deployment_blocked if {
    violations := admission.deny with input as {
        "kind": "Deployment",
        "spec": {
            "template": {
                "spec": {
                    "containers": [{
                        "name": "bad-app",
                        "image": "nginx:latest",
                        "securityContext": {
                            "readOnlyRootFilesystem": false,
                            "allowPrivilegeEscalation": true,
                            "capabilities": {"drop": []},
                        },
                    }]
                }
            }
        },
    }
    count(violations) == 4
}
