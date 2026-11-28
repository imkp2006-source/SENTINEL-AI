// Sample dashboard data for the initial SENTINEL AI UI.
// Later, this can be replaced with live data from the FastAPI backend.

export const DASHBOARD_CARDS = [
  {
    id: "overall-risk",
    label: "Overall Risk",
    value: "High",
    detail: "Index 76 / 100 · Heavy rainfall expected",
    tone: "high",
  },
  {
    id: "active-incidents",
    label: "Active Incidents",
    value: "4",
    detail: "2 critical/high priority zones",
    tone: "critical",
  },
  {
    id: "high-risk-zones",
    label: "High-Risk Zones",
    value: "6",
    detail: "Low-lying & underpass corridors",
    tone: "warning",
  },
  {
    id: "reports",
    label: "Reports",
    value: "18",
    detail: "Sample citizen & sensor alerts",
    tone: "info",
  },
];

export const SAMPLE_INCIDENTS = [
  {
    id: "INC-101",
    title: "[DEMO FALLBACK] Underpass Waterlogging",
    location: "Sector 4 Civic Underpass",
    description: "Demo fallback item: Rapid runoff accumulation blocking traffic.",
    latitude: 12.9716,
    longitude: 77.5946,
    severity: "CRITICAL",
    status: "VERIFIED",
    createdAt: "Demo fallback data",
    isSample: true,
  },
  {
    id: "INC-102",
    title: "[DEMO FALLBACK] Storm Drain Overflow",
    location: "Market Road Junction",
    description: "Demo fallback item: Culvert capacity exceeded after heavy rain.",
    latitude: 12.9784,
    longitude: 77.6032,
    severity: "HIGH",
    status: "VERIFIED",
    createdAt: "Demo fallback data",
    isSample: true,
  },
  {
    id: "INC-103",
    title: "[DEMO FALLBACK] Low-Lying Street Flooding",
    location: "Riverside Colony Block B",
    description: "Demo fallback item: Citizen report of curb-level standing water.",
    latitude: 12.9635,
    longitude: 77.5861,
    severity: "MODERATE",
    status: "UNVERIFIED",
    createdAt: "Demo fallback data",
    isSample: true,
  },
  {
    id: "INC-104",
    title: "[DEMO FALLBACK] Sub-Station Perimeter Runoff",
    location: "East Grid Station Access Road",
    description: "Demo fallback item: Surface water near utility perimeter gate.",
    latitude: 12.9752,
    longitude: 77.6118,
    severity: "HIGH",
    status: "VERIFIED",
    createdAt: "Demo fallback data",
    isSample: true,
  },
];
