export default function WorkflowStepper({
  incident,
  recommendation,
  timelineEvents = [],
  riskAssessment = null,
}) {
  if (!incident) return null;

  const hasRiskEvent = timelineEvents.some((evt) => evt.stage === "RISK_ASSESSED");
  const riskAssessed =
    Boolean(riskAssessment) ||
    hasRiskEvent ||
    (recommendation?.riskScore !== null && recommendation?.riskScore !== undefined) ||
    Boolean(recommendation?.riskLevel);

  let riskDetail = "Not assessed";
  if (riskAssessment) {
    riskDetail = `${riskAssessment.risk_level} (${riskAssessment.risk_score}/100)`;
  } else if (
    recommendation?.riskScore !== null &&
    recommendation?.riskScore !== undefined
  ) {
    riskDetail = `${recommendation.riskLevel} (${recommendation.riskScore}/100)`;
  } else if (hasRiskEvent) {
    const latestRisk = timelineEvents
      .filter((evt) => evt.stage === "RISK_ASSESSED")
      .slice(-1)[0];
    riskDetail = latestRisk?.status || "Assessed";
  }

  let verifyState = "pending";
  if (incident.status === "VERIFIED") verifyState = "done";
  else if (incident.status === "MANUAL_REVIEW") verifyState = "attention";
  else if (incident.status === "REJECTED") verifyState = "rejected";

  const hasRec = Boolean(recommendation);

  let decisionState = "pending";
  let decisionDetail = "Awaiting recommendation";
  if (recommendation) {
    const act = recommendation.actionStatus;
    decisionDetail = act;
    if (act === "APPROVED" || act === "IN_PROGRESS" || act === "COMPLETED") {
      decisionState = "done";
    } else if (act === "REJECTED") {
      decisionState = "rejected";
    } else {
      decisionState = "attention";
    }
  }

  const steps = [
    {
      key: "reported",
      label: "Reported",
      statusText: incident.isSample ? "Sample Seed" : "Submitted",
      state: "done",
    },
    {
      key: "verified",
      label: "Verified",
      statusText: incident.status,
      state: verifyState,
    },
    {
      key: "risk",
      label: "Risk Assessed",
      statusText: riskDetail,
      state: riskAssessed ? "done" : "pending",
    },
    {
      key: "recommended",
      label: "Recommended",
      statusText: hasRec
        ? `${recommendation.recommendationId} · ${recommendation.priority}`
        : "Not generated",
      state: hasRec ? "done" : "pending",
    },
    {
      key: "decision",
      label: "Human Decision",
      statusText: decisionDetail,
      state: decisionState,
    },
  ];

  return (
    <div className="workflow-stepper" aria-label="Incident workflow progress">
      {steps.map((step, index) => (
        <div
          key={step.key}
          className={`workflow-step workflow-step--${step.state}`}
        >
          <div className="workflow-step-top">
            <span className="workflow-step-index">{index + 1}</span>
            <span className="workflow-step-label">{step.label}</span>
          </div>
          <span className="workflow-step-status">{step.statusText}</span>
        </div>
      ))}
    </div>
  );
}
