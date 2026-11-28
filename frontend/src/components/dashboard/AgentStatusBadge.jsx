const AGENT_STATUS_LABELS = {
  VERIFICATION: "Verification",
  RISK_ASSESSMENT: "Risk Assessment",
  RECOMMENDATION: "Recommendation",
  AWAITING_HUMAN_APPROVAL: "Awaiting Human Approval",
  MANUAL_REVIEW_REQUIRED: "Manual Review Required",
  WORKFLOW_ERROR: "Workflow Error",
};

export default function AgentStatusBadge({ agentStatus }) {
  if (!agentStatus) return null;

  const normalized = String(agentStatus).toUpperCase();
  const label = AGENT_STATUS_LABELS[normalized] || normalized;
  const cssClass = `agent-${normalized.toLowerCase()}`;

  return <span className={`agent-badge ${cssClass}`}>{label}</span>;
}
