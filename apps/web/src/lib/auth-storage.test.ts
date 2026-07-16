import { describe, expect, it } from "vitest";

import { clearAccessToken, readAccessToken, saveAccessToken, type TokenStorage } from "./auth-storage";

class MemoryStorage implements TokenStorage {
  private readonly values = new Map<string, string>();

  getItem(key: string): string | null {
    return this.values.get(key) ?? null;
  }

  removeItem(key: string): void {
    this.values.delete(key);
  }

  setItem(key: string, value: string): void {
    this.values.set(key, value);
  }
}

describe("auth storage", () => {
  it("saves, reads, and clears the access token", () => {
    const storage = new MemoryStorage();

    expect(readAccessToken(storage)).toBeNull();

    saveAccessToken("token-123", storage);
    expect(readAccessToken(storage)).toBe("token-123");

    clearAccessToken(storage);
    expect(readAccessToken(storage)).toBeNull();
  });
});
