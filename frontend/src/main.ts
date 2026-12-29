import { bootstrapApplication } from "@angular/platform-browser";
import { ErrorHandler } from "@angular/core";
import { provideRouter } from "@angular/router";
import {
  provideHttpClient,
  withInterceptors,
  withXsrfConfiguration,
} from "@angular/common/http";
import { App } from "./app/app";
import { routes } from "./app/routes";
import { track, Activity } from "./app/network";
bootstrapApplication(App, {
  providers: [
    provideRouter(routes),
    provideHttpClient(
      withInterceptors([track]),
      withXsrfConfiguration({
        cookieName: "csrftoken",
        headerName: "X-CSRFToken",
      }),
    ),
    { provide: ErrorHandler, useExisting: Activity },
  ],
});
