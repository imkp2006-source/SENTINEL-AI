import { useCallback, useEffect, useMemo, useState } from "react";
import Header from "./components/dashboard/Header";
import StatCards from "./components/dashboard/StatCards";
import IncidentFilters from "./components/dashboard/IncidentFilters";
import IncidentList from "./components/dashboard/IncidentList";
import IncidentDetailTimeline from "./components/dashboard/IncidentDetailTimeline";
import IncidentReportForm from "./components/dashboard/IncidentReportForm";
import ResponseRecommendationsPanel from "./components/dashboard/ResponseRecommendationsPanel";
import RiskAnalysisPanel from "./components/dashboard/RiskAnalysisPanel";
import LiveIncidentMap from "./components/map/LiveIncidentMap";
import {
  fetchIncidents,
  fetchIncidentTimeline,
  fetchRecommendations,
  orchestrateIncident,
  verifyIncident,
} from "./services/api";
import { SAMPLE_INCIDENTS } from "./services/sampleData";

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [incidents, setIncidents] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");
  const [usingFallback, setUsingFallback] = useState(false);
  const [persistenceNote, setPersistenceNote] = useState("");
  const [isReconnecting, setIsReconnecting] = useState(false);

  const [verifyingId, setVerifyingId] = useState("");
  const [verifyError, setVerifyError] = useState("");
  const [orchestratingId, setOrchestratingId] = useState("");

  const [selectedIncidentId, setSelectedIncidentId] = useState("");
  const [recommendations, setRecommendations] = useState([]);
  const [recPersistenceNote, setRecPersistenceNote] = useState("");
  const [recLoading, setRecLoading] = useState(true);
  const [recError, setRecError] = useState("");

  const [riskAssessmentsByIncident, setRiskAssessmentsByIncident] = useState({});

  const [timelineEvents, setTimelineEvents] = useState([]);
  const [timelineLoading, setTimelineLoading] = useState(false);
  const [timelineError, setTimelineError] = useState("");
  const [timelineNote, setTimelineNote] = useState("");

  const [searchQuery, setSearchQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [isReportModalOpen, setIsReportModalOpen] = useState(false);

  const loadTimeline = useCallback(async (incidentId) => {
    if (!incidentId) {
      setTimelineEvents([]);
      return;
    }
    setTimelineLoading(true);
    setTimelineError("");
    try {
      const result = await fetchIncidentTimeline(incidentId);
      setTimelineEvents(result.events);
      setTimelineNote(result.note);
    } catch (err) {
      setTimelineEvents([]);
      setTimelineError(err.message);
    } finally {
      setTimelineLoading(false);
    }
  }, []);

  const loadRecommendations = useCallback(async () => {
    setRecLoading(true);
    try {
      const result = await fetchRecommendations();
      setRecommendations(result.recommendations);
      setRecPersistenceNote(result.note);
      setRecError("");
    } catch (err) {
      setRecError(`Could not load recommendations (${err.message}).`);
    } finally {
      setRecLoading(false);
    }
  }, []);

  const loadIncidents = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await fetchIncidents();
      setIncidents(result.incidents);
      setPersistenceNote(result.note);
      setUsingFallback(false);
      setSelectedIncidentId((prev) =>
        prev && result.incidents.some((item) => item.id === prev)
          ? prev
          : result.incidents[0]?.id || ""
      );
      return true;
    } catch (err) {
      setError(`FastAPI backend unavailable (${err.message}). Displaying local simulation dataset.`);
      setIncidents(SAMPLE_INCIDENTS);
      setPersistenceNote("");
      setUsingFallback(true);
      setSelectedIncidentId((prev) => prev || SAMPLE_INCIDENTS[0]?.id || "");
      return false;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const handleReconnect = useCallback(async () => {
    setIsReconnecting(true);
    await Promise.all([loadIncidents(), loadRecommendations()]);
    setIsReconnecting(false);
  }, [loadIncidents, loadRecommendations]);

  const handleRefreshWorkflow = useCallback(
    async (incidentIdToFocus) => {
      const [isLive] = await Promise.all([loadIncidents(), loadRecommendations()]);
      if (incidentIdToFocus) setSelectedIncidentId(incidentIdToFocus);
      const targetId = incidentIdToFocus || selectedIncidentId;
      if (targetId && isLive) await loadTimeline(targetId);
    },
    [loadIncidents, loadRecommendations, loadTimeline, selectedIncidentId]
  );

  useEffect(() => {
    loadIncidents();
    loadRecommendations();
  }, [loadIncidents, loadRecommendations]);

  useEffect(() => {
    if (!isReportModalOpen) return;
    function handleKeyDown(event) {
      if (event.key === "Escape") setIsReportModalOpen(false);
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isReportModalOpen]);

  useEffect(() => {
    if (selectedIncidentId && !usingFallback) {
      loadTimeline(selectedIncidentId);
    } else if (usingFallback) {
      setTimelineEvents([
        {
          stage: "INCIDENT_REPORTED",
          status: "REPORTED",
          message: "Sample telemetry point loaded in simulation mode.",
          timestamp: new Date().toISOString(),
        },
        {
          stage: "VERIFIED",
          status: "VERIFIED",
          message: "Algorithmic baseline check completed.",
          timestamp: new Date(Date.now() - 360000).toISOString(),
        },
      ]);
      setTimelineNote("Simulation Mode");
    }
  }, [selectedIncidentId, usingFallback, loadTimeline]);

  const handleVerifyIncident = useCallback(
    async (incidentId) => {
      setVerifyingId(incidentId);
      setVerifyError("");
      try {
        await verifyIncident(incidentId);
        await handleRefreshWorkflow(incidentId);
      } catch (err) {
        setVerifyError(`Verification failed: ${err.message}`);
      } finally {
        setVerifyingId("");
      }
    },
    [handleRefreshWorkflow]
  );

  const handleOrchestrateIncident = useCallback(
    async (incidentId) => {
      setOrchestratingId(incidentId);
      try {
        await orchestrateIncident(incidentId);
        await handleRefreshWorkflow(incidentId);
      } catch (err) {
        setError(`Agent orchestration failed: ${err.message}`);
      } finally {
        setOrchestratingId("");
      }
    },
    [handleRefreshWorkflow]
  );

  const filteredIncidents = useMemo(() => {
    return incidents.filter((item) => {
      if (severityFilter !== "ALL" && item.severity !== severityFilter) return false;
      if (statusFilter !== "ALL" && item.status !== statusFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchesId = item.id.toLowerCase().includes(q);
        const matchesTitle = item.title.toLowerCase().includes(q);
        const matchesLoc = item.location.toLowerCase().includes(q);
        const matchesDesc = (item.description || "").toLowerCase().includes(q);
        if (!matchesId && !matchesTitle && !matchesLoc && !matchesDesc) return false;
      }
      return true;
    });
  }, [incidents, severityFilter, statusFilter, searchQuery]);

  const selectedIncident = useMemo(() => {
    return incidents.find((i) => i.id === selectedIncidentId) || incidents[0] || null;
  }, [incidents, selectedIncidentId]);

  const selectedRecommendation = useMemo(() => {
    if (!selectedIncident) return null;
    return recommendations.find((r) => r.incidentId === selectedIncident.id) || null;
  }, [recommendations, selectedIncident]);

  const criticalCount = useMemo(() => incidents.filter((i) => i.severity === "CRITICAL").length, [incidents]);
  const verifiedCount = useMemo(() => incidents.filter((i) => i.status === "VERIFIED").length, [incidents]);
  const manualReviewCount = useMemo(() => incidents.filter((i) => i.status !== "VERIFIED").length, [incidents]);
  const pendingApprovalsCount = useMemo(
    () => recommendations.filter((r) => r.actionStatus === "PENDING_APPROVAL").length,
    [recommendations]
  );

  return (
    <div className="app-shell">
      <Header
        connectionLabel={usingFallback ? "Simulation Mode" : "FastAPI Connected"}
        isConnected={!isLoading && !usingFallback}
        activeTab={activeTab}
        onTabChange={setActiveTab}
        incidentsCount={incidents.length}
        criticalCount={criticalCount}
        pendingApprovalsCount={pendingApprovalsCount}
        onOpenReportModal={() => setIsReportModalOpen(true)}
        onReconnect={handleReconnect}
        isReconnecting={isReconnecting}
      />

      <main className="dashboard-content">
        {activeTab === "overview" && (
          <div className="tab-pane-fade">
            <StatCards
              totalIncidents={incidents.length}
              criticalIncidents={criticalCount}
              verifiedIncidents={verifiedCount}
              manualReviewIncidents={manualReviewCount}
              pendingApprovals={pendingApprovalsCount}
              onCardClick={(cardId) => {
                if (cardId === "critical") {
                  setSeverityFilter("CRITICAL");
                  setStatusFilter("ALL");
                } else if (cardId === "verified") {
                  setSeverityFilter("ALL");
                  setStatusFilter("VERIFIED");
                } else if (cardId === "review") {
                  setSeverityFilter("ALL");
                  setStatusFilter(
                    incidents.some((i) => i.status === "MANUAL_REVIEW")
                      ? "MANUAL_REVIEW"
                      : "UNVERIFIED"
                  );
                } else if (cardId === "approvals") {
                  setActiveTab("response");
                } else {
                  setSeverityFilter("ALL");
                  setStatusFilter("ALL");
                }
              }}
            />

            <IncidentFilters
              searchQuery={searchQuery}
              onSearchChange={setSearchQuery}
              severityFilter={severityFilter}
              statusFilter={statusFilter}
              onSeverityChange={setSeverityFilter}
              onStatusChange={setStatusFilter}
              onReset={() => {
                setSearchQuery("");
                setSeverityFilter("ALL");
                setStatusFilter("ALL");
              }}
              filteredCount={filteredIncidents.length}
              totalCount={incidents.length}
            />

            <div className="command-center-split">
              <div className="command-center-left">
                <LiveIncidentMap
                  incidents={filteredIncidents}
                  selectedIncidentId={selectedIncidentId}
                  isLoading={isLoading}
                  error={error}
                  usingFallback={usingFallback}
                  hasActiveFilters={severityFilter !== "ALL" || statusFilter !== "ALL"}
                  onSelectIncident={setSelectedIncidentId}
                />

                <div className="panel queue-mini-panel">
                  <div className="panel-header">
                    <div className="panel-title-group">
                      <h3 className="panel-title">INCIDENT TELEMETRY STREAM</h3>
                      <p className="panel-subtitle">Click card to sync map &amp; inspect</p>
                    </div>
                    <span className="panel-tag">{filteredIncidents.length} Active</span>
                  </div>

                  <IncidentList
                    embedded
                    incidents={filteredIncidents}
                    isLoading={isLoading}
                    error={error}
                    usingFallback={usingFallback}
                    hasActiveFilters={
                      searchQuery.trim() !== "" ||
                      severityFilter !== "ALL" ||
                      statusFilter !== "ALL"
                    }
                    persistenceNote={persistenceNote}
                    selectedIncidentId={selectedIncidentId}
                    onSelectIncident={setSelectedIncidentId}
                    onRetry={loadIncidents}
                    onVerifyIncident={handleVerifyIncident}
                    verifyingId={verifyingId}
                    verifyError={verifyError}
                  />
                </div>
              </div>

              <div className="command-center-right">
                <IncidentDetailTimeline
                  incident={selectedIncident}
                  recommendation={selectedRecommendation}
                  riskAssessment={riskAssessmentsByIncident[selectedIncidentId]}
                  timelineEvents={timelineEvents}
                  timelineLoading={timelineLoading}
                  timelineError={timelineError}
                  timelineNote={timelineNote}
                  verifyError={verifyError}
                  usingFallback={usingFallback}
                  onVerifyIncident={handleVerifyIncident}
                  verifyingId={verifyingId}
                  onOrchestrateIncident={handleOrchestrateIncident}
                  orchestratingId={orchestratingId}
                  onNavigateTab={setActiveTab}
                />
              </div>
            </div>
          </div>
        )}

        {activeTab === "incidents" && (
          <div className="tab-pane-fade">
            <IncidentFilters
              searchQuery={searchQuery}
              onSearchChange={setSearchQuery}
              severityFilter={severityFilter}
              statusFilter={statusFilter}
              onSeverityChange={setSeverityFilter}
              onStatusChange={setStatusFilter}
              onReset={() => {
                setSearchQuery("");
                setSeverityFilter("ALL");
                setStatusFilter("ALL");
              }}
              filteredCount={filteredIncidents.length}
              totalCount={incidents.length}
            />

            <div className="incidents-workspace-split">
              <div className="incidents-list-col">
                <div className="panel">
                  <div className="panel-header">
                    <div className="panel-title-group">
                      <h2 className="panel-title">MONITORED INCIDENT QUEUE</h2>
                      <p className="panel-subtitle">Multi-source citizen reports &amp; telemetry</p>
                    </div>
                  </div>
                  <IncidentList
                    embedded
                    incidents={filteredIncidents}
                    isLoading={isLoading}
                    error={error}
                    usingFallback={usingFallback}
                    hasActiveFilters={
                      searchQuery.trim() !== "" ||
                      severityFilter !== "ALL" ||
                      statusFilter !== "ALL"
                    }
                    persistenceNote={persistenceNote}
                    selectedIncidentId={selectedIncidentId}
                    onSelectIncident={setSelectedIncidentId}
                    onRetry={loadIncidents}
                    onVerifyIncident={handleVerifyIncident}
                    verifyingId={verifyingId}
                    verifyError={verifyError}
                  />
                </div>
              </div>

              <div className="incidents-inspector-col">
                <IncidentDetailTimeline
                  incident={selectedIncident}
                  recommendation={selectedRecommendation}
                  riskAssessment={riskAssessmentsByIncident[selectedIncidentId]}
                  timelineEvents={timelineEvents}
                  timelineLoading={timelineLoading}
                  timelineError={timelineError}
                  timelineNote={timelineNote}
                  verifyError={verifyError}
                  usingFallback={usingFallback}
                  onVerifyIncident={handleVerifyIncident}
                  verifyingId={verifyingId}
                  onOrchestrateIncident={handleOrchestrateIncident}
                  orchestratingId={orchestratingId}
                  onNavigateTab={setActiveTab}
                />
              </div>
            </div>
          </div>
        )}

        {activeTab === "risk" && (
          <div className="tab-pane-fade">
            <RiskAnalysisPanel
              incidents={incidents}
              selectedIncidentId={selectedIncidentId}
              onRiskAssessed={async (id, data) => {
                if (data) {
                  setRiskAssessmentsByIncident((prev) => ({
                    ...prev,
                    [id]: data,
                  }));
                }
                await handleRefreshWorkflow(id);
              }}
            />
            {selectedIncident && (
              <div style={{ marginTop: "1.5rem" }}>
                <IncidentDetailTimeline
                  incident={selectedIncident}
                  recommendation={selectedRecommendation}
                  riskAssessment={riskAssessmentsByIncident[selectedIncidentId]}
                  timelineEvents={timelineEvents}
                  timelineLoading={timelineLoading}
                  timelineError={timelineError}
                  timelineNote={timelineNote}
                  verifyError={verifyError}
                  usingFallback={usingFallback}
                  onVerifyIncident={handleVerifyIncident}
                  verifyingId={verifyingId}
                  onOrchestrateIncident={handleOrchestrateIncident}
                  orchestratingId={orchestratingId}
                  onNavigateTab={setActiveTab}
                />
              </div>
            )}
          </div>
        )}

        {activeTab === "response" && (
          <div className="tab-pane-fade">
            <ResponseRecommendationsPanel
              incidents={incidents}
              selectedIncidentId={selectedIncidentId}
              onSelectIncident={setSelectedIncidentId}
              recommendations={recommendations}
              persistenceNote={recPersistenceNote}
              isLoadingList={recLoading}
              listError={recError}
              onRefreshWorkflow={handleRefreshWorkflow}
              usingFallback={usingFallback}
            />
            {selectedIncident && (
              <div style={{ marginTop: "1.5rem" }}>
                <IncidentDetailTimeline
                  incident={selectedIncident}
                  recommendation={selectedRecommendation}
                  riskAssessment={riskAssessmentsByIncident[selectedIncidentId]}
                  timelineEvents={timelineEvents}
                  timelineLoading={timelineLoading}
                  timelineError={timelineError}
                  timelineNote={timelineNote}
                  verifyError={verifyError}
                  usingFallback={usingFallback}
                  onVerifyIncident={handleVerifyIncident}
                  verifyingId={verifyingId}
                  onOrchestrateIncident={handleOrchestrateIncident}
                  orchestratingId={orchestratingId}
                  onNavigateTab={setActiveTab}
                />
              </div>
            )}
          </div>
        )}
      </main>

      {isReportModalOpen && (
        <div className="modal-backdrop" onClick={() => setIsReportModalOpen(false)}>
          <div className="modal-window" onClick={(e) => e.stopPropagation()}>
            <IncidentReportForm
              onIncidentCreated={(createdId) => {
                handleRefreshWorkflow(createdId);
                setIsReportModalOpen(false);
              }}
              onClose={() => setIsReportModalOpen(false)}
            />
          </div>
        </div>
      )}
    </div>
  );
}
