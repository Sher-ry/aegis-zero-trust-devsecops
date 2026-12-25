#let arch_manual = read("/docs/05_Arch_Linux_Manual_Defense.md")
#let arch_manual_url = "https://github.com/Sher-ry/aegis-zero-trust-devsecops/blob/main/docs/05_Arch_Linux_Manual_Defense.md"
#set text(size: 10pt)

// Use the same command text in the report and the GitHub runbook.
#let arch_command(name) = {
  let marker = "<!-- command: " + name + " -->"
  let snippet = arch_manual.match(regex("(?ms)^" + marker + "\n\n```(?:bash|logql)\n(.*?)\n```$"))
  assert(snippet != none, message: "Missing Arch Linux command block " + name)
  let lines = snippet.captures.first().split("\n")
  block(
    width: 100%,
    fill: luma(246),
    stroke: 0.45pt + luma(195),
    inset: 7pt,
    [
      #set text(size: 8.5pt, font: ("Liberation Mono", "DejaVu Sans Mono"))
      #set par(justify: false, leading: 0.42em, spacing: 0pt)
      #for (index, line) in lines.enumerate() {
        if index > 0 { linebreak() }
        text(line)
      }
    ],
  )
}

#pagebreak()
= Arch Linux Deployment and Verification

This runbook assumes a configured Arch Linux workstation with existing Docker images, a kind cluster, certificates, Terraform state, and `runtime/admission/` fixtures. The #link(arch_manual_url)[GitHub runbook] provides the command text for lines that wrap in print.

== Docker and Infrastructure Provisioning

From Fish, enter Bash and use the same shell session for the remaining commands.

#arch_command("open-bash")
#arch_command("start-docker")

If the Docker socket returns *permission denied*, restore access for your workstation account.

#arch_command("docker-access")

The following commands start the existing kind node and Vault and wait for node readiness.

#arch_command("start-kind-vault")

Terraform uses the existing local state. Approve the apply only if the plan reports *0 to destroy*. The apply result is saved in `runtime/manual-demo/terraform.txt`.

#arch_command("apply-terraform")

#pagebreak()
== Compose Services and Scans

The following commands start Compose and Falco, check both deployments, and set the API URL and certificate path.

#arch_command("start-services")

The #link("http://127.0.0.1:13000/d/aegis-secops-main/aegis-zero-trust-security-and-siem-overview")[Grafana dashboard] uses the `admin` account and the password in the local Compose environment file.

#arch_command("grafana-password")

ZAP uses the passive automation plan. Hadolint checks both Dockerfiles. Trivy scans both local images against its cached database. The scan files are saved in `runtime/manual-demo/`.

#arch_command("prepare-scans")

#pagebreak()
== Gateway Health, Access Control, and Loki

The health endpoint reports the live integration modes. In `aegis-prod`, two API pods and one worker pod should each be `1/1` Ready.

#arch_command("live-health")

An unauthenticated ledger request returns HTTP `401`.

#arch_command("anonymous-ledger")

Run the hidden password prompt separately before submitting the login request. The credential is defined in the demo auditor account in `src/services/app.py`.

#arch_command("auditor-prompt")
#arch_command("auditor-login")

The auditor session receives HTTP `200` for the internal read and HTTP `403` for the restricted read under the OPA policy.

#arch_command("ledger-reads")

In Grafana *Explore*, select *Loki* and *Code* mode, set the range to *Last 15 minutes*, and run the query. The expected matches are `OPA_POLICY_DENY` and the worker's `AI_STREAM_SCORED` with `event=OPA_POLICY_DENY`.

#arch_command("loki-query")

#pagebreak()
== Admission and Runtime Verification

The server-side dry runs are expected to return policy denials from PSS, Kyverno, and Gatekeeper.

#arch_command("check-pss")
#arch_command("check-kyverno")
#arch_command("check-gatekeeper")

The saved Terraform output contains the apply summary, namespace, Vault policy, and Transit key.

#arch_command("show-terraform")

The no-op shell canary is expected to produce the Falco event `Shell Spawned in Aegis Container` at `Critical` priority.

#arch_command("show-falco")

The following commands summarize the ZAP and Trivy reports. The long Trivy query is copyable from the #link(arch_manual_url)[GitHub runbook].

#arch_command("show-scans")

== Shutdown

Remove the temporary auditor session and stop the lab services.

#arch_command("stop-lab")
