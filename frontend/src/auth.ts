import Keycloak from "keycloak-js";

const enabled = import.meta.env.VITE_AUTH_ENABLED !== "false";

const keycloak = enabled
  ? new Keycloak({
      url: import.meta.env.VITE_KEYCLOAK_URL ?? "http://localhost:8080",
      realm: import.meta.env.VITE_KEYCLOAK_REALM ?? "dashboard",
      clientId: import.meta.env.VITE_KEYCLOAK_CLIENT_ID ?? "dashboard-frontend",
    })
  : null;

export async function initAuth(): Promise<string> {
  if (!keycloak) return "dev";
  await keycloak.init({ onLoad: "login-required", pkceMethod: "S256", checkLoginIframe: false });
  setInterval(() => keycloak.updateToken(60).catch(() => keycloak.login()), 30_000);
  return keycloak.tokenParsed?.preferred_username ?? "user";
}

export function token(): string | undefined {
  return keycloak?.token;
}

export function logout(): void {
  keycloak?.logout();
}
