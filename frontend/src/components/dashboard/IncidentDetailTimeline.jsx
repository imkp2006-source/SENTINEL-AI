import AgentStatusBadge from "./AgentStatusBadge";
import WorkflowStepper from "./WorkflowStepper";

function formatEventTime(value) {
  if (!value) return "Unknown time";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function IncidentDetailTimeline({
  incident,
  recommendation,
  riskAssessment = null,
  timelineEvents = [],
  timelineLoading = false,
  timelineError = "",
  verifyError = "",
  usingFallback = false,
  onVerifyIncident,
  verifyingId = "",
  onOrchestrateIncident,
  orchestratingId = "",
  onNavigateTab,
}) {
  if (!incident) {
    return (
      <div className="panel inspector-panel" aria-label="Incident Inspector">
        <div className="panel-header">
          <div className="panel-title-group">
            <h2 className="panel-title">INCIDENT INSPECTOR &amp; WORKFLOW</h2>
            <p className="panel-subtitle">Select an incident from the queue or map to inspect</p>
          </div>
        </div>
        <div className="inspector-empty-state">
          <div className="empty-radar-icon" aria-hidden="true">📡</div>
          <p className="empty-title">No Incident Selected</p>
          <p className="empty-subtitle">
            Click on any map marker or queue card to inspect verification checks, assess risk, and approve response actions.
          </p>
        </div>
      </div>
    );
  }

  const severityClass = (incident.severity || "MODERATE").toLowerCase();
  const isVerified = incident.status === "VERIFIED";
  const riskScore = incident.riskScore ?? recommendation?.riskScore ?? riskAssessment?.risk_score;
  const riskLevel = incident.riskLevel ?? recommendation?.riskLevel ?? riskAssessment?.risk_level;

  return (
    <div className="panel inspector-panel" aria-label={`Inspector for ${incident.id}`}>
      <div className="panel-header">
        <div className="panel-title-group">
          <div className="inspector-id-row">
            <span className="inspector-id-tag">{incident.id}</span>
            <span className={`badge badge--severity-${severityClass}`}>{incident.severity}</span>
            <span className={`badge ${isVerified ? "badge--verified" : "badge--unverified"}`}>
              {isVerified ? "✓ Verified" : "⏳ Unverified"}
            </span>
            {incident.isSample && <span className="sample-badge">DEMO INCIDENT</span>}
          </div>
          <h2 className="panel-title">{incident.title}</h2>
          <p className="inspector-meta-row">
            <span>📍 {incident.location}</span>
            {incident.latitude !== null && incident.longitude !== null && (
              <span className="coord-tag">
                [{Number(incident.latitude).toFixed(4)}, {Number(incident.longitude).toFixed(4)}]
              </span>
            )}
            <span>· Reported {formatEventTime(incident.createdAt)}</span>
          </p>
        </div>

        <div className="inspector-actions">
          {incident.status === "UNVERIFIED" && !usingFallback && onVerifyIncident && (
            <button
              type="button"
              className="action-btn action-btn--secondary"
              disabled={Boolean(verifyingId)}
              onClick={() => onVerifyIncident(incident.id)}
            >
              {verifyingId === incident.id ? "Verifying..." : "⚡ Run Verification"}
            </button>
          )}

          {!usingFallback && onOrchestrateIncident && (
            <button
              type="button"
              className="action-btn action-btn--primary"
              disabled={Boolean(orchestratingId)}
              onClick={() => onOrchestrateIncident(incident.id)}
            >
              {orchestratingId === incident.id ? "Orchestrating..." : "▶ Run Multi-Agent Flow"}
            </button>
          )}
        </div>
      </div>

      <div className="inspector-stepper-wrap">
        <WorkflowStepper
          incident={incident}
          recommendation={recommendation}
          timelineEvents={timelineEvents}
          riskAssessment={riskAssessment}
        />
      </div>

      {verifyError && (
        <div className="incident-error-banner" role="alert">
          <div>
            <strong>Verification Notice:</strong> {verifyError}
          </div>
        </div>
      )}

      <div className="agent-status-bar">
        <div className="agent-status-label-group">
          <span className="agent-lead-label">Agent State:</span>
          <AgentStatusBadge agentStatus={incident.agentStatus || "VERIFICATION"} />
        </div>
        <p className="agent-status-text">
          {incident.agentStatusMessage || (
            isVerified
              ? "Automated verification completed. Ready for risk assessment & response actions."
              : "Citizen report pending multi-source validation & anomaly screening."
          )}
        </p>
      </div>

      <div className="inspector-body-grid">
        <div className="inspector-col">
          <div className="inspector-card">
            <h3 className="card-section-title">Field Description &amp; Observations</h3>
            <p className="inspector-description-text">{incident.description || "No narrative reported."}</p>
          </div>

          <div className="inspector-card">
            <div className="card-header-row">
              <h3 className="card-section-title">Verification Agent Assessment</h3>
              <span className={`badge ${isVerified ? "badge--verified" : "badge--warning"}`}>
                {incident.verificationOutcome || (isVerified ? "VERIFIED" : "PENDING")}
              </span>
            </div>
            <p className="card-subtext">
              {incident.verificationExplanation || "Awaiting multi-agent verification run."}
            </p>

            {incident.relatedIncidentIds?.length > 0 && (
              <div className="related-incidents-box">
                <span className="related-label">Correlated Incidents (Cluster):</span>
                <div className="related-pill-group">
                  {incident.relatedIncidentIds.map((relId) => (
                    <span key={relId} className="related-pill">{relId}</span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="inspector-card">
            <div className="card-header-row">
              <h3 className="card-section-title">Explainable Flood Risk Profile</h3>
              {riskLevel && (
                <span className={`badge badge--severity-${riskLevel.toLowerCase()}`}>
                  {riskLevel} RISK ({riskScore}/100)
                </span>
              )}
            </div>

            {riskScore !== undefined && riskScore !== null ? (
              <div className="risk-metric-box">
                <div className="risk-score-display">
                  <div className="risk-score-num">{riskScore}</div>
                  <div className="risk-score-denom">/ 100</div>
                </div>
                <div className="risk-score-meta">
                  <div className="risk-progress-bar">
                    <div
                      className={`risk-progress-fill risk-progress-fill--${(riskLevel || 'moderate').toLowerCase()}`}
                      style={{ width: `${Math.min(100, Math.max(0, riskScore))}%` }}
                    />
                  </div>
                  <p className="risk-guidance-note">
                    {riskLevel === "CRITICAL"
                      ? "High hazard to human life and arterial roadways. Priority dispatch mandated."
                      : riskLevel === "HIGH"
                      ? "Severe localized flash flooding. Rapid drainage mitigation recommended."
                      : "Moderate street pooling; continue regular sensor polling."}
                  </p>
                </div>
              </div>
            ) : (
              <div className="card-action-prompt">
                <p>No risk evaluation logged yet.</p>
                {onNavigateTab && (
                  <button
                    type="button"
                    className="action-btn action-btn--secondary action-btn--sm"
                    onClick={() => onNavigateTab("risk")}
                  >
                    Launch Risk Analyzer →
                  </button>
                )}
              </div>
            )}
          </div>
        </div>

        <div className="inspector-col">
          <div className="inspector-card">
            <div className="card-header-row">
              <h3 className="card-section-title">Recommended Response Action</h3>
              {recommendation && (
                <span className={`badge badge--priority-${(recommendation.priority || 'moderate').toLowerCase()}`}>
                  {recommendation.priority} PRIORITY
                </span>
              )}
            </div>

            {recommendation ? (
              <div className="recommendation-content">
                <h4 className="rec-action-headline">{recommendation.recommendedAction}</h4>
                <p className="rec-reason">{recommendation.reason}</p>

                {recommendation.evidence?.length > 0 && (
                  <div className="rec-evidence-row">
                    <span className="evidence-label">Evidence:</span>
                    {recommendation.evidence.map((ev, i) => (
                      <span key={i} className="evidence-pill">{ev}</span>
                    ))}
                  </div>
                )}

                <div className="rec-status-footer">
                  <span className="action-status-pill">
                    Status: <strong>{recommendation.actionStatus}</strong>
                  </span>
                  {onNavigateTab && (
                    <button
                      type="button"
                      className="action-btn action-btn--primary action-btn--sm"
                      onClick={() => onNavigateTab("response")}
                    >
                      Manage in Response Center →
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <div className="card-action-prompt">
                <p>No response action generated yet.</p>
                {onNavigateTab && (
                  <button
                    type="button"
                    className="action-btn action-btn--secondary action-btn--sm"
                    onClick={() => onNavigateTab("response")}
                  >
                    Open Response Center →
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="inspector-card inspector-timeline-card">
            <div className="card-header-row">
              <h3 className="card-section-title">Chronological Audit Trail</h3>
              <span className="panel-tag">{timelineEvents.length} Events</span>
            </div>

            {timelineLoading ? (
              <div className="timeline-state-loading">Loading event audit trail...</div>
            ) : timelineEvents.length === 0 ? (
              <div className="timeline-state-empty">
                {timelineError ? `Timeline: ${timelineError}` : "No events recorded for this incident yet."}
              </div>
            ) : (
              <ol className="timeline-stream" aria-label="Incident timeline">
                {timelineEvents.map((evt, idx) => (
                  <li key={evt.event_id || idx} className="timeline-node">
                    <div className="timeline-bullet" />
                    <div className="timeline-entry">
                      <div className="timeline-entry-header">
                        <span className="timeline-stage-tag">
                          {evt.event_name || evt.stage || "EVENT"}
                        </span>
                        <time className="timeline-timestamp">{formatEventTime(evt.timestamp)}</time>
                      </div>
                      <p className="timeline-message">
                        {evt.details || evt.message || evt.status}
                      </p>
                      {evt.actor && (
                        <span className="timeline-actor-meta">
                          Actor: {evt.actor} · Status: {evt.status}
                        </span>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
