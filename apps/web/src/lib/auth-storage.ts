export const ACCESS_TOKEN_KEY = "gmail-support-agent.access-token";

export type TokenStorage = Pick<Storage, "getItem" | "removeItem" | "setItem">;

export function getBrowserStorage(): TokenStorage | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage;
}

export function saveAccessToken(token: string, storage = getBrowserStorage()): void {
  storage?.setItem(ACCESS_TOKEN_KEY, token);
}

export function readAccessToken(storage = getBrowserStorage()): string | null {
  return storage?.getItem(ACCESS_TOKEN_KEY) ?? null;
}

export function clearAccessToken(storage = getBrowserStorage()): void {
  storage?.removeItem(ACCESS_TOKEN_KEY);
}
