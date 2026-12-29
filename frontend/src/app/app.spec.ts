import { TestBed } from "@angular/core/testing";
import { provideHttpClient, withInterceptors } from "@angular/common/http";
import {
  HttpTestingController,
  provideHttpClientTesting,
} from "@angular/common/http/testing";
import { provideRouter, Router } from "@angular/router";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./app";
import { routes } from "./routes";
import { Activity, HealthService, track } from "./network";
describe("workspace", () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        provideHttpClient(withInterceptors([track])),
        provideHttpClientTesting(),
      ],
    });
  });
  it("renders navigation and loads planned routes", async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    await TestBed.inject(Router).navigateByUrl("/issues");
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelectorAll("nav a")).toHaveLength(7);
    expect(fixture.nativeElement.querySelector("h1").textContent).toBe(
      "Issues",
    );
    expect(fixture.nativeElement.querySelector("main").textContent).toContain(
      "Planned feature",
    );
  });
  it("checks the API and releases the loading indicator", () => {
    const result = vi.fn();
    TestBed.inject(HealthService).check().subscribe(result);
    expect(TestBed.inject(Activity).pending()).toBe(1);
    TestBed.inject(HttpTestingController)
      .expectOne({ method: "GET", url: "/api/v1/health/" })
      .flush({ status: "ok" });
    expect(result).toHaveBeenCalledWith(true);
    expect(TestBed.inject(Activity).pending()).toBe(0);
  });
  it("recovers after a failed health request", () => {
    vi.useFakeTimers();
    try {
      const fixture = TestBed.createComponent(App);
      fixture.detectChanges();
      vi.advanceTimersByTime(1);
      const http = TestBed.inject(HttpTestingController);
      http
        .expectOne("/api/v1/health/")
        .flush({}, { status: 503, statusText: "Unavailable" });
      fixture.detectChanges();
      expect(fixture.nativeElement.textContent).toContain("API Offline");
      vi.advanceTimersByTime(30000);
      http.expectOne("/api/v1/health/").flush({ status: "ok" });
      fixture.detectChanges();
      expect(fixture.nativeElement.textContent).toContain("API Online");
    } finally {
      vi.useRealTimers();
    }
  });
});
