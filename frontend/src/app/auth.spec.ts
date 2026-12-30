import { provideHttpClient, withXsrfConfiguration } from "@angular/common/http";
import {
  HttpTestingController,
  provideHttpClientTesting,
} from "@angular/common/http/testing";
import { TestBed } from "@angular/core/testing";
import { provideRouter } from "@angular/router";
import { RouterTestingHarness } from "@angular/router/testing";
import { beforeEach, afterEach, describe, expect, it } from "vitest";
import { AuthService } from "./auth";
import { routes } from "./routes";

describe("GitHub sessions", () => {
  let http: HttpTestingController;
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        provideHttpClient(
          withXsrfConfiguration({
            cookieName: "csrftoken",
            headerName: "X-CSRFToken",
          }),
        ),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpTestingController);
  });
  afterEach(() => {
    document.cookie = "csrftoken=; Max-Age=0; path=/";
    http.verify();
  });

  it("loads the cookie session and signs out with CSRF protection", () => {
    const auth = TestBed.inject(AuthService);
    http
      .expectOne({ method: "GET", url: "/api/v1/auth/me" })
      .flush({ user: { username: "octo" }, workspaces: [] });
    expect(auth.user()?.username).toBe("octo");
    document.cookie = "csrftoken=example; path=/";
    auth.logout();
    const logout = http.expectOne({
      method: "POST",
      url: "/api/v1/auth/logout",
    });
    expect(logout.request.headers.get("X-CSRFToken")).toBe("example");
    logout.flush(null, { status: 204, statusText: "No Content" });
    expect(auth.user()).toBeNull();
  });

  it("does not claim success after a rejected logout", () => {
    const auth = TestBed.inject(AuthService);
    http
      .expectOne("/api/v1/auth/me")
      .flush({ user: { username: "octo" }, workspaces: [] });
    auth.logout();
    http
      .expectOne("/api/v1/auth/logout")
      .flush({}, { status: 403, statusText: "Forbidden" });
    expect(auth.user()?.username).toBe("octo");
    expect(auth.error()).toContain("could not be confirmed");
  });

  it("offers a fresh sign-in after a failed browser callback", async () => {
    const harness = await RouterTestingHarness.create("/login?error=rejected");
    http
      .expectOne("/api/v1/auth/me")
      .flush({}, { status: 401, statusText: "Unauthorized" });
    harness.detectChanges();
    expect(harness.routeNativeElement?.textContent).toContain(
      "canceled or expired",
    );
    expect(
      harness.routeNativeElement?.querySelector("a")?.getAttribute("href"),
    ).toBe("/api/v1/auth/github/start");
  });
});
