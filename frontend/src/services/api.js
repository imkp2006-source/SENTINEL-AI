const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const REQUEST_TIMEOUT_MS = 8000;

async function fetchWithTimeout(url, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    return await fetch(url, {
      ...options,
      signal: controller.signal,
    });
  } catch (err) {
    if (err?.name === "AbortError") {
      throw new Error("Backend request timed out");
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
  }
}

async function parseErrorDetail(response) {
  let errorDetail = `Backend returned HTTP ${response.status}`;
  try {
    const errorData = await response.json();
    if (typeof errorData?.detail === "string") {
      errorDetail = errorData.detail;
    } else if (Array.isArray(errorData?.detail) && errorData.detail[0]?.msg) {
      errorDetail = errorData.detail[0].msg;
    }
  } catch {
    // Keep default HTTP status message if response body is not JSON.
  }
  return errorDetail;
}

/**
 * Normalize one incident object returned by FastAPI (/api/incidents)
 * into the camelCase shape expected by the React UI.
 */
function mapBackendIncident(item) {
  return {
    id: item.incident_id ?? item.id ?? "UNKNOWN",
    title: item.incident_type ?? item.title ?? "Untitled Incident",
    location: item.location_name ?? item.location ?? "Unknown location",
    description: item.description ?? "",
    latitude: item.latitude ?? null,
    longitude: item.longitude ?? null,
    severity: item.severity ?? "MODERATE",
    status: item.status ?? "UNVERIFIED",
    createdAt: item.created_at ?? item.reported_at ?? "",
    isSample: Boolean(item.is_sample),
    verificationOutcome: item.verification_outcome ?? null,
    verificationExplanation: item.verification_explanation ?? "",
    relatedIncidentIds: Array.isArray(item.related_incident_ids)
      ? item.related_incident_ids
      : [],
    verifiedAt: item.verified_at ?? null,
    riskScore: item.risk_score ?? null,
    riskLevel: item.risk_level ?? null,
    riskFactors: Array.isArray(item.risk_factors) ? item.risk_factors : [],
    agentStatus: item.agent_status ?? null,
    agentStatusMessage: item.agent_status_message ?? "",
    agentError: item.agent_error ?? "",
  };
}

/**
 * Fetch incidents from GET /api/incidents.
 * Expected backend payload:
 * { persistence_mode: string, note: string, count: number, incidents: [...] }
 */
export async function fetchIncidents() {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/incidents`);

  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }

  const data = await response.json();
  const rawIncidents = Array.isArray(data?.incidents) ? data.incidents : [];

  return {
    incidents: rawIncidents.map(mapBackendIncident),
    persistenceMode: data?.persistence_mode ?? "in_memory",
    note: data?.note ?? "",
  };
}

/**
 * Submit a citizen incident report to POST /api/incidents.
 */
export async function submitIncident(payload) {
  const response = await fetch(`${API_BASE_URL}/api/incidents`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }

  const created = await response.json();
  return mapBackendIncident(created);
}

/**
 * Run deterministic verification checks via POST /api/incidents/{incidentId}/verify.
 */
export async function verifyIncident(incidentId) {
  const response = await fetch(
    `${API_BASE_URL}/api/incidents/${encodeURIComponent(incidentId)}/verify`,
    {
      method: "POST",
    }
  );

  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }

  const data = await response.json();
  return {
    incidentId: data.incident_id,
    verificationStatus: data.verification_status,
    verificationOutcome: data.verification_outcome,
    explanation: data.explanation,
    relatedIncidentIds: Array.isArray(data.related_incident_ids)
      ? data.related_incident_ids
      : [],
    checksPassed: Array.isArray(data.checks_passed) ? data.checks_passed : [],
    flags: Array.isArray(data.flags) ? data.flags : [],
    incident: data.incident ? mapBackendIncident(data.incident) : null,
  };
}

/**
 * Trigger or retry the deterministic Agent Orchestrator for an incident.
 */
export async function orchestrateIncident(incidentId) {
  const response = await fetch(
    `${API_BASE_URL}/api/incidents/${encodeURIComponent(incidentId)}/orchestrate`,
    {
      method: "POST",
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  const data = await response.json();
  return {
    incidentId: data.incident_id,
    agentStatus: data.agent_status,
    progressionStopped: Boolean(data.progression_stopped),
    alreadyProcessed: Boolean(data.already_processed),
    recommendationId: data.recommendation_id ?? null,
    message: data.message ?? "",
    incident: data.incident ? mapBackendIncident(data.incident) : null,
  };
}

/**
 * Submit flood risk factors to POST /api/risk/analyze and return
 * the explainable risk score, level, factors, action, and disclaimer.
 */
export async function analyzeFloodRisk(payload) {
  const response = await fetch(`${API_BASE_URL}/api/risk/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }

  return response.json();
}

