import { useEffect, useState } from "react";

export default function UploadZone({ onFile, loading, error }) {
  const [dragging, setDragging] = useState(false);
  const pick = (files) => !loading && files?.[0] && onFile(files[0]);

  // Without this, a file dropped just outside the zone makes the browser leave the app to open it.
  useEffect(() => {
    const block = (e) => e.preventDefault();
    window.addEventListener("dragover", block);
    window.addEventListener("drop", block);
    return () => {
      window.removeEventListener("dragover", block);
      window.removeEventListener("drop", block);
    };
  }, []);

  return (
    <main className="min-h-screen grid place-items-center bg-slate-50 p-6">
      <div className="w-full max-w-lg text-center">
        <span className="inline-block rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold tracking-wide text-indigo-700 uppercase">
          Resume to Portfolio
        </span>
        <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          Build Your Digital Identity
        </h1>
        <p className="mt-2 text-slate-600">
          Upload your PDF resume and get a clean portfolio website in seconds.
        </p>

        <label
          onDragOver={(e) => {
            e.preventDefault();
            if (!loading) setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            pick(e.dataTransfer.files);
          }}
          className={`mt-8 block rounded-2xl border-2 border-dashed bg-white p-10 transition-colors focus-within:ring-2 focus-within:ring-indigo-500 ${
            loading
              ? "cursor-wait border-indigo-300 bg-indigo-50/30"
              : dragging
                ? "cursor-pointer border-indigo-500 bg-indigo-50/40"
                : "cursor-pointer border-slate-300 hover:border-indigo-500"
          }`}
        >
          <input
            type="file"
            accept="application/pdf,.pdf"
            className="sr-only"
            disabled={loading}
            onChange={(e) => {
              pick(e.target.files);
              e.target.value = "";
            }}
          />
          <div className="mx-auto mb-3 flex size-12 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
            <svg
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
              strokeWidth={1.75}
              stroke="currentColor"
              className="size-6"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m6.75 12-3-3m0 0-3 3m3-3v6m-1.5-15H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z"
              />
            </svg>
          </div>
          <span className="block font-medium text-slate-800">
            {loading ? "Building your portfolio…" : "Drop a PDF here or click to browse"}
          </span>
          <span className="mt-1 block text-sm text-slate-500">
            PDF only, up to 5 MB and 5 pages
          </span>
          {loading && (
            <span
              aria-label="Loading"
              className="mx-auto mt-4 block size-8 animate-spin rounded-full border-4 border-indigo-200 border-t-indigo-600"
            />
          )}
        </label>

        {error && (
          <p role="alert" className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}

        <p className="mt-4 text-xs text-slate-500">
          Your resume text is sent to an AI service for parsing and is not stored by this app.
        </p>
      </div>
    </main>
  );
}
