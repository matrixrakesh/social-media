import { apiClient, refreshAccessToken, setAccessToken } from "./apiClient";

let restoreInFlight = null;

export async function login(email, password) {
  const { data } = await apiClient.post(
    "/auth/login/",
    { email, password },
    { skipAuth: true }
  );
  setAccessToken(data.access);
  return data.user;
}

export async function register(payload) {
  const { data } = await apiClient.post("/auth/register/", payload, { skipAuth: true });
  return data;
}

export async function restoreSession() {
  if (!restoreInFlight) {
    restoreInFlight = (async () => {
      try {
        const nextAccess = await refreshAccessToken();
        if (!nextAccess) {
          setAccessToken(null);
          return { user: null, error: null };
        }
        const { data: me } = await apiClient.get("/auth/me/");
        return { user: me, error: null };
      } catch (err) {
        setAccessToken(null);
        if (err.response?.status === 401) {
          return { user: null, error: null };
        }
        return { user: null, error: err };
      }
    })().finally(() => {
      restoreInFlight = null;
    });
  }
  return restoreInFlight;
}

export async function logout() {
  try {
    await apiClient.post("/auth/logout/");
  } finally {
    setAccessToken(null);
  }
}