function mapRecommendation(item) {
  return {
    recommendationId: item.recommendation_id,
    incidentId: item.incident_id,
    incidentType: item.incident_type ?? "",
    locationName: item.location_name,
    isSampleIncident: Boolean(item.is_sample_incident),
    incidentSeverity: item.incident_severity,
    verificationStatus: item.verification_status,
    riskScore: item.risk_score ?? null,
    riskLevel: item.risk_level ?? null,
    priority: item.priority,
    recommendedAction: item.recommended_action ?? "",
    recommendedActions: Array.isArray(item.recommended_actions)
      ? item.recommended_actions
      : [],
    reason: item.reason ?? item.explanation ?? "",
    explanation: item.explanation ?? item.reason ?? "",
    evidence: Array.isArray(item.evidence)
      ? item.evidence
      : Array.isArray(item.evidence_used)
        ? item.evidence_used
        : [],
    evidenceUsed: Array.isArray(item.evidence_used)
      ? item.evidence_used
      : Array.isArray(item.evidence)
        ? item.evidence
        : [],
    confidence: item.confidence ?? item.confidence_level ?? "MODERATE",
    confidenceLevel: item.confidence_level ?? item.confidence ?? "MODERATE",
    requiresHumanApproval: Boolean(
      item.requires_human_approval ?? item.human_approval_required
    ),
    humanApprovalRequired: Boolean(
      item.human_approval_required ?? item.requires_human_approval
    ),
    eligibleForApproval: Boolean(item.eligible_for_approval),
    approvalBlockReason: item.approval_block_reason ?? "",
    actionStatus: item.action_status ?? "PENDING_APPROVAL",
    reviewerNote: item.reviewer_note ?? "",
    advisoryDisclaimer: item.advisory_disclaimer ?? "",
    createdAt: item.created_at ?? "",
    updatedAt: item.updated_at ?? "",
  };
}

/**
 * Fetch stored response recommendations from GET /api/response.
 */
export async function fetchRecommendations() {
  const response = await fetchWithTimeout(`${API_BASE_URL}/api/response`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  const data = await response.json();
  const rawList = Array.isArray(data?.recommendations)
    ? data.recommendations
    : [];
  return {
    recommendations: rawList.map(mapRecommendation),
    note: data?.note ?? "",
  };
}

/**
 * Generate a response recommendation via POST /api/response/recommend.
 */
export async function requestResponseRecommendation(payload) {
  const response = await fetch(`${API_BASE_URL}/api/response/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return mapRecommendation(await response.json());
}

/**
 * Approve a pending response recommendation via POST /api/response/{id}/approve.
 */
export async function approveRecommendation(recommendationId, reviewerNote = "") {
  const response = await fetch(
    `${API_BASE_URL}/api/response/${encodeURIComponent(recommendationId)}/approve`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(
        reviewerNote.trim() ? { reviewer_note: reviewerNote.trim() } : {}
      ),
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return mapRecommendation(await response.json());
}

/**
 * Reject a pending response recommendation via POST /api/response/{id}/reject.
 */
export async function rejectRecommendation(recommendationId, reviewerNote = "") {
  const response = await fetch(
    `${API_BASE_URL}/api/response/${encodeURIComponent(recommendationId)}/reject`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(
        reviewerNote.trim() ? { reviewer_note: reviewerNote.trim() } : {}
      ),
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return mapRecommendation(await response.json());
}

/**
 * Update execution status via PATCH /api/response/{id}/status.
 */
export async function updateRecommendationStatus(recommendationId, actionStatus) {
  const response = await fetch(
    `${API_BASE_URL}/api/response/${encodeURIComponent(recommendationId)}/status`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action_status: actionStatus }),
    }
  );
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  return mapRecommendation(await response.json());
}

/**
 * Fetch chronological activity timeline events for an incident.
 */
export async function fetchIncidentTimeline(incidentId) {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/api/incidents/${encodeURIComponent(incidentId)}/timeline`
  );
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response));
  }
  const data = await response.json();
  return {
    incidentId: data.incident_id,
    persistenceMode: data.persistence_mode ?? "in_memory",
    note: data.note ?? "",
    events: Array.isArray(data.events) ? data.events : [],
  };
}
