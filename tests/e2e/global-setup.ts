import { spawn } from "node:child_process";

/**
 * Spawn the deterministic Temporal worker for the suite. Playwright's webServer
 * handles the web app; the worker has no port to await, so it lives here. If one
 * is already running (local iteration), the new one simply shares the task queue.
 */
export default async function globalSetup() {
  const worker = spawn("uv", ["run", "python", "-m", "tests.e2e._fake_worker"], {
    stdio: "ignore",
    detached: true,
  });
  worker.unref();
  process.env.FYOA_E2E_WORKER_PID = String(worker.pid);
  return async () => {
    if (worker.pid) process.kill(-worker.pid, "SIGTERM");
  };
}
