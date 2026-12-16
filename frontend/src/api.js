export async function createProfile(file) {
  const body = new FormData();
  body.append("file", file);
  let res;
  try {
    res = await fetch("/api/resume", {
      method: "POST",
      body,
      signal: AbortSignal.timeout(100_000),
    });
  } catch {
    throw new Error("Could not reach the server. Please try again.");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok || !data) {
    throw new Error(data?.error?.message ?? "Something went wrong. Please try again.");
  }
  return data;
}
