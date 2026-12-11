import createClient, { type Middleware } from "openapi-fetch";
import type { paths } from "./schema";

function getCookie(name: string): string | null {
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=")[1]) : null;
}

const csrfMiddleware: Middleware = {
  async onRequest({ request }) {
    const method = request.method.toUpperCase();
    if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
      const token = getCookie("csrftoken");
      if (token) {
        request.headers.set("X-CSRFToken", token);
      }
    }
    return request;
  },
};

export const apiClient = createClient<paths>({
  baseUrl: "/",
  credentials: "same-origin",
});

apiClient.use(csrfMiddleware);
