export default function StatCards({
  cards,
  totalIncidents = 0,
  criticalIncidents = 0,
  verifiedIncidents = 0,
  manualReviewIncidents = 0,
  pendingApprovals = 0,
  onCardClick,
}) {
  const computedCards = Array.isArray(cards)
    ? cards
    : [
        {
          id: "all",
          label: "Total Incidents",
          value: totalIncidents,
          detail: "Click to show all monitored reports",
          tone: "info",
        },
        {
          id: "critical",
          label: "Critical Severity",
          value: criticalIncidents,
          detail: "High-priority flash-flood alerts",
          tone: "critical",
        },
        {
          id: "verified",
          label: "Verified Reports",
          value: verifiedIncidents,
          detail: "Passed deterministic validation",
          tone: "verified",
        },
        {
          id: "review",
          label: "Unverified / Review",
          value: manualReviewIncidents,
          detail: "Awaiting verification or human triage",
          tone: "warning",
        },
        {
          id: "approvals",
          label: "Pending HITL Approval",
          value: pendingApprovals,
          detail: "Actions awaiting operator decision",
          tone: "high",
        },
      ];

  return (
    <section className="stats-grid" aria-label="Flood risk overview metrics">
      {computedCards.map((card) => {
        const isInteractive = typeof onCardClick === "function";
        const Tag = isInteractive ? "button" : "article";

        return (
          <Tag
            key={card.id}
            type={isInteractive ? "button" : undefined}
            className={`stat-card stat-card--${card.tone} ${
              isInteractive ? "stat-card--interactive" : ""
            }`}
            onClick={isInteractive ? () => onCardClick(card.id) : undefined}
          >
            <p className="stat-label">{card.label}</p>
            <p className="stat-value">{card.value}</p>
            <p className="stat-detail">{card.detail}</p>
          </Tag>
        );
      })}
    </section>
  );
}
