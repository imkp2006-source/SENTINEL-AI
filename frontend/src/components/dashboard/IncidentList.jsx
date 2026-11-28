import AgentStatusBadge from "./AgentStatusBadge";

function formatTimestamp(value) {
  if (!value) return "Unknown time";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return value;
  }
  return parsed.toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function IncidentList({
  incidents,
  isLoading = false,
  error = "",
  usingFallback = false,
  hasActiveFilters = false,
  persistenceNote = "",
  selectedIncidentId = "",
  onSelectIncident,
  onRetry,
  onVerifyIncident,
  verifyingId = "",
  verifyError = "",
  embedded = false,
}) {
  const subtitle = isLoading
    ? "Fetching incidents from backend..."
    : usingFallback
      ? "Demo fallback data (backend offline)"
      : persistenceNote || "Live incidents from FastAPI backend";

  const content = (
    <>
      {error && (
        <div className="incident-error-banner" role="alert">
          <div>
            <strong>Demo Fallback Active:</strong> {error}
          </div>
          {onRetry && (
            <button type="button" className="retry-button" onClick={onRetry}>
              Retry
            </button>
          )}
        </div>
      )}

      {verifyError && (
        <div className="incident-error-banner" role="alert">
          <div>
            <strong>Verification Error:</strong> {verifyError}
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="incident-state-box" role="status">
          Loading incidents from FastAPI backend...
        </div>
      ) : incidents.length === 0 ? (
        <div className="incident-state-box">
          {hasActiveFilters
            ? "No incidents match the selected search, severity, or verification status filters."
            : "No incidents reported yet."}
        </div>
      ) : (
        <ul className="incident-list">
          {incidents.map((incident) => {
            const severityText = (incident.severity || "MODERATE").toUpperCase();
            const severityClass = severityText.toLowerCase();
            const statusText = (incident.status || "UNVERIFIED").toUpperCase();
            const statusClass = statusText.toLowerCase();
            const isUnverified = statusText === "UNVERIFIED";
            const isVerifyingThis = verifyingId === incident.id;
            const hasCoords =
              incident.latitude !== null &&
              incident.latitude !== undefined &&
              incident.longitude !== null &&
              incident.longitude !== undefined;

            const isSelected = selectedIncidentId === incident.id;

            return (
              <li
                key={incident.id}
                className={`incident-item ${
                  isSelected ? "incident-item--selected" : ""
                }`}
                onClick={() => onSelectIncident && onSelectIncident(incident.id)}
              >
                <div className="incident-top">
                  <span className="incident-id">{incident.id}</span>
                  <div className="incident-badges">
                    <span className={`status-badge status-${statusClass}`}>
                      {statusText}
                    </span>
                    <span className={`severity-badge severity-${severityClass}`}>
                      {severityText}
                    </span>
                  </div>
                </div>

                <h3 className="incident-title">{incident.title}</h3>
                <p className="incident-location">
                  {incident.location}
                  {hasCoords &&
                    ` (${Number(incident.latitude).toFixed(4)}, ${Number(
                      incident.longitude
                    ).toFixed(4)})`}
                </p>

                {incident.description && (
                  <p className="incident-description">{incident.description}</p>
                )}

                {incident.verificationExplanation && (
                  <div className="incident-verification-box">
                    <p className="incident-verification-text">
                      <strong>Verification:</strong>{" "}
                      {incident.verificationExplanation}
                    </p>
                    {incident.relatedIncidentIds?.length > 0 && (
                      <p className="incident-related">
                        Related incidents:{" "}
                        {incident.relatedIncidentIds.join(", ")}
                      </p>
                    )}
                  </div>
                )}

                <div className="incident-footer">
                  <div className="incident-meta">
                    <span>{formatTimestamp(incident.createdAt)}</span>
                    {incident.isSample && <span>Sample seed entry</span>}
                    <AgentStatusBadge agentStatus={incident.agentStatus} />
                  </div>

                  {isUnverified && !usingFallback && onVerifyIncident && (
                    <button
                      type="button"
                      className="verify-button"
                      disabled={Boolean(verifyingId)}
                      onClick={(e) => {
                        e.stopPropagation();
                        onVerifyIncident(incident.id);
                      }}
                    >
                      {isVerifyingThis ? "Verifying..." : "Verify / Review"}
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </>
  );

  if (embedded) {
    return content;
  }

  return (
    <section className="panel incidents-panel" aria-label="Recent flood incidents">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Recent Incidents</h2>
          <p className="panel-subtitle">{subtitle}</p>
        </div>
        <span className="panel-tag">
          {isLoading ? "Loading..." : `${incidents.length} Listed`}
        </span>
      </div>
      {content}
    </section>
  );
}
