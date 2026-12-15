export const API_URL = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export const API_BASE = API_URL;
export const USER_API = `${API_BASE}/user`;
