import { useState, useEffect, useRef } from "react";
import {
  Globe, Upload, Play, Pause, Square, Image, Gamepad2,
  Activity, Gauge, Clock, Settings, Monitor, ChevronRight,
  Zap, MoveUp, MoveDown, MoveLeft, MoveRight, Layers,
  CheckCircle2, AlertCircle, FolderOpen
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

  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => {
      setFps(Math.floor(24 + Math.random() * 7));
      setLatency(Math.floor(35 + Math.random() * 30));
      setFrames(v => v + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, [running]);

  useEffect(() => {
    const keys = {
      w: "Forward", a: "Left",
      s: "Backward", d: "Right"
    };

    const down = e => {
      if (e.target.tagName === "INPUT") return;
      const value = keys[e.key.toLowerCase()];
      if (value) {
        e.preventDefault();
        setDirection(value);
      }
    };

    const up = e => {
      if (keys[e.key.toLowerCase()]) setDirection("None");
    };

    window.addEventListener("keydown", down);
    window.addEventListener("keyup", up);
    return () => {
      window.removeEventListener("keydown", down);
      window.removeEventListener("keyup", up);
    };
  }, []);

  const uploadImage = e => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("Please upload a valid image.");
      return;
    }
    setError("");
    setImage(URL.createObjectURL(file));
    setFrames(0);
  };

  const start = () => {
    if (!image) {
      setError("Upload an environment image before starting.");
      return;
    }
    setError("");
    setRunning(true);
  };

  const stop = () => {
    setRunning(false);
    setDirection("None");
    setFps(0);
  };

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon"><Globe size={25}/></div>
          <div><h2>WorldForge</h2><span>WORLD SIMULATOR</span></div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <div className="nav-item active"><Monitor size={18}/> Dashboard</div>
        <div className="nav-item"><Image size={18}/> Environment</div>
        <div className="nav-item"><Gamepad2 size={18}/> Controls</div>
        <div className="nav-item"><Layers size={18}/> World Comparison</div>

        <div className="sidebar-bottom">
          <div className="connection"><span className="green-dot"/> Frontend Online</div>
          <div className="profile"><div className="avatar">WF</div><div><b>WorldForge</b><small>Member 1 Workspace</small></div></div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><span className="breadcrumb">Workspace</span><ChevronRight size={14}/><b>Dashboard</b></div>
          <div className="top-status"><span className="green-dot"/> SYSTEM READY</div>
        </header>

        <section className="content">
          <div className="heading">
            <div>
              <div className="eyebrow">ACTION-CONDITIONED WORLD MODEL</div>
              <h1>Simulation Dashboard</h1>
              <p>Upload an environment, control the world, and monitor simulation.</p>
            </div>
            <div className="version">WORLD MODEL <b>v1.0</b></div>
          </div>

          {error && <div className="error"><AlertCircle size={18}/>{error}<button onClick={()=>setError("")}>×</button></div>}

          <div className="metrics">
            <div className="metric"><div className="metric-icon purple"><Activity/></div><div><small>SIMULATION STATUS</small><h3>{running ? "Running" : "Idle"}</h3><span>{running ? "Processing demo session" : "Waiting to start"}</span></div></div>
            <div className="metric"><div className="metric-icon blue"><Gauge/></div><div><small>FPS</small><h3>{fps}</h3><span>Frames per second</span></div></div>
            <div className="metric"><div className="metric-icon orange"><Clock/></div><div><small>LATENCY</small><h3>{latency} ms</h3><span>Demo measurement</span></div></div>
            <div className="metric"><div className="metric-icon green"><Layers/></div><div><small>FRAMES</small><h3>{frames}</h3><span>Session frames</span></div></div>
          </div>

          <div className="section-title"><h2><Image size={19}/> Environment Setup</h2><span>01 / INPUT</span></div>
          <div className="upload-card">
            <div className="upload-info">
              <h3>Starting Environment</h3>
              <p>Upload an image to define the initial world state.</p>
              <button className="primary-btn" onClick={()=>inputRef.current.click()}><Upload size={17}/> Upload Image</button>
              <input ref={inputRef} type="file" accept="image/*" hidden onChange={uploadImage}/>
              <small>Supported formats: PNG, JPG, WEBP</small>
              {image && <div className="success-text"><CheckCircle2 size={15}/> Image uploaded successfully</div>}
            </div>
            <div className="image-preview">
              {image ? <img src={image} alt="Environment preview"/> :
                <div className="empty"><FolderOpen size={36}/><b>No environment selected</b><span>Upload a starting image to continue</span></div>}
            </div>
          </div>

          <div className="workspace-grid">
            <section>
              <div className="section-title"><h2><Gamepad2 size={19}/> Action Controls</h2><span>02 / MOVEMENT</span></div>
              <div className="panel controls-panel">
                <div className="control-header"><div><b>Keyboard Navigation</b><p>Use W, A, S, D to control movement</p></div><span className="key-status">LIVE INPUT</span></div>
                <div className="keyboard">
                  <button className={direction==="Forward"?"pressed":""} onClick={()=>setDirection("Forward")}>W<MoveUp size={17}/></button>
                  <div className="key-row">
                    <button className={direction==="Left"?"pressed":""} onClick={()=>setDirection("Left")}>A<MoveLeft size={17}/></button>
                    <button className={direction==="Backward"?"pressed":""} onClick={()=>setDirection("Backward")}>S<MoveDown size={17}/></button>
                    <button className={direction==="Right"?"pressed":""} onClick={()=>setDirection("Right")}>D<MoveRight size={17}/></button>
                  </div>
                </div>
                <div className="direction"><span>Current Direction</span><b>{direction}</b></div>
                <button className="reset-btn" onClick={()=>setDirection("None")}>Reset Direction</button>
              </div>
            </section>

            <section>
              <div className="section-title"><h2><Zap size={19}/> Simulation Control</h2><span>03 / ENGINE</span></div>
              <div className="panel simulation-panel">
                <div className="sim-status"><div className={running?"pulse":""}/><span>{running?"Simulation Active":"Simulation Inactive"}</span></div>
                <p>{running?"Demo session is running.":"Upload an environment to begin your session."}</p>
                <button className="start-btn" onClick={start} disabled={running}><Play size={17} fill="currentColor"/> Start Simulation</button>
                <button className="stop-btn" onClick={stop} disabled={!running}><Square size={16} fill="currentColor"/> Stop Simulation</button>
                <div className="sim-note"><Settings size={15}/> Demo mode · Backend not connected</div>
              </div>
            </section>
          </div>

          <div className="section-title comparison-title"><h2><Layers size={19}/> World Visualization</h2><span>04 / OUTPUT</span></div>
          <div className="comparison">
            <div className="panel world-panel">
              <div className="world-head"><b>Ground Truth</b><span>INPUT WORLD</span></div>
              {image?<img src={image} alt="Ground truth"/>:<div className="world-empty"><Image size={30}/>Upload an environment image</div>}
            </div>
            <div className="panel world-panel">
              <div className="world-head"><b>Imagined World</b><span>MODEL OUTPUT</span></div>
              <div className="world-empty"><Layers size={30}/>{running?"Waiting for backend-generated frames":"Simulation output will appear here"}<small>No generated frames available yet</small></div>
            </div>
          </div>
          <footer>WORLDFORGE <span>·</span> FRONTEND DEVELOPMENT <span>·</span> MEMBER 1</footer>
        </section>
      </main>
    </div>
  );
}

export default App;
