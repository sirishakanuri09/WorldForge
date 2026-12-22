import { useState, useEffect, useRef } from "react";
import {
  Globe,
  Upload,
  Play,
  Square,
  Image as ImageIcon,
  Gamepad2,
  Activity,
  Gauge,
  Clock,
  Settings,
  Monitor,
  ChevronRight,
  Zap,
  MoveUp,
  MoveDown,
  MoveLeft,
  MoveRight,
  Layers,
  CheckCircle2,
  AlertCircle,
  FolderOpen,
  X,
} from "lucide-react";
import "./App.css";
const API_BASE = "http://127.0.0.1:8000";
function App() {
  const [image, setImage] = useState(null);
  const [running, setRunning] = useState(false);
  const [direction, setDirection] = useState("None");
  const [latency, setLatency] = useState(0);
  const [error, setError] = useState("");
  const [backendConnected, setBackendConnected] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [simulationLoading, setSimulationLoading] = useState(false);
  const [actionCount, setActionCount] = useState(0);
  const [actionHistory, setActionHistory] = useState([]);
  const [totalActions, setTotalActions] = useState(0);
  const inputRef = useRef(null);

  const apiRequest = async (endpoint, options = {}) => {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.detail || "Backend request failed.");
    }

    return data;
  };

  // Check whether the FastAPI backend is available.
  useEffect(() => {
    const checkBackend = async () => {
      try {
        await apiRequest("/health");
        setBackendConnected(true);
      } catch {
        setBackendConnected(false);
      }
    };

    checkBackend();
    const timer = setInterval(checkBackend, 5000);

    return () => clearInterval(timer);
  }, []);

  // Restore previously uploaded environment image from the backend.
  useEffect(() => {
    let active = true;

    const restoreEnvironmentImage = async () => {
      try {
        const response = await fetch(`${API_BASE}/environment/image`);
        if (!response.ok) return;

        const imageBlob = await response.blob();
        const imageUrl = URL.createObjectURL(imageBlob);

        if (active) {
          setImage(imageUrl);
        } else {
          URL.revokeObjectURL(imageUrl);
        }
      } catch {
        // No previously uploaded image is available.
      }
    };

    restoreEnvironmentImage();

    return () => {
      active = false;
    };
  }, []);
  // Synchronize simulation status with the backend.
  useEffect(() => {
    const syncSimulationStatus = async () => {
      try {
        const status = await apiRequest("/simulation/status");
        setRunning(Boolean(status.simulation_running));
      } catch {
        // Keep the current UI state if status synchronization fails.
      }
    };

    syncSimulationStatus();
    const timer = setInterval(syncSimulationStatus, 5000);

    return () => clearInterval(timer);
  }, []);
  // Load recent movement history from the backend.
  useEffect(() => {
    let active = true;

    const loadActionHistory = async () => {
      try {
        const data = await apiRequest("/action/history");
        if (!active) return;

        const history = Array.isArray(data.history) ? data.history : [];
        setActionHistory(history.slice(-8).reverse());
        setTotalActions(Number(data.total_actions) || 0);
      } catch {
        // Keep the last known history if the request fails.
      }
    };

    loadActionHistory();
    const timer = setInterval(loadActionHistory, 5000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  // Release the previous uploaded image URL when it changes or the app closes.
  useEffect(() => {
    return () => {
      if (image) {
        URL.revokeObjectURL(image);
      }
    };
  }, [image]);

  // Keyboard controls: W, A, S, D.
  useEffect(() => {
    if (!running) return undefined;

    const directions = {
      w: { direction: "Forward", action: "W" },
      a: { direction: "Left", action: "A" },
      s: { direction: "Backward", action: "S" },
      d: { direction: "Right", action: "D" },
    };

    const handleKeyDown = async (event) => {
      const target = event.target;

      if (
        target instanceof HTMLElement &&
        (target.isContentEditable ||
          ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
      ) return;

      const movement = directions[event.key.toLowerCase()];
      if (!movement || event.repeat) return;

      event.preventDefault();
      setDirection(movement.direction);
      setError("");

      try {
        const data = await apiRequest("/action", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: movement.action }),
        });

        setLatency(data.latency_ms || 0);
        setActionCount((current) => current + 1);
      } catch (err) {
        setError(err.message || "Keyboard movement failed.");
      }
    };

    const handleKeyUp = (event) => {
      if (["w", "a", "s", "d"].includes(event.key.toLowerCase())) {
        setDirection("None");
      }
    };

    document.addEventListener("keydown", handleKeyDown, true);
    document.addEventListener("keyup", handleKeyUp, true);

    return () => {
      document.removeEventListener("keydown", handleKeyDown, true);
      document.removeEventListener("keyup", handleKeyUp, true);
    };
  }, [running]);
  const uploadImage = async (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      setError("Please select a JPG or PNG image.");
      event.target.value = "";
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Image size must not exceed 5 MB.");
      event.target.value = "";
      return;
    }

    setUploading(true);
    setError("");

    try {
      if (running) {
        await apiRequest("/simulation/stop", { method: "POST" });
        setRunning(false);
      }

      const formData = new FormData();
      formData.append("file", file);

      await apiRequest("/upload-image", {
        method: "POST",
        body: formData,
      });

      const imageUrl = URL.createObjectURL(file);

      setImage(imageUrl);
      setDirection("None");
      setLatency(0);
      setActionCount(0);

      setError("");
    } catch (err) {
      setError(err.message || "Image upload failed.");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const removeImage = () => {
    setImage(null);
    setRunning(false);
    setDirection("None");
    setLatency(0);
    setError("");

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  };

  const startSimulation = async () => {
    if (!image) {
      setError("Please upload an environment image before starting.");
      return;
    }

    if (simulationLoading || running) return;

    setSimulationLoading(true);
    try {
      setError("");
      const data = await apiRequest("/simulation/start", { method: "POST" });
      setRunning(data.status === "running");
      setDirection("None");
      setLatency(0);
      setActionCount(0);
    } catch (err) {
      setError(err.message || "Could not start simulation.");
    } finally {
      setSimulationLoading(false);
    }
  };

  const stopSimulation = async () => {
    if (simulationLoading || !running) return;

    setSimulationLoading(true);
    try {
      await apiRequest("/simulation/stop", { method: "POST" });
      setRunning(false);
      setDirection("None");
      setLatency(0);
    } catch (err) {
      setError(err.message || "Could not stop simulation.");
    } finally {
      setSimulationLoading(false);
    }
  };

  const sendAction = async (movement) => {
    if (!running) return;

    const actionCodes = {
      Forward: "W",
      Left: "A",
      Backward: "S",
      Right: "D",
    };

    const action = actionCodes[movement];
    if (!action) return;

    setDirection(movement);

    try {
      const data = await apiRequest("/action", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ action }),
      });

      setLatency(data.latency_ms || 0);
      setActionCount((current) => current + 1);
    } catch (err) {
      setError(err.message || "Movement action failed.");
    }
  };

  const moveStart = (movement) => {
    if (running) {
      sendAction(movement);
    }
  };

  const moveEnd = () => {
    setDirection("None");
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Globe size={24} />
          </div>
          <div>
            <h2>WorldForge</h2>
            <span>WORLD MODEL v1.0</span>
          </div>
        </div>

        <nav>
          <div className="nav-item active">
            <Monitor size={18} />
            <span>Dashboard</span>
            <ChevronRight size={16} />
          </div>
        </nav>

        <div className="sidebar-bottom">
          <div className="nav-item">
            <Settings size={18} />
            <span>Settings</span>
          </div>
          <div className="sidebar-version">ACTION-CONDITIONED WORLD MODEL</div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <span className="topbar-label">SIMULATION WORKSPACE</span>
            <h3>World Model Dashboard</h3>
          </div>

          <div className="status-indicator">
            <span className={`status-dot ${running ? "active" : ""}`} />
            {running ? "Simulation Running" : "System Idle"}
          </div>
          <div className="status-indicator">
            <span className={`status-dot ${backendConnected ? "active" : ""}`} />
            {backendConnected ? "Backend Connected" : "Backend Offline"}
          </div>
        </header>

        <div className="content">
          <section className="heading">
            <div>
              <h1>Simulation Dashboard</h1>
              <p>
                Upload an environment, control the world, and monitor
                simulation.
              </p>
            </div>
          </section>

          <section className="metrics">
            <div className="metric">
              <div className="metric-top">
                <span>SIMULATION STATUS</span>
                <Activity size={19} />
              </div>
              <h2 className={running ? "running-text" : ""}>
                {running ? "Running" : "Idle"}
              </h2>
              <p>{running ? "Simulation in progress" : "Waiting to start"}</p>
            </div>

            <div className="metric">
              <div className="metric-top">
                <span>FPS</span>
                <Gauge size={19} />
              </div>
              <h2>N/A</h2>
              <p>{actionCount > 0 ? "Measured by backend" : "Waiting for movement action"}</p>
            </div>

            <div className="metric">
              <div className="metric-top">
                <span>LATENCY</span>
                <Clock size={19} />
              </div>
              <h2>{latency} ms</h2>
              <p>{actionCount > 0 ? "Measured by backend" : "Waiting for movement action"}</p>
            </div>

            <div className="metric">
              <div className="metric-top">
                <span>ACTIONS</span>
                <Layers size={19} />
              </div>
              <h2>{actionCount}</h2>
              <p>Actions sent successfully</p>
            </div>
          </section>

          <section className="upload-section">
            <div className="section-heading">
              <div>
                <h2>Environment Setup</h2>
                <p>Upload an image to use as your simulation environment.</p>
              </div>
            </div>

            <div className="upload-card">
              <div className="upload-info">
                <div className="upload-icon">
                  <ImageIcon size={24} />
                </div>
                <h3>{image ? "Environment Uploaded" : "Upload Environment"}</h3>
                <p>
                  {image
                    ? "Your environment image is ready."
                    : "Choose an image file to initialize your world."}
                </p>

                <input
                  ref={inputRef}
                  type="file"
                  accept="image/jpeg,image/png"
                  onChange={uploadImage}
                  hidden
                />

                <button
                  className="primary-button"
                  onClick={() => inputRef.current?.click()}
                    disabled={uploading}
                >
                  <Upload size={17} />
                  {uploading ? "Uploading..." : image ? "Replace Image" : "Choose Image"}
                </button>

                {image && (
                  <button className="remove-button" onClick={removeImage}>
                    <X size={16} />
                    Remove Image
                  </button>
                )}
              </div>

              <div className="image-preview">
                {image ? (
                  <img src={image} alt="Uploaded environment" />
                ) : (
                  <div className="preview-empty">
                    <FolderOpen size={38} />
                    <span>No environment selected</span>
                    <small>Supported formats: JPG, PNG</small>
                  </div>
                )}
              </div>
            </div>
          </section>

          {error && (
            <div className="error">
              <AlertCircle size={18} />
              <span>{error}</span>
              <button onClick={() => setError("")} aria-label="Dismiss error">
                <X size={16} />
              </button>
            </div>
          )}

          <section className="workspace-section">
            <div className="section-heading">
              <div>
                <h2>Simulation Controls</h2>
                <p>Control the environment using keyboard or buttons.</p>
              </div>
            </div>

            <div className="workspace-grid">
              <div className="panel controls-panel">
                <div className="panel-heading">
                  <div>
                    <Gamepad2 size={20} />
                    <h3>Movement Controls</h3>
                  </div>
                  <span className="control-tag">WASD</span>
                </div>

                <p className="panel-description">
                  Use W, A, S, D keys or press and hold the buttons.
                </p>

                <div className="keyboard">
                  <button
                    onMouseDown={() => moveStart("Forward")}
                    onMouseUp={moveEnd}
                    onMouseLeave={moveEnd}
                    onTouchStart={() => moveStart("Forward")}
                    onTouchEnd={moveEnd}
                    aria-label="Move forward"
                  >
                    <MoveUp size={22} />
                    <span>W</span>
                  </button>

                  <div className="keyboard-row">
                    <button
                      onMouseDown={() => moveStart("Left")}
                      onMouseUp={moveEnd}
                      onMouseLeave={moveEnd}
                      onTouchStart={() => moveStart("Left")}
                      onTouchEnd={moveEnd}
                      aria-label="Move left"
                    >
                      <MoveLeft size={22} />
                      <span>A</span>
                    </button>

                    <button
                      onMouseDown={() => moveStart("Backward")}
                      onMouseUp={moveEnd}
                      onMouseLeave={moveEnd}
                      onTouchStart={() => moveStart("Backward")}
                      onTouchEnd={moveEnd}
                      aria-label="Move backward"
                    >
                      <MoveDown size={22} />
                      <span>S</span>
                    </button>

                    <button
                      onMouseDown={() => moveStart("Right")}
                      onMouseUp={moveEnd}
                      onMouseLeave={moveEnd}
                      onTouchStart={() => moveStart("Right")}
                      onTouchEnd={moveEnd}
                      aria-label="Move right"
                    >
                      <MoveRight size={22} />
                      <span>D</span>
                    </button>
                  </div>
                </div>

                <div className="direction">
                  <span>ACTIVE DIRECTION</span>
                  <strong>{direction}</strong>
                </div>
              </div>

              <div className="panel simulation-panel">
                <div className="panel-heading">
                  <div>
                    <Zap size={20} />
                    <h3>Simulation Control</h3>
                  </div>
                  <span className={`control-tag ${running ? "live-tag" : ""}`}>
                    {running ? "LIVE" : "READY"}
                  </span>
                </div>

                <p className="panel-description">
                  Start or stop your environment simulation.
                </p>

                <div className="simulation-status">
                  <span className={`status-dot ${running ? "active" : ""}`} />
                  <div>
                    <strong>{running ? "Simulation Active" : "Simulation Idle"}</strong>
                    <p>
                      {running
                        ? "Backend simulation is running."
                        : image ? "Environment ready. Start the simulation when you are ready." : "Upload an image to get started."}
                    </p>
                  </div>
                </div>

                <div className="simulation-actions">
                  <button
                    className="start-button"
                    onClick={startSimulation}
                    disabled={running || simulationLoading}
                  >
                    <Play size={17} />
                    {simulationLoading ? "Starting..." : "Start Simulation"}
                  </button>

                  <button
                    className="stop-button"
                    onClick={stopSimulation}
                    disabled={!running || simulationLoading}
                  >
                    <Square size={16} />
                    {simulationLoading ? "Stopping..." : "Stop Simulation"}
                  </button>
                </div>

                <div className="demo-note">
                  <AlertCircle size={15} />
                  Movement latency is measured by the backend.
                </div>
              </div>
            </div>

            <div className="panel history-panel">
              <div className="panel-heading">
                <div>
                  <Activity size={20} />
                  <h3>Recent Movement History</h3>
                </div>
                <span className="control-tag">{totalActions} TOTAL</span>
              </div>

              <p className="panel-description">
                Latest movements recorded by the backend.
              </p>

              {actionHistory.length > 0 ? (
                <div className="history-list">
                  {actionHistory.map((item, index) => (
                    <div className="history-item" key={`${item.timestamp}-${item.action}-${index}`}>
                      <strong>{item.action}</strong>
                      <span>
                        {item.action === "W" ? "Forward" :
                          item.action === "A" ? "Left" :
                          item.action === "S" ? "Backward" :
                          item.action === "D" ? "Right" : "Movement"}
                      </span>
                      <small>{item.timestamp}</small>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="history-empty">No movement history available yet.</p>
              )}
            </div>
          </section>

          <section className="comparison-section">
            <div className="section-heading">
              <div>
                <h2>World Visualization</h2>
                <p>Compare the uploaded environment and generated world.</p>
              </div>
            </div>

            <div className="comparison">
              <div className="world-panel">
                <div className="world-panel-heading">
                  <h3>
                    <ImageIcon size={18} />
                    Ground Truth
                  </h3>
                  <span>INPUT</span>
                </div>

                <div className="world-empty">
                  {image ? (
                    <img src={image} alt="Ground truth environment" />
                  ) : (
                    <>
                      <ImageIcon size={34} />
                      <p>Upload an environment image</p>
                    </>
                  )}
                </div>
              </div>

              <div className="world-panel">
                <div className="world-panel-heading">
                  <h3>
                    <Zap size={18} />
                    Imagined World
                  </h3>
                  <span>OUTPUT</span>
                </div>

                <div className="world-empty">
                  <div className="imagined-placeholder">
                    <Globe size={38} />
                    <p>Generated Frames Not Available</p>
                    <small>
                      Backend connection is active, but generated world frames are not yet provided by the simulation model.
                    </small>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <footer className="footer">
            <span>WorldForge | Action-Conditioned World Model</span>
            <span>
              <CheckCircle2 size={14} />
              Backend Integration
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;
