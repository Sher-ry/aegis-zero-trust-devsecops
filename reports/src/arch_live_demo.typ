#let arch_manual = read("/docs/05_Arch_Linux_Manual_Defense.md")
#let arch_manual_url = "https://github.com/Sher-ry/aegis-zero-trust-devsecops/blob/main/docs/05_Arch_Linux_Manual_Defense.md"
#set text(size: 10pt)

// Use the same command text in the report and the GitHub walkthrough.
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
= Manual Live Defense on Arch Linux

This walkthrough starts the existing lab after a reboot. It uses the configured workspace, Docker images, kind cluster, certificates, Terraform state, and `runtime/admission/` fixtures. The #link(arch_manual_url)[Arch Linux walkthrough on GitHub] provides copyable commands, including long lines that wrap in print.

== Bash, Docker, kind, and Terraform Startup

Start about ten minutes before the defense. Keep the same terminal open throughout. From Fish, run `bash` by itself and press Enter.

#arch_command("open-bash")
#arch_command("start-docker")

If the Docker socket returns *permission denied*, restore access for your workstation account.

#arch_command("docker-access")

Start the existing kind node and Vault. Wait for `condition met`.

#arch_command("start-kind-vault")

Apply Terraform with the existing local state. If prompted, check for *0 to destroy*, type `yes`, and press Enter. Wait for *Apply complete*.

#arch_command("apply-terraform")

#pagebreak()
== Service Startup, Grafana, and Scan Preparation

Start Compose and Falco, wait for both Kubernetes deployments, and define the API URL and CA path in the same Bash terminal.

#arch_command("start-services")

+ Open the #link("http://127.0.0.1:13000/d/aegis-secops-main/aegis-zero-trust-security-and-siem-overview")[Aegis dashboard].
+ If prompted, enter `admin` and the local Grafana password, then click *Log in*. To look up the password, open a separate terminal in the project folder, run the command below, and close that terminal before sharing.
+ Leave the dashboard tab open and return to the demo terminal.

#arch_command("grafana-password")

Run the passive ZAP baseline, Hadolint, and both image scans. Wait for *Automation plan succeeded* and for both Trivy commands to finish. The scan files are saved in `runtime/manual-demo/`.

#arch_command("prepare-scans")

#pagebreak()
== Platform Health and Access Decisions (Minutes 0--3)

*Minute 0--1.* Share the terminal and show the gateway health and Kubernetes Pods.

#arch_command("live-health")

Point to `vault_mode`, `redis_mode`, `kafka_mode`, and `opa_last_engine`. Show the two API Pods and the worker, each *1/1 Ready*.

*Minute 1--3.* Make the anonymous ledger request. Explain that *HTTP 401* is the expected result without an authentication token.

#arch_command("anonymous-ledger")

Run this next line by itself. Type the local demo auditor password at the hidden prompt and press Enter. The demo credential is in the auditor account definition in `src/services/app.py`.

#arch_command("auditor-prompt")
#arch_command("auditor-login")

Show *Signed in as auditor*. Reuse that session to read both classifications.

#arch_command("ledger-reads")

Point to *HTTP 200* for the internal record and *HTTP 403* for the restricted record. Explain that OPA denied the restricted read for the same auditor.

#pagebreak()
== Loki and Kubernetes Admission (Minutes 3--5)

*Minute 3--4.* Follow the denial in Grafana.

+ Switch to the *Aegis dashboard*, click the blue refresh arrow, and point to *OPA Policy Denials*.
+ Click *Explore* in the left sidebar and select *Loki* as the data source.
+ Click *Code* next to *Builder*. Click inside the editor, press *Ctrl+A*, and replace the entire query with the line below. Keep *Code* selected.
+ Click the clock, choose *Last 15 minutes*, and click the blue circular arrow. Scroll to *Logs*. Wait five seconds and rerun the query if the records are still arriving.

#arch_command("loki-query")

Show the gateway's newest `OPA_POLICY_DENY` record and the worker's `AI_STREAM_SCORED` record containing `event=OPA_POLICY_DENY`. Explain that the gateway publishes to Kafka, the worker scores the event, and Promtail forwards the records to Loki.

*Minute 4--5.* Return to the terminal and run each admission check separately. The API server evaluates each request without creating the test workload.

#arch_command("check-pss")
Point to *violates PodSecurity*.

#arch_command("check-kyverno")
Point to *aegis-require-run-as-nonroot*.

#arch_command("check-gatekeeper")
Point to *aegis-restricted-pod-policy*.

#pagebreak()
== Terraform, Falco, and Scan Results (Minutes 5--7)

*Minute 5--6.* Show *Apply complete*, `aegis-prod`, and `aegis-dek` from the saved Terraform output.

#arch_command("show-terraform")

Run the harmless Falco canary. If the alert has not appeared, wait a few seconds and repeat only the `docker logs` command. Point to *Critical* and *Shell Spawned in Aegis Container*.

#arch_command("show-falco")

*Minute 6--7.* Show the actual ZAP and Trivy findings from the current run. Copy the long Trivy summary command from the #link(arch_manual_url)[GitHub walkthrough] to preserve its line breaks.

#arch_command("show-scans")

The earlier run reported one informational ZAP alert type and 53 High, 0 Critical, and 0 listed fixes per image.

== After the Defense

Remove the temporary auditor session and stop the lab services.

#arch_command("stop-lab")
