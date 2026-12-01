/**
 * API client wrapper for StudyPulse AI Flask backend.
 */
const api = {
  async request(path, options = {}) {
    const config = {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      credentials: "same-origin",
      ...options,
    };
    if (config.body && typeof config.body !== "string") {
      config.body = JSON.stringify(config.body);
    }

    const res = await fetch(`/api${path}`, config);
    const contentType = res.headers.get("content-type") || "";
    const payload = contentType.includes("application/json")
      ? await res.json()
      : { error: await res.text() };

    if (!res.ok) {
      const err = new Error(payload.error || `Request failed (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return payload;
  },

  get(path) {
    return this.request(path, { method: "GET" });
  },
  post(path, body = {}) {
    return this.request(path, { method: "POST", body });
  },
  put(path, body = {}) {
    return this.request(path, { method: "PUT", body });
  },
  del(path) {
    return this.request(path, { method: "DELETE" });
  },
};
