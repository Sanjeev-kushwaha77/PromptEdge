import { Navigate } from "react-router-dom";
import { getToken, clearToken } from "../api";

/**
 * Decode the JWT payload (middle segment) to check expiry.
 * Doesn't verify the signature — just reads the exp claim.
 * The backend still validates the token on every API call.
 */
function isTokenExpired(token) {
  if (!token) return true;
  try {
    const payloadB64 = token.split(".")[1];
    if (!payloadB64) return true;
    // Base64 URL → JSON
    const payload = JSON.parse(
      atob(payloadB64.replace(/-/g, "+").replace(/_/g, "/"))
    );
    if (!payload.exp) return false;  // no expiry → treat as not expired
    return payload.exp * 1000 < Date.now();
  } catch {
    return true;  // can't decode → treat as expired
  }
}

export default function ProtectedRoute({ children }) {
  const token = getToken();
  if (!token || isTokenExpired(token)) {
    clearToken();
    return <Navigate to="/login" replace />;
  }
  return children;
}