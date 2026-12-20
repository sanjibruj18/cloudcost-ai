import { useRef, useState } from "react";
import { uploadDataset } from "../api/client.js";

function errorTitle(status) {
  if (status === 0) return "Cannot reach the backend";
  if (status === 413) return "The file is too large";
  if (status === 422) return "The file was rejected";
  if (status === 503) return "The database is not available";
  return "The upload failed";
}

export default function Upload() {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  // phase: idle | uploading | success | error
  const [state, setState] = useState({ phase: "idle" });

  function chooseFile(event) {
    const chosen = event.target.files && event.target.files[0];
    setFile(chosen || null);
    setState({ phase: "idle" });
  }

  async function send() {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setState({ phase: "error", status: 422, message: "Only .csv files can be uploaded.", errors: [], warnings: [] });
      return;
    }
    setState({ phase: "uploading" });
    try {
      const result = await uploadDataset(file);
      setState({ phase: "success", result });
      setFile(null);
      if (inputRef.current) inputRef.current.value = "";
    } catch (error) {
      setState({
        phase: "error",
        status: error.status,
        message: error.message,
        errors: error.errors || [],
        warnings: error.warnings || [],
      });
    }
  }

  const uploading = state.phase === "uploading";

  return (
    <section>
      <h1>Upload</h1>
      <p className="subtitle">
        Upload a billing CSV file. It is fully validated, and nothing is stored if it is invalid.
        The required columns and rules are described in <code>docs\data_schema.md</code>.
      </p>

      <div className="card">
        <p>
          A valid upload is stored as a new dataset. The newest dataset is the one the other screens
          use.
        </p>
        <div className="upload-row">
          <input
            ref={inputRef}
            type="file"
            accept=".csv"
            onChange={chooseFile}
            disabled={uploading}
            aria-label="Choose a billing CSV file"
          />
          <button type="button" className="btn" onClick={send} disabled={!file || uploading}>
            {uploading ? "Uploading..." : "Upload"}
          </button>
        </div>
        {file && !uploading && <p className="muted">Selected: {file.name}</p>}
      </div>

      {state.phase === "success" && (
        <div className="alert ok" role="status">
          <h2>Upload successful</h2>
          <dl className="facts">
            <dt>Dataset id</dt>
            <dd>{state.result.dataset_id}</dd>
            <dt>File name</dt>
            <dd>{state.result.filename}</dd>
            <dt>Rows</dt>
            <dd>{Number(state.result.row_count).toLocaleString("en-US")}</dd>
            <dt>Days</dt>
            <dd>{Number(state.result.n_days).toLocaleString("en-US")}</dd>
            <dt>Date range</dt>
            <dd>
              {state.result.date_min} to {state.result.date_max}
            </dd>
            <dt>Services</dt>
            <dd>{(state.result.services || []).join(", ")}</dd>
            <dt>Dataset type</dt>
            <dd>{state.result.dataset_type}</dd>
          </dl>
          {state.result.warnings && state.result.warnings.length > 0 && (
            <>
              <p style={{ marginTop: 12 }}>Warnings:</p>
              <ul>
                {state.result.warnings.map((warning, index) => (
                  <li key={index}>{warning}</li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}

      {state.phase === "error" && (
        <div className="alert error" role="alert">
          <h2>{errorTitle(state.status)}</h2>
          <p>{state.message}</p>
          {state.errors.length > 0 && (
            <ul>
              {state.errors.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          )}
          {state.warnings.length > 0 && (
            <>
              <p style={{ marginTop: 10 }}>Warnings:</p>
              <ul>
                {state.warnings.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </section>
  );
}