import { ErrorHandler, inject, Injectable, signal } from "@angular/core";
import { HttpClient, HttpInterceptorFn } from "@angular/common/http";
import { finalize, map, timeout } from "rxjs";
import { environment } from "../environment";

@Injectable({ providedIn: "root" })
export class Activity extends ErrorHandler {
  pending = signal(0);
  error = signal(false);
  override handleError() {
    this.error.set(true);
  }
}
export const track: HttpInterceptorFn = (request, next) => {
  const state = inject(Activity);
  state.pending.update((n) => n + 1);
  return next(request).pipe(finalize(() => state.pending.update((n) => n - 1)));
};
@Injectable({ providedIn: "root" })
export class HealthService {
  private http = inject(HttpClient);
  check() {
    return this.http.get<{ status: string }>(environment.api + "/health/").pipe(
      timeout(5000),
      map((data) => data.status === "ok"),
    );
  }
}
