import { useState } from "react";
import { analyzeFloodRisk } from "../../services/api";

function formatFactorLabel(factorKey) {
  return String(factorKey || "")
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export default function RiskAnalysisPanel({
  incidents = [],
  selectedIncidentId = "",
  onRiskAssessed,
}) {
  const [linkedIncidentId, setLinkedIncidentId] = useState("");
  const [rainfall, setRainfall] = useState("45");
  const [waterLevel, setWaterLevel] = useState("25");
  const [drainageCondition, setDrainageCondition] = useState("moderate");
  const [locationType, setLocationType] = useState("low_lying");

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    const rainfallValue = Number(rainfall);
    const waterLevelValue = Number(waterLevel);

    if (
      rainfall.trim() === "" ||
      waterLevel.trim() === "" ||
      Number.isNaN(rainfallValue) ||
      Number.isNaN(waterLevelValue)
    ) {
      setError("Please enter valid numbers for rainfall and water level.");
      return;
    }

    if (rainfallValue < 0 || waterLevelValue < 0) {
      setError("Rainfall and water level must be 0 or greater.");
      return;
    }

    setIsAnalyzing(true);
    try {
      const payload = {
        rainfall_mm_per_hour: rainfallValue,
        water_level_cm: waterLevelValue,
        drainage_condition: drainageCondition,
        location_type: locationType,
      };
      if (linkedIncidentId) {
        payload.incident_id = linkedIncidentId;
      }
      const data = await analyzeFloodRisk(payload);
      setResult(data);
      if (linkedIncidentId && onRiskAssessed) {
        await onRiskAssessed(linkedIncidentId, data);
      }
    } catch (err) {
      setError(
        `Could not analyze risk (${err.message}). Make sure the FastAPI backend is running.`
      );
      setResult(null);
    } finally {
      setIsAnalyzing(false);
    }
  }

  const riskLevelClass = result?.risk_level
    ? `severity-${result.risk_level.toLowerCase()}`
    : "severity-moderate";

  return (
    <section className="panel risk-panel" aria-label="Flash-flood risk analyzer">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Explainable Risk Analyzer</h2>
          <p className="panel-subtitle">
            Evaluate urban flash-flood risk via FastAPI scoring engine
          </p>
        </div>
        <span className="panel-tag">POST /api/risk/analyze</span>
      </div>

      <div className="risk-grid">
        <form className="risk-form" onSubmit={handleSubmit}>
          <div className="form-field">
            <label htmlFor="risk-incident-link">
              Record on Incident Timeline (optional)
            </label>
            <select
              id="risk-incident-link"
              value={linkedIncidentId}
              onChange={(e) => setLinkedIncidentId(e.target.value)}
            >
              <option value="">Standalone calculation (do not link)</option>
              {incidents.map((inc) => (
                <option key={inc.id} value={inc.id}>
                  {inc.id} — {inc.title}
                  {selectedIncidentId === inc.id ? " (Selected)" : ""}
                </option>
              ))}
            </select>
          </div>

          <div className="form-row">
            <div className="form-field">
              <label htmlFor="rainfall-input">Rainfall (mm/hour)</label>
              <input
                id="rainfall-input"
                type="number"
                min="0"
                step="any"
                value={rainfall}
                onChange={(e) => setRainfall(e.target.value)}
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="water-level-input">Water Level (cm)</label>
              <input
                id="water-level-input"
                type="number"
                min="0"
                step="any"
                value={waterLevel}
                onChange={(e) => setWaterLevel(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="form-row">
            <div className="form-field">
              <label htmlFor="drainage-select">Drainage Condition</label>
              <select
                id="drainage-select"
                value={drainageCondition}
                onChange={(e) => setDrainageCondition(e.target.value)}
              >
                <option value="good">Good</option>
                <option value="moderate">Moderate</option>
                <option value="poor">Poor</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="location-select">Location Type</label>
              <select
                id="location-select"
                value={locationType}
                onChange={(e) => setLocationType(e.target.value)}
              >
                <option value="normal">Normal</option>
                <option value="low_lying">Low-Lying</option>
                <option value="underpass">Underpass</option>
              </select>
            </div>
          </div>

          <button
            type="submit"
            className="analyze-button"
            disabled={isAnalyzing}
          >
            {isAnalyzing ? "Analyzing Risk..." : "Analyze Flood Risk"}
          </button>
        </form>

        <div className="risk-result-area">
          {error && (
            <div className="incident-error-banner" role="alert">
              <div>
                <strong>Analysis Error:</strong> {error}
              </div>
            </div>
          )}

          {isAnalyzing ? (
            <div className="incident-state-box" role="status">
              Calculating risk score via FastAPI backend...
            </div>
          ) : result ? (
            <div className="risk-result-card">
              <div className="risk-result-header">
                <div>
                  <span className="stat-label">Calculated Risk Score</span>
                  <div className="risk-score-value">
                    {result.risk_score}
                    <span className="risk-score-scale"> / 100</span>
                  </div>
                </div>
                <span className={`severity-badge ${riskLevelClass}`}>
                  {result.risk_level}
                </span>
              </div>

              <div className="risk-action-box">
                <p className="risk-section-label">Recommended Action</p>
                <p className="risk-action-text">{result.recommended_action}</p>
              </div>

              <div className="risk-factors-section">
                <p className="risk-section-label">Contributing Factors</p>
                <ul className="risk-factors-list">
                  {(result.contributing_factors || []).map((item) => (
                    <li key={item.factor} className="risk-factor-item">
                      <div className="risk-factor-top">
                        <span className="risk-factor-name">
                          {formatFactorLabel(item.factor)}
                        </span>
                        <span className="risk-factor-points">
                          +{item.weighted_contribution} pts ({item.weight_percent}%)
                        </span>
                      </div>
                      <p className="risk-factor-detail">
                        Input: <strong>{item.input_value}</strong> · Normalized:{" "}
                        {item.normalized_score}/100
                      </p>
                      <p className="risk-factor-explanation">{item.explanation}</p>
                    </li>
                  ))}
                </ul>
              </div>

              {result.threshold_disclaimer && (
                <p className="risk-disclaimer">{result.threshold_disclaimer}</p>
              )}
            </div>
          ) : (
            <div className="incident-state-box">
              Enter conditions on the left and click{" "}
              <strong>Analyze Flood Risk</strong> to inspect the backend score and
              factor breakdown.
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
