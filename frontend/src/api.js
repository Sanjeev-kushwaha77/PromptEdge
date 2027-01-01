// PromptEdge — API client
// Central place for all backend calls. Handles JWT storage + auth header.

const API_BASE = "http://localhost:8000";
const TOKEN_KEY = "promptedge_jwt";

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (res.status === 401) {
    clearToken();
    // Redirect to login (unless we're already on login page)
    if (window.location.pathname !== "/login") {
      window.location.href = "/login";
    }
    throw new Error("Session expired — please log in again");
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (!res.ok) {
    const detail = data?.detail || `HTTP ${res.status}`;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

// ----- Auth -----
export async function login(username, password) {
  const data = await request("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  setToken(data.access_token);
  return data;
}

export async function getMe() {
  return request("/api/auth/me");
}

// ----- Events -----
export async function getEvents({ limit = 50, offset = 0, action = null } = {}) {
  const params = new URLSearchParams({ limit, offset });
  if (action) params.append("action_filter", action);
  return request(`/api/events?${params.toString()}`);
}

export async function setVerdict(eventId, verdict, note = null, createException = true, exceptionDays = 7) {
  return request(`/api/events/${eventId}/verdict`, {
    method: "PATCH",
    body: JSON.stringify({
      verdict,
      note,
      create_exception: createException,
      exception_days: exceptionDays,
    }),
  });
}
export async function getEventEvidence(eventId) {
  return request(`/api/events/${eventId}/evidence`);
}

// ----- Stats -----
export async function getStats() {
  return request("/api/stats/summary");
}
export async function getTopRules(limit = 5) {
  return request(`/api/stats/rules?limit=${limit}`);
}
export async function getTimeline(hours = 24) {
  return request(`/api/stats/timeline?hours=${hours}`);
}

// ----- Clients -----
export async function getClients() {
  return request("/api/clients");
}

export async function createClient(payload) {
  return request("/api/clients", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
export async function toggleClient(clientId, isActive) {
  return request(`/api/clients/${clientId}/toggle`, {
    method: "PATCH",
    body: JSON.stringify({ is_active: isActive }),
  });
}

// ----- Exceptions -----
export async function getExceptions() {
  return request("/api/exceptions");
}

export async function createException(payload) {
  return request("/api/exceptions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function deleteException(id) {
  return request(`/api/exceptions/${id}`, { method: "DELETE" });
}