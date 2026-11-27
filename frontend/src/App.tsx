import { useEffect, useState } from "react";

type Health = { status: string; ollama: string };

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/health")
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setError("Backend not reachable"));
  }, []);

  return (
    <div className="p-8">
      <h1 className="text-2xl font-bold">JobShield</h1>
      {error && <p className="text-red-600">{error}</p>}
      {health && (
        <p>Backend: {health.status} | Ollama: {health.ollama}</p>
      )}
    </div>
  );
}