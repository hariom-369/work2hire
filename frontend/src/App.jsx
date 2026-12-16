import { useState } from "react";
import { createProfile } from "./api.js";
import UploadZone from "./components/UploadZone.jsx";
import Portfolio from "./components/Portfolio.jsx";

export default function App() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleFile(file) {
    setError("");
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      return setError("Please choose a PDF file.");
    }
    if (file.size > 5 * 1024 * 1024) {
      return setError("The file must be 5 MB or smaller.");
    }
    setLoading(true);
    try {
      setProfile(await createProfile(file));
      window.scrollTo(0, 0);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  if (profile) {
    return <Portfolio profile={profile} onReset={() => setProfile(null)} />;
  }
  return <UploadZone onFile={handleFile} loading={loading} error={error} />;
}
