// The six screens from the plan. `ready` = the backend endpoint for it already exists.
export const SCREENS = [
  {
    id: "overview",
    label: "Overview",
    ready: true,
    endpoint: "GET /cost/summary",
    summary: "Total cost, daily average, service breakdown and the daily cost trend.",
  },
  {
    id: "upload",
    label: "Upload",
    ready: true,
    endpoint: "POST /datasets/upload",
    summary: "Upload a billing CSV file. It is fully validated, and nothing is stored if it is invalid.",
  },
  {
    id: "cost",
    label: "Cost explorer",
    ready: true,
    endpoint: "GET /cost/summary with filters",
    summary: "Explore costs by service, region, environment and date range.",
  },
  {
    id: "forecast",
    label: "Forecast",
    ready: false,
    note: "The forecast endpoint is not built yet (planned for Step 7D).",
    summary: "Actual and predicted daily cost, and a comparison of the forecasting models.",
  },
  {
    id: "anomalies",
    label: "Anomalies",
    ready: false,
    note: "The anomaly endpoint is not built yet (planned for Step 8).",
    summary: "Unusual cost days, with the threshold line and a table of flagged days.",
  },
  {
    id: "recommendations",
    label: "Recommendations",
    ready: false,
    note: "The recommendation endpoints are not built yet (planned for Step 9).",
    summary: "Advisory savings actions with evidence, and a human review of each one.",
  },
];