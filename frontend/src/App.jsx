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

function App() {
  const [image, setImage] = useState(null);
  const [running, setRunning] = useState(false);
  const [direction, setDirection] = useState("None");
  const [fps, setFps] = useState(0);
  const [latency, setLatency] = useState(0);
  const [frames, setFrames] = useState(0);
  const [error, setError] = useState("");
  const inputRef = useRef(null);

  // Release the previous uploaded image URL when it changes or the app closes.
  useEffect(() => {
    return () => {
      if (image) {
        URL.revokeObjectURL(image);
      }
    };
  }, [image]);

  // Demo simulation metrics.
  useEffect(() => {
    if (!running) return undefined;

    const timer = setInterval(() => {
      setFps(Math.floor(24 + Math.random() * 7));
      setLatency(Math.floor(35 + Math.random() * 30));
      setFrames((current) => current + 1);
    }, 1000);

    return () => clearInterval(timer);
  }, [running]);

  // Keyboard controls: W, A, S, D.
     // Keyboard controls: W, A, S, D.
  useEffect(() => {
    if (!running) return undefined;

    const directions = {
      KeyW: "Forward",
      KeyA: "Left",
      KeyS: "Backward",
      KeyD: "Right",
    };

    const handleKeyDown = (event) => {
      const target = event.target;

      if (
        target instanceof HTMLElement &&
        (target.isContentEditable ||
          ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
      ) {
        return;
      }

      const movement = directions[event.code];

      if (movement) {
        event.preventDefault();
        setDirection(movement);
      }
    };

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [running]);
  const uploadImage = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("Please select a valid image file.");
      event.target.value = "";
      return;
    }

    const imageUrl = URL.createObjectURL(file);

    setImage(imageUrl);
    setRunning(false);
    setDirection("None");
    setFps(0);
    setLatency(0);
    setFrames(0);
    setError("");
    event.target.value = "";
  };

  const removeImage = () => {
    setImage(null);
    setRunning(false);
    setDirection("None");
    setFps(0);
    setLatency(0);
    setFrames(0);
    setError("");

    if (inputRef.current) {
      inputRef.current.value = "";
    }
  };

  const startSimulation = () => {
    if (!image) {
      setError("Please upload an environment image before starting.");
      return;
    }

    setError("");
    setDirection("None");
    setFps(0);
    setLatency(0);
    setFrames(0);
    setRunning(true);
  };

  const stopSimulation = () => {
    setRunning(false);
    setDirection("None");
    setFps(0);
    setLatency(0);
  };

  const moveStart = (movement) => {
    if (running) {
      setDirection(movement);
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
              <h2>{fps}</h2>
              <p>Demo measurement</p>
            </div>

            <div className="metric">
              <div className="metric-top">
                <span>LATENCY</span>
                <Clock size={19} />
              </div>
              <h2>{latency} ms</h2>
              <p>Demo measurement</p>
            </div>

            <div className="metric">
              <div className="metric-top">
                <span>FRAMES</span>
                <Layers size={19} />
              </div>
              <h2>{frames}</h2>
              <p>Session frames</p>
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
                  accept="image/*"
                  onChange={uploadImage}
                  hidden
                />

                <button
                  className="primary-button"
                  onClick={() => inputRef.current?.click()}
                >
                  <Upload size={17} />
                  {image ? "Replace Image" : "Choose Image"}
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
                    <small>Supported formats: JPG, PNG, WEBP</small>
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
                        ? "Demo simulation is running."
                        : "Upload an image to get started."}
                    </p>
                  </div>
                </div>

                <div className="simulation-actions">
                  <button
                    className="start-button"
                    onClick={startSimulation}
                    disabled={running}
                  >
                    <Play size={17} />
                    Start Simulation
                  </button>

                  <button
                    className="stop-button"
                    onClick={stopSimulation}
                    disabled={!running}
                  >
                    <Square size={16} />
                    Stop Simulation
                  </button>
                </div>

                <div className="demo-note">
                  <AlertCircle size={15} />
                  FPS and latency are simulated demo values.
                </div>
              </div>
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
                    <p>Backend not connected</p>
                    <small>
                      Generated world visualization will appear here after
                      backend integration.
                    </small>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <footer className="footer">
            <span>WorldForge · Action-Conditioned World Model</span>
            <span>
              <CheckCircle2 size={14} />
              Frontend Demo
            </span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default App;