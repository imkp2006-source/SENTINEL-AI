import { useState } from "react";
import { submitIncident } from "../../services/api";

export default function IncidentReportForm({ onIncidentCreated, onClose }) {
  const [incidentType, setIncidentType] = useState("");
  const [locationName, setLocationName] = useState("");
  const [severity, setSeverity] = useState("MODERATE");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [description, setDescription] = useState("");

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccessMessage("");

    const trimmedType = incidentType.trim();
    const trimmedLocation = locationName.trim();
    const trimmedDescription = description.trim();

    if (trimmedType.length < 2) {
      setError("Please enter an incident type (at least 2 characters).");
      return;
    }
    if (trimmedLocation.length < 2) {
      setError("Please enter a location name (at least 2 characters).");
      return;
    }
    if (trimmedDescription.length < 5) {
      setError("Please enter a short description (at least 5 characters).");
      return;
    }

    let parsedLat = null;
    let parsedLng = null;

    if (latitude.trim() !== "") {
      parsedLat = Number(latitude);
      if (Number.isNaN(parsedLat) || parsedLat < -90 || parsedLat > 90) {
        setError("Latitude must be a number between -90 and 90.");
        return;
      }
    }

    if (longitude.trim() !== "") {
      parsedLng = Number(longitude);
      if (Number.isNaN(parsedLng) || parsedLng < -180 || parsedLng > 180) {
        setError("Longitude must be a number between -180 and 180.");
        return;
      }
    }

    setIsSubmitting(true);
    try {
      const created = await submitIncident({
        incident_type: trimmedType,
        description: trimmedDescription,
        location_name: trimmedLocation,
        severity,
        latitude: parsedLat,
        longitude: parsedLng,
      });

      if (created.agentStatus === "AWAITING_HUMAN_APPROVAL") {
        setSuccessMessage(
          `Report ${created.id} submitted, automatically VERIFIED, risk assessed (${created.riskLevel} ${created.riskScore}/100), and queued as Awaiting Human Approval.`
        );
      } else if (created.agentStatus === "MANUAL_REVIEW_REQUIRED") {
        setSuccessMessage(
          `Report ${created.id} submitted and flagged for Manual Review Required. Automatic progression stopped for human review.`
        );
      } else if (created.agentStatus === "WORKFLOW_ERROR") {
        setSuccessMessage(
          `Report ${created.id} saved, but automated workflow hit an error: ${created.agentError}`
        );
      } else {
        setSuccessMessage(
          `Report ${created.id} submitted with status ${created.status}.`
        );
      }

      setIncidentType("");
      setLocationName("");
      setSeverity("MODERATE");
      setLatitude("");
      setLongitude("");
      setDescription("");

      if (onIncidentCreated) {
        await onIncidentCreated(created.id);
      }
    } catch (err) {
      setError(
        `Could not submit report (${err.message}). Make sure the FastAPI backend is running.`
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="panel report-panel" aria-label="Citizen incident reporting">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Submit Citizen Incident Report</h2>
          <p className="panel-subtitle">
            New reports are verified &amp; triaged automatically by the Agent Orchestrator
          </p>
        </div>
        <div className="report-header-right">
          <span className="panel-tag">POST /api/incidents</span>
          {onClose && (
            <button
              type="button"
              className="modal-close-btn"
              onClick={onClose}
              aria-label="Close report modal"
            >
              ✕
            </button>
          )}
        </div>
      </div>

      <form className="risk-form" onSubmit={handleSubmit}>
        {error && (
          <div className="incident-error-banner" role="alert">
            <div>
              <strong>Submission Error:</strong> {error}
            </div>
          </div>
        )}

        {successMessage && (
          <div className="incident-success-banner" role="status">
            <div>
              <strong>Report Submitted:</strong> {successMessage}
            </div>
          </div>
        )}

        <div className="report-form-grid">
          <div className="form-field">
            <label htmlFor="incident-type-input">Incident Type</label>
            <input
              id="incident-type-input"
              type="text"
              placeholder="e.g., Underpass Flooding, Drain Overflow"
              value={incidentType}
              onChange={(e) => setIncidentType(e.target.value)}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="location-name-input">Location Name</label>
            <input
              id="location-name-input"
              type="text"
              placeholder="e.g., Sector 4 Underpass"
              value={locationName}
              onChange={(e) => setLocationName(e.target.value)}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="severity-select">Severity</label>
            <select
              id="severity-select"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
            >
              <option value="LOW">LOW</option>
              <option value="MODERATE">MODERATE</option>
              <option value="HIGH">HIGH</option>
              <option value="CRITICAL">CRITICAL</option>
            </select>
          </div>

          <div className="form-field">
            <label htmlFor="latitude-input">Latitude (Optional)</label>
            <input
              id="latitude-input"
              type="number"
              step="any"
              min="-90"
              max="90"
              placeholder="e.g., 12.9716"
              value={latitude}
              onChange={(e) => setLatitude(e.target.value)}
            />
          </div>

          <div className="form-field">
            <label htmlFor="longitude-input">Longitude (Optional)</label>
            <input
              id="longitude-input"
              type="number"
              step="any"
              min="-180"
              max="180"
              placeholder="e.g., 77.5946"
              value={longitude}
              onChange={(e) => setLongitude(e.target.value)}
            />
          </div>
        </div>

        <div className="form-field">
          <label htmlFor="description-input">Description</label>
          <textarea
            id="description-input"
            rows="3"
            placeholder="Describe water depth, road blockage, or drainage issue..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            required
          />
        </div>

        <div className="report-form-actions">
          <div className="report-btn-group">
            <button
              type="submit"
              className="analyze-button"
              disabled={isSubmitting}
            >
              {isSubmitting ? "Submitting Report..." : "Submit Citizen Report"}
            </button>
            {onClose && (
              <button
                type="button"
                className="action-btn action-btn--secondary"
                onClick={onClose}
                disabled={isSubmitting}
              >
                Cancel
              </button>
            )}
          </div>
          <span className="report-helper-note">
            Note: In-memory storage resets when the backend restarts.
          </span>
        </div>
      </form>
    </section>
  );
}
