import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import { CheckCircle2, CircleDashed, Circle, Clock, MapPin, Gauge, Wrench, Activity, ShieldAlert } from "lucide-react";
import "leaflet/dist/leaflet.css";

// Fix Leaflet marker icon issue for Vite/Webpack environments
import L from 'leaflet';
import icon from 'leaflet/dist/images/marker-icon.png';
import iconShadow from 'leaflet/dist/images/marker-shadow.png';
let DefaultIcon = L.icon({
    iconUrl: icon,
    shadowUrl: iconShadow,
    iconAnchor: [12, 41],
    popupAnchor: [1, -34],
    tooltipAnchor: [16, -28],
});
L.Marker.prototype.options.icon = DefaultIcon;

function useClock() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);
  return now;
}

export default function FieldEngineer() {
  const navigate = useNavigate();
  const now = useClock();

  // Status mapping: 0=detected, 1=dispatched, 2=arrived, 3=progress, 4=resolved
  const [currentStep, setCurrentStep] = useState(0);
  const [publicReport, setPublicReport] = useState(null);

  useEffect(() => {
    // Load and auto-refresh public reports
    const loadReport = () => {
      const reportData = localStorage.getItem("report");
      if (reportData) {
        setPublicReport(JSON.parse(reportData));
      } else {
        setPublicReport(null);
      }
    };
    loadReport();
    const reportInterval = setInterval(loadReport, 2000);
    
    // Step progression simulation (updates one by one)
    const t1 = setTimeout(() => setCurrentStep(1), 2000); // Dispatched
    const t2 = setTimeout(() => setCurrentStep(2), 5000); // Arrived
    const t3 = setTimeout(() => setCurrentStep(3), 8500); // In Progress

    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
      clearTimeout(t3);
      clearInterval(reportInterval);
    };
  }, []);

  const updateReportStatus = (newStatus) => {
    if (newStatus === "Resolved") {
      localStorage.removeItem("report");
      setPublicReport(null);
    } else {
      const updated = { ...publicReport, status: newStatus };
      localStorage.setItem("report", JSON.stringify(updated));
      setPublicReport(updated);
    }
  };

  const handleResolve = () => {
    setCurrentStep(4);
  };

  const steps = [
    { title: "Anomaly Detected", desc: "Sensors picked up a rapid pressure drop." },
    { title: "Team Dispatched", desc: "Engineer routed to the coordinates." },
    { title: "Arrived at Site", desc: "Visual inspection and locating." },
    { title: "Repair in Progress", desc: "Active containment and patching." },
    { title: "System Restored", desc: "Water pressure normalized." }
  ];

  const timeStr = now.toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });

  const position = [26.2494, 78.1738];

  return (
    <div className="bg-[#050B14] text-white min-h-screen flex flex-col font-sans">
      {/* HEADER */}
      <header className="fixed top-0 left-0 w-full z-10 bg-[#0d1624]/80 backdrop-blur-md border-b border-white/5 flex justify-between items-center px-6 py-4 shadow-lg">
        <div className="flex items-center gap-3">
          <Wrench className="w-6 h-6 text-emerald-400" />
          <h1 className="text-lg font-bold text-white tracking-wide uppercase">
            Field Operation HUD
          </h1>
        </div>
        <button 
          onClick={() => navigate('/')} 
          className="bg-white/5 hover:bg-white/10 text-white px-5 py-2 rounded-lg font-medium transition-colors text-sm border border-white/10"
        >
          Exit HUD
        </button>
      </header>

      {/* MAIN CONTENT */}
      <main className="pt-24 pb-32 px-6 flex flex-col gap-6 max-w-7xl mx-auto w-full relative z-0">
        
        {/* TOP METRICS & MAP CONTAINER */}
        <div className="grid lg:grid-cols-3 gap-6">
          
          {/* TASK DETAILS */}
          <div className="lg:col-span-1 bg-[#0d1624]/60 backdrop-blur-xl border border-white/5 p-8 rounded-3xl shadow-xl flex flex-col relative overflow-hidden">
            {/* Glowing accent border */}
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-emerald-500 to-teal-400"></div>

            <div className="mb-8">
              <div className="flex items-center gap-2 mb-6">
                <MapPin className="text-emerald-400 w-5 h-5" />
                <h2 className="text-xs text-gray-400 uppercase tracking-widest font-semibold flex-1">Active Mission</h2>
                {currentStep < 4 ? (
                  <span className="text-[10px] px-2 py-1 bg-red-500/20 text-red-400 rounded-full border border-red-500/20 font-bold uppercase tracking-wider animate-pulse">Critical</span>
                ) : (
                  <span className="text-[10px] px-2 py-1 bg-emerald-500/20 text-emerald-400 rounded-full border border-emerald-500/20 font-bold uppercase tracking-wider">Secured</span>
                )}
              </div>
              <p className="text-3xl font-extrabold text-white leading-tight mb-3">
                Pipeline Rupture
              </p>
              <p className="text-emerald-300 text-sm font-medium mb-1">Sector 3, Industrial Estate</p>
              <p className="text-gray-500 text-xs">Coordinates: {position[0]}, {position[1]}</p>
            </div>
            
            <div className="space-y-4 mt-auto">
              <div className="flex justify-between items-center bg-white/5 p-4 rounded-2xl border border-white/5 shadow-inner">
                <div className="flex items-center gap-3 text-gray-400">
                  <Clock className="w-5 h-5 text-blue-400" />
                  <span className="text-sm font-medium">Logged Time</span>
                </div>
                <span className="font-bold text-white tracking-widest">14:02</span>
              </div>
              <div className="flex justify-between items-center bg-white/5 p-4 rounded-2xl border border-white/5 shadow-inner">
                <div className="flex items-center gap-3 text-gray-400">
                  <Gauge className="w-5 h-5 text-orange-400" />
                  <span className="text-sm font-medium">Pressure</span>
                </div>
                <span className={`font-bold tracking-widest ${currentStep >= 4 ? 'text-emerald-400' : 'text-orange-400'}`}>
                  {currentStep >= 4 ? '120 PSI' : '75 PSI (⬇)'}
                </span>
              </div>
              
              {/* CITIZEN REPORT INJECTION */}
              {publicReport && (
                <div className="mt-4 bg-[#0d1624]/80 border border-pink-500/20 p-4 rounded-xl relative overflow-hidden backdrop-blur-md">
                  <div className="absolute top-0 right-0 w-16 h-16 bg-pink-500/10 blur-[20px] rounded-full"></div>
                  <div className="flex items-center gap-2 mb-2 relative z-10">
                    <ShieldAlert className="w-4 h-4 text-pink-400" />
                    <span className="text-xs text-pink-400 font-bold uppercase tracking-wider">Citizen Alert Linked</span>
                  </div>
                  <p className="text-sm text-gray-300 font-medium relative z-10 mb-1">Issue: <span className="text-white">{publicReport.issue}</span></p>
                  <p className="text-xs text-gray-400 italic relative z-10 mb-1 line-clamp-2">"{publicReport.description || "No description provided."}"</p>
                  <div className={`text-[10px] font-bold mt-2 mb-3 relative z-10 ${
                    publicReport.status === 'In Progress' ? 'text-blue-400' :
                    publicReport.status === 'Team Dispatched' ? 'text-amber-400' : 'text-yellow-500'
                  }`}>
                    STATUS: {publicReport.status.toUpperCase()}
                  </div>
                  {/* Status Action Buttons */}
                  <div className="flex flex-col gap-1.5 relative z-10">
                    <button
                      onClick={() => updateReportStatus('In Progress')}
                      className={`w-full py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wider transition-all ${
                        publicReport.status === 'In Progress'
                          ? 'bg-blue-500/30 text-blue-300 border border-blue-500/40'
                          : 'bg-white/5 text-gray-400 hover:bg-blue-500/20 hover:text-blue-300 border border-white/10'
                      }`}
                    >
                      ● In Progress
                    </button>
                    <button
                      onClick={() => updateReportStatus('Team Dispatched')}
                      className={`w-full py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wider transition-all ${
                        publicReport.status === 'Team Dispatched'
                          ? 'bg-amber-500/30 text-amber-300 border border-amber-500/40'
                          : 'bg-white/5 text-gray-400 hover:bg-amber-500/20 hover:text-amber-300 border border-white/10'
                      }`}
                    >
                      🚀 Team Dispatched
                    </button>
                    <button
                      onClick={() => updateReportStatus('Resolved')}
                      className="w-full py-1.5 rounded-lg text-[10px] font-bold uppercase tracking-wider bg-white/5 text-gray-400 hover:bg-emerald-500/20 hover:text-emerald-300 border border-white/10 transition-all"
                    >
                      ✔ Issue Resolved
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* 🗺️ MAP */}
          <div className="lg:col-span-2 w-full h-[450px] bg-[#0d1624] border border-white/5 rounded-3xl p-3 relative shadow-xl">
            <div className="w-full h-full rounded-2xl overflow-hidden relative border border-white/10">
              <MapContainer center={position} zoom={16} className="w-full h-full" zoomControl={false}>
                {/* Stunning Dark Matter basemap */}
                <TileLayer 
                    url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" 
                    attribution='&copy; CARTO'
                />
                <Marker position={position}>
                  <Popup className="custom-popup">
                    <div className="font-bold text-gray-800">Critical Leak Location 🚨</div>
                  </Popup>
                </Marker>
              </MapContainer>

              {/* HUD Overlay inside map */}
              <div className="absolute top-4 left-4 bg-black/60 backdrop-blur-md px-4 py-2 rounded-lg text-sm text-emerald-400 border border-emerald-500/20 flex items-center gap-2 shadow-[0_0_15px_rgba(16,185,129,0.2)] z-[1000] font-mono tracking-widest">
                <div className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse mt-[2px]"></div>
                LIVE • {timeStr}
              </div>
            </div>
          </div>
        </div>

        {/* PROGRESS STEPPER */}
        <div className="bg-[#0d1624]/60 backdrop-blur-xl border border-white/5 p-8 lg:p-10 rounded-3xl shadow-xl mt-4">
          <h2 className="text-xs text-gray-400 mb-12 uppercase tracking-widest font-bold flex items-center gap-2">
            <Activity className="w-4 h-4 text-emerald-400" /> Operational Progression
          </h2>
          
          <div className="flex flex-col md:flex-row justify-between relative">
            {/* Background Line */}
            <div className="hidden md:block absolute top-[22px] left-10 right-10 h-[2px] bg-white/5 -z-10 rounded-full"></div>
            {/* Active Line */}
            <div 
              className="hidden md:block absolute top-[22px] left-10 h-[2px] bg-gradient-to-r from-emerald-600 to-emerald-400 -z-10 transition-all duration-1000 ease-out shadow-[0_0_10px_rgba(16,185,129,0.5)]"
              style={{ width: `${(Math.min(currentStep, 4) / 4) * 100}%` }}
            ></div>

            {steps.map((step, idx) => {
              const isCompleted = currentStep > idx;
              const isCurrent = currentStep === idx;
              return (
                <div key={idx} className="flex flex-row md:flex-col items-center gap-6 md:gap-4 mb-8 md:mb-0 relative z-10 w-full md:w-1/5">
                  
                  {/* Status Icon Indicator */}
                  <div className={`w-12 h-12 rounded-full flex items-center justify-center transition-all duration-700 ease-out shrink-0
                    ${isCompleted ? 'bg-emerald-500 text-white shadow-[0_0_20px_rgba(16,185,129,0.4)] scale-110' : 
                      isCurrent ? 'bg-[#050B14] border-[3px] border-emerald-400 text-emerald-400 shadow-[0_0_15px_rgba(16,185,129,0.2)] scale-125 ring-4 ring-emerald-500/10' : 'bg-[#0d1624] border-2 border-white/10 text-white/20'}
                  `}>
                    {isCompleted ? <CheckCircle2 className="w-6 h-6" /> : isCurrent ? <CircleDashed className={`w-6 h-6 ${isCurrent && 'animate-[spin_3s_linear_infinite]'}`} /> : <Circle className="w-5 h-5" />}
                  </div>

                  {/* Text Details */}
                  <div className="flex flex-col items-start md:items-center text-left md:text-center w-full">
                    <p className={`font-bold text-sm md:text-base mt-2 transition-colors duration-500 ${isCompleted ? 'text-emerald-300' : isCurrent ? 'text-white' : 'text-gray-500'}`}>
                      {step.title}
                    </p>
                    <p className={`text-xs mt-2 max-w-[140px] leading-relaxed transition-opacity duration-500 ${isCurrent ? 'text-gray-300 opacity-100' : 'text-gray-600 opacity-70'} hidden md:block`}>
                      {step.desc}
                    </p>
                    {/* Mobile description visibility */}
                    <p className={`text-xs mt-1 leading-relaxed md:hidden ${isCurrent ? 'text-gray-300' : 'text-gray-600'}`}>
                      {step.desc}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </main>

      {/* SECURE/RESOLVE ACTION PANEL */}
      <div className="fixed bottom-0 w-full bg-[#050B14]/90 backdrop-blur-2xl border-t border-white/5 py-5 px-6 z-50">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="text-center md:text-left flex-1">
            {currentStep < 4 ? (
              <p className="text-gray-400 text-sm font-light">Status: <span className="text-blue-400 animate-pulse ml-1">Team on site. Awaiting completion of physical repairs.</span></p>
            ) : (
              <p className="text-emerald-400 font-bold flex items-center justify-center md:justify-start gap-2 text-sm tracking-wide">
                <CheckCircle2 className="w-5 h-5" /> SECTOR SECURED. CENTRAL COMMAND NOTIFIED.
              </p>
            )}
          </div>
          <button
            onClick={handleResolve}
            disabled={currentStep < 3 || currentStep >= 4}
            className={`px-10 py-4 rounded-2xl font-bold tracking-widest uppercase transition-all shadow-xl text-sm flex items-center justify-center gap-3 w-full md:w-auto
              ${currentStep === 4 ? 'bg-emerald-900/30 text-emerald-500/50 border border-emerald-500/20 cursor-not-allowed' :
                currentStep >= 3 ? 'bg-gradient-to-r from-emerald-500 to-teal-400 hover:from-emerald-400 hover:to-teal-300 text-[#050B14] shadow-emerald-500/20 hover:-translate-y-1' :
                  'bg-white/5 text-white/20 cursor-not-allowed border border-white/5'}
            `}
          >
            {currentStep === 4 ? 'Resolutions Logged' : 'Finalize & Resolve'}
          </button>
        </div>
      </div>
    </div>
  );
}