export default function IncidentFilters({
  searchQuery = "",
  onSearchChange,
  severityFilter = "ALL",
  statusFilter = "ALL",
  onSeverityChange,
  onStatusChange,
  onReset,
  filteredCount = 0,
  totalCount = 0,
}) {
  const hasFilters =
    searchQuery.trim() !== "" ||
    severityFilter !== "ALL" ||
    statusFilter !== "ALL";

  return (
    <section className="filter-bar" aria-label="Filter incidents">
      <div className="filter-controls">
        {onSearchChange && (
          <div className="filter-group filter-group--search">
            <label htmlFor="filter-search">Search</label>
            <input
              id="filter-search"
              type="search"
              className="filter-search-input"
              placeholder="Search ID, title, or location..."
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
            />
          </div>
        )}

        <div className="filter-group">
          <label htmlFor="filter-severity">Severity</label>
          <select
            id="filter-severity"
            value={severityFilter}
            onChange={(e) => onSeverityChange && onSeverityChange(e.target.value)}
          >
            <option value="ALL">All Severities</option>
            <option value="LOW">LOW</option>
            <option value="MODERATE">MODERATE</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="filter-status">Verification Status</label>
          <select
            id="filter-status"
            value={statusFilter}
            onChange={(e) => onStatusChange && onStatusChange(e.target.value)}
          >
            <option value="ALL">All Statuses</option>
            <option value="UNVERIFIED">UNVERIFIED</option>
            <option value="VERIFIED">VERIFIED</option>
            <option value="MANUAL_REVIEW">MANUAL_REVIEW</option>
            <option value="REJECTED">REJECTED</option>
          </select>
        </div>

        {hasFilters && onReset && (
          <button
            type="button"
            className="filter-reset-button"
            onClick={onReset}
          >
            Reset Filters
          </button>
        )}
      </div>

      <span className="filter-summary">
        Showing <strong>{filteredCount}</strong> of <strong>{totalCount}</strong>{" "}
        incidents on map &amp; list
      </span>
    </section>
  );
}
