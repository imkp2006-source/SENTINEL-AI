import { useEffect, useState } from "react";
import {
  approveRecommendation,
  rejectRecommendation,
  requestResponseRecommendation,
  updateRecommendationStatus,
} from "../../services/api";

const STATUS_STEPS = ["PENDING_APPROVAL", "APPROVED", "IN_PROGRESS", "COMPLETED"];

export default function ResponseRecommendationsPanel({
  incidents = [],
  selectedIncidentId: externalSelectedId = "",
  onSelectIncident,
  recommendations = [],
  persistenceNote = "",
  isLoadingList = false,
  listError = "",
  onRefreshWorkflow,
  usingFallback = false,
}) {
  const [selectedIncidentId, setSelectedIncidentId] = useState("");
  const [riskScore, setRiskScore] = useState("");
  const [waterLevelCm, setWaterLevelCm] = useState("");
  const [rainfallMmPerHr, setRainfallMmPerHr] = useState("");
  const [reviewerNotes, setReviewerNotes] = useState({});

  const [statusFilter, setStatusFilter] = useState("ALL");
  const [isGenerating, setIsGenerating] = useState(false);
  const [busyRecId, setBusyRecId] = useState("");
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  useEffect(() => {
    if (externalSelectedId) {
      setSelectedIncidentId(externalSelectedId);
    } else if (!selectedIncidentId && incidents.length > 0) {
      setSelectedIncidentId(incidents[0].id);
    }
  }, [externalSelectedId, incidents, selectedIncidentId]);

  async function handleGenerate(event) {
    event.preventDefault();
    if (!selectedIncidentId) {
      setError("Please select a target incident first.");
      return;
    }

    const payload = { incident_id: selectedIncidentId };
    if (riskScore.trim() !== "") {
      const parsedScore = Number(riskScore);
      if (Number.isNaN(parsedScore) || parsedScore < 0 || parsedScore > 100) {
        setError("Risk score must be between 0 and 100.");
        return;
      }
      payload.risk_score = Math.round(parsedScore);
    }
    if (waterLevelCm.trim() !== "") {
      const parsedWater = Number(waterLevelCm);
      if (Number.isNaN(parsedWater) || parsedWater < 0) {
        setError("Water level must be 0 or greater.");
        return;
      }
      payload.water_level_cm = parsedWater;
    }
    if (rainfallMmPerHr.trim() !== "") {
      const parsedRain = Number(rainfallMmPerHr);
      if (Number.isNaN(parsedRain) || parsedRain < 0) {
        setError("Rainfall must be 0 or greater.");
        return;
      }
      payload.rainfall_mm_per_hour = parsedRain;
    }

    setError("");
    setSuccessMessage("");
    setIsGenerating(true);
    try {
      const created = await requestResponseRecommendation(payload);
      if (onRefreshWorkflow) {
        await onRefreshWorkflow(created.incidentId);
      }
      setSuccessMessage(
        `Generated recommendation ${created.recommendationId} for ${created.incidentId} (Priority: ${created.priority}).`
      );
    } catch (err) {
      setError(`Recommendation generation failed: ${err.message}`);
    } finally {
      setIsGenerating(false);
    }
  }

  async function handleApprove(rec) {
    setError("");
    setSuccessMessage("");
    setBusyRecId(rec.recommendationId);
    try {
      const note = reviewerNotes[rec.recommendationId] || "";
      const updated = await approveRecommendation(rec.recommendationId, note);
      if (onRefreshWorkflow) {
        await onRefreshWorkflow(updated.incidentId);
      }
      setSuccessMessage(`Recommendation ${updated.recommendationId} approved by operator.`);
    } catch (err) {
      setError(`Approval blocked: ${err.message}`);
    } finally {
      setBusyRecId("");
    }
  }

  async function handleReject(rec) {
    setError("");
    setSuccessMessage("");
    setBusyRecId(rec.recommendationId);
    try {
      const note = reviewerNotes[rec.recommendationId] || "";
      const updated = await rejectRecommendation(rec.recommendationId, note);
      if (onRefreshWorkflow) {
        await onRefreshWorkflow(updated.incidentId);
      }
      setSuccessMessage(`Recommendation ${updated.recommendationId} marked as REJECTED.`);
    } catch (err) {
      setError(`Rejection failed: ${err.message}`);
    } finally {
      setBusyRecId("");
    }
  }

  async function handleStatusUpdate(rec, nextStatus) {
    setError("");
    setSuccessMessage("");
    setBusyRecId(rec.recommendationId);
    try {
      const updated = await updateRecommendationStatus(rec.recommendationId, nextStatus);
      if (onRefreshWorkflow) {
        await onRefreshWorkflow(updated.incidentId);
      }
      setSuccessMessage(`Recommendation ${updated.recommendationId} updated to ${updated.actionStatus}.`);
    } catch (err) {
      setError(`Status update failed: ${err.message}`);
    } finally {
      setBusyRecId("");
    }
  }

  const filteredRecs = recommendations.filter((rec) => {
    if (statusFilter === "ALL") return true;
    return rec.actionStatus === statusFilter;
  });

  return (
    <div className="panel response-panel" aria-label="Response Operations & Human Approval">
      <div className="panel-header">
        <div className="panel-title-group">
          <div className="panel-title-row">
            <span className="panel-radar-dot" aria-hidden="true" />
            <h2 className="panel-title">RESPONSE OPERATIONS &amp; HUMAN APPROVAL CENTER</h2>
          </div>
          <p className="panel-subtitle">
            {persistenceNote || "Multi-agent action synthesis with mandatory human-in-the-loop validation"}
          </p>
        </div>
        <span className="panel-tag">HUMAN-IN-THE-LOOP (HITL)</span>
      </div>

      <div className="response-gen-bar">
        <form className="response-gen-form" onSubmit={handleGenerate}>
          <div className="form-group flex-1">
            <label htmlFor="rec-incident-select" className="form-label">Target Incident</label>
            <select
              id="rec-incident-select"
              className="form-control"
              value={selectedIncidentId}
              onChange={(e) => {
                setSelectedIncidentId(e.target.value);
                if (onSelectIncident) onSelectIncident(e.target.value);
              }}
              disabled={usingFallback || incidents.length === 0}
            >
              {incidents.map((inc) => (
                <option key={inc.id} value={inc.id}>
                  {inc.id} — {inc.title} ({inc.status} · {inc.severity})
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="rec-water-input" className="form-label">Water Level (cm)</label>
            <input
              id="rec-water-input"
              type="number"
              className="form-control form-control--sm"
              placeholder="e.g. 50"
              value={waterLevelCm}
              onChange={(e) => setWaterLevelCm(e.target.value)}
              disabled={usingFallback}
            />
          </div>

          <div className="form-group">
            <label htmlFor="rec-rain-input" className="form-label">Rainfall (mm/h)</label>
            <input
              id="rec-rain-input"
              type="number"
              className="form-control form-control--sm"
              placeholder="e.g. 60"
              value={rainfallMmPerHr}
              onChange={(e) => setRainfallMmPerHr(e.target.value)}
              disabled={usingFallback}
            />
          </div>

          <div className="form-group">
            <label htmlFor="rec-risk-input" className="form-label">Risk Override (0–100)</label>
            <input
              id="rec-risk-input"
              type="number"
              className="form-control form-control--sm"
              placeholder="Auto"
              value={riskScore}
              onChange={(e) => setRiskScore(e.target.value)}
              disabled={usingFallback}
            />
          </div>

          <button
            type="submit"
            className="action-btn action-btn--primary gen-submit-btn"
            disabled={isGenerating || usingFallback}
          >
            {isGenerating ? "Synthesizing..." : "⚡ Generate Recommendation"}
          </button>
        </form>
      </div>

      {error && (
        <div className="incident-error-banner" role="alert">
          <strong>Action Error:</strong> {error}
        </div>
      )}
      {successMessage && (
        <div className="incident-success-banner" role="status">
          <strong>Success:</strong> {successMessage}
        </div>
      )}

      <div className="response-filter-tabs">
        <span className="filter-label">Filter Action Queue:</span>
        {["ALL", "PENDING_APPROVAL", "APPROVED", "IN_PROGRESS", "COMPLETED", "REJECTED"].map((st) => (
          <button
            key={st}
            type="button"
            className={`filter-chip ${statusFilter === st ? "filter-chip--active" : ""}`}
            onClick={() => setStatusFilter(st)}
          >
            {st === "ALL" ? "All Recommendations" : st.replace("_", " ")}
          </button>
        ))}
      </div>

      <div className="recommendations-stream">
        {isLoadingList ? (
          <div className="response-loading-state">
            <div className="loading-spinner" />
            <p>Loading active recommendation queue...</p>
          </div>
        ) : filteredRecs.length === 0 ? (
          <div className="response-empty-state">
            <p className="empty-title">No Recommendations in this Queue</p>
            <p className="empty-subtitle">
              Select an incident above and click <strong>Generate Recommendation</strong> to formulate a response plan.
            </p>
          </div>
        ) : (
          filteredRecs.map((rec) => {
            const isBusy = busyRecId === rec.recommendationId;
            const priorityClass = (rec.priority || "MODERATE").toLowerCase();
            const actionStatus = rec.actionStatus || "PENDING_APPROVAL";
            const isPending = actionStatus === "PENDING_APPROVAL";
            const isApproved = actionStatus === "APPROVED";
            const isInProgress = actionStatus === "IN_PROGRESS";
            const isCompleted = actionStatus === "COMPLETED";
            const isRejected = actionStatus === "REJECTED";

            return (
              <article key={rec.recommendationId} className={`rec-card rec-card--priority-${priorityClass}`}>
                <div className="rec-card-header">
                  <div className="rec-title-group">
                    <span className="rec-id-tag">{rec.recommendationId}</span>
                    <span className="rec-target-link" onClick={() => onSelectIncident && onSelectIncident(rec.incidentId)}>
                      Target: <strong>{rec.incidentId}</strong> ({rec.locationName})
                    </span>
                  </div>

                  <div className="rec-badges-group">
                    <span className={`badge badge--priority-${priorityClass}`}>{rec.priority} PRIORITY</span>
                    <span className="badge badge--confidence">{rec.confidence} CONFIDENCE</span>
                    <span className={`badge badge--status-${actionStatus.toLowerCase()}`}>{actionStatus.replace("_", " ")}</span>
                  </div>
                </div>

                <div className="rec-primary-action">
                  <span className="rec-label-kicker">RECOMMENDED DISPATCH / INTERVENTION</span>
                  <h3 className="rec-action-heading">{rec.recommendedAction}</h3>
                  {rec.recommendedActions?.length > 1 && (
                    <ul className="rec-actions-sublist">
                      {rec.recommendedActions.slice(1).map((act, i) => (
                        <li key={i}>{act}</li>
                      ))}
                    </ul>
                  )}
                </div>

                <div className="rec-body-grid">
                  <div className="rec-reason-col">
                    <span className="rec-label-kicker">OPERATIONAL RATIONALE</span>
                    <p className="rec-reason-text">{rec.reason}</p>
                  </div>

                  <div className="rec-evidence-col">
                    <span className="rec-label-kicker">CORROBORATING EVIDENCE</span>
                    <div className="evidence-tags-wrap">
                      {rec.evidence?.length > 0 ? (
                        rec.evidence.map((ev, i) => <span key={i} className="evidence-pill">{ev}</span>)
                      ) : (
                        <span className="evidence-none">Standard heuristic triggers applied.</span>
                      )}
                    </div>
                  </div>
                </div>

                <div className="rec-lifecycle-bar">
                  <span className="lifecycle-title">Lifecycle State:</span>
                  <div className="lifecycle-stepper">
                    {STATUS_STEPS.map((step, idx) => {
                      const currentIdx = STATUS_STEPS.indexOf(actionStatus);
                      const isPassed = !isRejected && currentIdx >= idx;
                      const isCurrent = !isRejected && currentIdx === idx;
                      return (
                        <div
                          key={step}
                          className={`lifecycle-node ${isPassed ? "lifecycle-node--done" : ""} ${isCurrent ? "lifecycle-node--current" : ""}`}
                        >
                          <span className="node-dot" />
                          <span className="node-label">{step.replace("_", " ")}</span>
                        </div>
                      );
                    })}
                    {isRejected && (
                      <div className="lifecycle-node lifecycle-node--rejected">
                        <span className="node-dot" />
                        <span className="node-label">REJECTED</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="rec-hitl-footer">
                  {!rec.eligibleForApproval && isPending && (
                    <div className="rec-block-warning">
                      ⚠️ <strong>Approval Blocked:</strong> {rec.approvalBlockReason || "Incident must pass verification before dispatch approval."}
                    </div>
                  )}

                  <div className="reviewer-note-row">
                    <label htmlFor={`note-${rec.recommendationId}`} className="note-label">Operator Log Note:</label>
                    <input
                      id={`note-${rec.recommendationId}`}
                      type="text"
                      className="form-control form-control--sm"
                      placeholder="Add operational reason or dispatch unit code..."
                      value={reviewerNotes[rec.recommendationId] ?? rec.reviewerNote ?? ""}
                      onChange={(e) =>
                        setReviewerNotes((prev) => ({
                          ...prev,
                          [rec.recommendationId]: e.target.value,
                        }))
                      }
                      disabled={isBusy || !isPending || usingFallback}
                    />
                  </div>

                  <div className="rec-action-buttons">
                    {isPending && (
                      <>
                        <button
                          type="button"
                          className="action-btn action-btn--success"
                          disabled={isBusy || !rec.eligibleForApproval || usingFallback}
                          onClick={() => handleApprove(rec)}
                        >
                          {isBusy ? "Processing..." : "✓ Authorize / Approve Dispatch"}
                        </button>
                        <button
                          type="button"
                          className="action-btn action-btn--danger"
                          disabled={isBusy || usingFallback}
                          onClick={() => handleReject(rec)}
                        >
                          {isBusy ? "Processing..." : "✕ Reject Recommendation"}
                        </button>
                      </>
                    )}

                    {isApproved && (
                      <button
                        type="button"
                        className="action-btn action-btn--primary"
                        disabled={isBusy || usingFallback}
                        onClick={() => handleStatusUpdate(rec, "IN_PROGRESS")}
                      >
                        {isBusy ? "Updating..." : "▶ Transition to IN_PROGRESS"}
                      </button>
                    )}

                    {isInProgress && (
                      <button
                        type="button"
                        className="action-btn action-btn--success"
                        disabled={isBusy || usingFallback}
                        onClick={() => handleStatusUpdate(rec, "COMPLETED")}
                      >
                        {isBusy ? "Updating..." : "✓ Mark Action COMPLETED"}
                      </button>
                    )}

                    {isCompleted && <span className="status-completed-tag">✓ Mission Successfully Completed</span>}
                    {isRejected && <span className="status-rejected-tag">✕ Rejected by Human Operator</span>}
                  </div>
                </div>
              </article>
            );
          })
        )}
      </div>
    </div>
  );
}
