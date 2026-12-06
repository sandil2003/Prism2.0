import { test as base } from "@playwright/test";

const QA_API_ORIGIN = process.env.E2E_BACKEND_ORIGIN || "http://127.0.0.1:8010";

export const test = base.extend({
  context: async ({ context }, use) => {
    await context.route("http://localhost:8000/**", async (route) => {
      try {
        const req = route.request();
        const targetUrl = req.url().replace("http://localhost:8000", QA_API_ORIGIN);
        const response = await route.fetch({ url: targetUrl });
        await route.fulfill({ response });
      } catch {
        // Ignore disposed/aborted in-flight fetches during navigation or teardown
        await route.abort().catch(() => {});
      }
    });
    await use(context);
    await context.unrouteAll({ behavior: "ignoreErrors" });
  },
});

export { expect } from "@playwright/test";
