const NAV_TABS = [
  { id: "overview", label: "Command Overview" },
  { id: "incidents", label: "Incident Queue" },
  { id: "risk", label: "Risk Analysis" },
  { id: "response", label: "Response Center" },
];

export default function Header({
  connectionLabel = "Simulation Mode",
  isConnected = false,
  activeTab = "overview",
  onTabChange,
  incidentsCount = 0,
  criticalCount = 0,
  pendingApprovalsCount = 0,
  onOpenReportModal,
  onReconnect,
  isReconnecting = false,
}) {
  return (
    <header className="header">
      <div className="header-top-row">
        <div className="header-brand">
          <div className="brand-mark" aria-hidden="true">
            S
          </div>
          <div>
            <div className="header-title-row">
              <h1 className="header-title">SENTINEL AI</h1>
              <span className="header-version-tag">COMMAND CENTER</span>
            </div>
            <p className="header-subtitle">
              Urban Flash-Flood Prediction, Verification &amp; Response Operations
            </p>
          </div>
        </div>

        <div className="header-actions-group">
          <span
            className="demo-pill"
            title="Prototype uses in-memory storage and sample seed incidents"
          >
            In-Memory Mode
          </span>

          <span className={`status-pill ${isConnected ? "status-pill--live" : ""}`}>
            <span className="status-dot" aria-hidden="true" />
            {connectionLabel}
          </span>

          {onReconnect && (
            <button
              type="button"
              className="header-btn header-btn--ghost"
              onClick={onReconnect}
              disabled={isReconnecting}
              title="Refresh & reconnect to FastAPI backend"
            >
              {isReconnecting ? "Syncing..." : "↻ Sync"}
            </button>
          )}

          {onOpenReportModal && (
            <button
              type="button"
              className="header-btn header-btn--primary"
              onClick={onOpenReportModal}
            >
              + Report Incident
            </button>
          )}
        </div>
      </div>

      <div className="header-nav-row">
        <nav className="nav-tabs" aria-label="Dashboard sections">
          {NAV_TABS.map((tab) => {
            let badgeText = null;
            let badgeTone = "";
            if (tab.id === "incidents" && incidentsCount > 0) {
              badgeText = incidentsCount;
            } else if (tab.id === "response" && pendingApprovalsCount > 0) {
              badgeText = pendingApprovalsCount;
              badgeTone = "nav-tab-badge--warn";
            }

            return (
              <button
                key={tab.id}
                type="button"
                className={`nav-tab ${activeTab === tab.id ? "nav-tab--active" : ""}`}
                onClick={() => onTabChange && onTabChange(tab.id)}
              >
                <span>{tab.label}</span>
                {badgeText !== null && (
                  <span className={`nav-tab-badge ${badgeTone}`}>{badgeText}</span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="header-telemetry-summary" aria-label="Quick incident telemetry">
          <span className="telemetry-chip">
            <span className="telemetry-dot telemetry-dot--info" />
            <strong>{incidentsCount}</strong> Active Reports
          </span>
          {criticalCount > 0 && (
            <span className="telemetry-chip telemetry-chip--critical">
              <span className="telemetry-dot telemetry-dot--critical" />
              <strong>{criticalCount}</strong> Critical
            </span>
          )}
          {pendingApprovalsCount > 0 && (
            <span className="telemetry-chip telemetry-chip--warn">
              <span className="telemetry-dot telemetry-dot--warn" />
              <strong>{pendingApprovalsCount}</strong> Pending HITL
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
