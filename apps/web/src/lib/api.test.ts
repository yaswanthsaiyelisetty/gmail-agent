import { describe, expect, it } from "vitest";

import { buildApiUrl } from "./api";

describe("buildApiUrl", () => {
  it("joins a base URL and absolute path", () => {
    expect(buildApiUrl("/auth/login", "http://localhost:8000/api/v1")).toBe(
      "http://localhost:8000/api/v1/auth/login",
    );
  });

  it("normalizes trailing and leading slashes", () => {
    expect(buildApiUrl("workspaces/current", "http://localhost:8000/api/v1/")).toBe(
      "http://localhost:8000/api/v1/workspaces/current",
    );
  });
});
