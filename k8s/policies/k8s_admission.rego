package aegis.k8s.admission

import rego.v1

deny contains msg if {
    input.kind == "Deployment"
    some c in input.spec.template.spec.containers
    not c.securityContext.readOnlyRootFilesystem
    msg := sprintf("Container %s must enable readOnlyRootFilesystem", [c.name])
}

deny contains msg if {
    input.kind == "Deployment"
    some c in input.spec.template.spec.containers
    c.securityContext.allowPrivilegeEscalation != false
    msg := sprintf("Container %s must set allowPrivilegeEscalation=false", [c.name])
}

deny contains msg if {
    input.kind == "Deployment"
    some c in input.spec.template.spec.containers
    not "ALL" in c.securityContext.capabilities.drop
    msg := sprintf("Container %s must drop ALL capabilities", [c.name])
}

deny contains msg if {
    input.kind == "Deployment"
    some c in input.spec.template.spec.containers
    endswith(c.image, ":latest")
    msg := sprintf("Container %s must not use :latest tag", [c.name])
}
