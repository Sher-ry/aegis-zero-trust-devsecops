-- IBM QRadar AQL Threat-Hunting & Correlation Queries for Aegis Platform

-- 1. High-severity web binary exploit probes in last 24 hours
SELECT UTF8(payload) AS raw_leef, sourceip, severity, "AegisMITRETechnique", "AegisBinarySignal"
FROM events
WHERE LOGSOURCENAME(logsourceid) = 'COMSATS-Aegis-ZeroTrustPlatform'
  AND QIDNAME(qid) = 'BINARY_EXPLOIT_BLOCKED'
  AND severity >= 8
LAST 24 HOURS;

-- 2. Credential stuffing sources (>= 5 failures within 60 seconds)
SELECT sourceip, COUNT(*) AS failure_count
FROM events
WHERE LOGSOURCENAME(logsourceid) = 'COMSATS-Aegis-ZeroTrustPlatform'
  AND QIDNAME(qid) = 'AUTH_FAILURE'
GROUP BY sourceip
HAVING failure_count >= 5
LAST 1 HOURS;

-- 3. Cloud metadata SSRF probes correlated with AI anomaly score
SELECT sourceip, username, "AegisAIScore", UTF8(payload)
FROM events
WHERE LOGSOURCENAME(logsourceid) = 'COMSATS-Aegis-ZeroTrustPlatform'
  AND (QIDNAME(qid) = 'SSRF_METADATA_BLOCKED' OR DOUBLE("AegisAIScore") >= 0.80)
LAST 6 HOURS;

-- 4. Unauthorized privilege escalation attempts denied by OPA
SELECT sourceip, COUNT(*) AS opa_denies, UNIQUECOUNT(username) AS users_targeted
FROM events
WHERE LOGSOURCENAME(logsourceid) = 'COMSATS-Aegis-ZeroTrustPlatform'
  AND QIDNAME(qid) = 'OPA_POLICY_DENY'
GROUP BY sourceip
ORDER BY opa_denies DESC
LAST 24 HOURS;
