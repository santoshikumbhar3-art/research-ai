// Cognito USER_PASSWORD_AUTH over plain fetch (no SDK). Tokens live in sessionStorage (cleared when the tab closes).
export const AUTH_MODE = (import.meta.env.VITE_AUTH_MODE as string) || "local";
const REGION = (import.meta.env.VITE_COGNITO_REGION as string) || "ap-south-1";
const CLIENT_ID = (import.meta.env.VITE_COGNITO_CLIENT_ID as string) || "";
const KEY = "rip.accessToken";

export const getToken = (): string | null => sessionStorage.getItem(KEY);
export const logout = () => sessionStorage.removeItem(KEY);

export async function login(username: string, password: string): Promise<void> {
  const res = await fetch(`https://cognito-idp.${REGION}.amazonaws.com/`, {
    method: "POST",
    headers: { "Content-Type": "application/x-amz-json-1.1", "X-Amz-Target": "AWSCognitoIdentityProviderService.InitiateAuth" },
    body: JSON.stringify({ AuthFlow: "USER_PASSWORD_AUTH", ClientId: CLIENT_ID, AuthParameters: { USERNAME: username, PASSWORD: password } }),
  });
  const body = await res.json();
  if (!res.ok) throw new Error(body.message || "Sign-in failed");
  if (body.ChallengeName) throw new Error(`Unsupported sign-in challenge: ${body.ChallengeName}. Ask an admin to reset your password.`);
  sessionStorage.setItem(KEY, body.AuthenticationResult.AccessToken);
}
