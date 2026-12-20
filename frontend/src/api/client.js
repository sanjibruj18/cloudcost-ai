// All communication with the FastAPI backend goes through this file.
// The address can be changed with VITE_API_URL; the default is the local backend.
export const API_BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, { status = 0, errors = [], warnings = [] } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status; // 0 = the backend could not be reached
    this.errors = errors; // validation errors from a rejected upload (HTTP 422)
    this.warnings = warnings;
  }
}

function messageFromBody(body, status) {
  if (body && typeof body.detail === "string") return body.detail;
  if (body && Array.isArray(body.detail)) {
    return body.detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
  }
  return `The server returned an error (HTTP ${status}).`;
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, options);
  } catch {
    throw new ApiError(`Cannot reach the backend at ${API_BASE}. Is it running?`, { status: 0 });
  }

  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    throw new ApiError(messageFromBody(body, response.status), {
      status: response.status,
      errors: body && Array.isArray(body.errors) ? body.errors : [],
      warnings: body && Array.isArray(body.warnings) ? body.warnings : [],
    });
  }
  return body;
}

export function apiGet(path, params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") query.append(key, value);
  });
  const suffix = query.toString() ? `?${query}` : "";
  return request(`${path}${suffix}`);
}

export function apiUpload(path, file) {
  const form = new FormData();
  form.append("file", file); // the browser sets the multipart headers itself
  return request(path, { method: "POST", body: form });
}

// The endpoints that exist in the backend so far
export const getHealth = () => apiGet("/health");
export const getCostSummary = (filters) => apiGet("/cost/summary", filters);
export const uploadDataset = (file) => apiUpload("/datasets/upload", file);