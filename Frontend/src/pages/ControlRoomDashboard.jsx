import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  Thermometer,
  TrendingUp,
  Clock,
  ShieldAlert,
  ArrowLeft,
  Users
} from "lucide-react";

import { MapContainer, TileLayer, Marker, Popup, Polyline, CircleMarker, Tooltip } from "react-leaflet";
import "leaflet/dist/leaflet.css";

import L from "leaflet";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";

// Fix marker icon
const DefaultIcon = L.icon({
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});
L.Marker.prototype.options.icon = DefaultIcon;

// Demo pipeline network routes
const pipelines = [
  {
    name: "Main Trunk Line A",
    status: "healthy",
    color: "#22d3ee",
    coords: [
      [26.2550, 78.1650], [26.2530, 78.1680], [26.2510, 78.1720],
      [26.2494, 78.1738], [26.2475, 78.1760], [26.2460, 78.1800],
    ],
  },
  {
    name: "Branch Line B (Industrial)",
    status: "warning",
    color: "#f59e0b",
    coords: [
      [26.2494, 78.1738], [26.2480, 78.1710], [26.2465, 78.1685],
      [26.2445, 78.1665],
    ],
  },
  {
    name: "Branch Line C (Residential)",
    status: "leak",
    color: "#ef4444",
    coords: [
      [26.2510, 78.1720], [26.2525, 78.1750], [26.2540, 78.1780],
      [26.2555, 78.1810],
    ],
  },
  {
    name: "Feeder Line D",
    status: "healthy",
    color: "#22d3ee",
    coords: [
      [26.2530, 78.1680], [26.2550, 78.1700], [26.2565, 78.1730],
    ],
  },
];

const junctionNodes = [
  { pos: [26.2550, 78.1650], label: "Pump Station Alpha", color: "#22d3ee" },
  { pos: [26.2494, 78.1738], label: "Junction T-1 (Leak Zone)", color: "#ef4444" },
  { pos: [26.2510, 78.1720], label: "Valve V-3", color: "#22d3ee" },
  { pos: [26.2530, 78.1680], label: "Junction T-2", color: "#22d3ee" },
  { pos: [26.2460, 78.1800], label: "Reservoir Outlet", color: "#22d3ee" },
  { pos: [26.2445, 78.1665], label: "Industrial Node B-End", color: "#f59e0b" },
  { pos: [26.2555, 78.1810], label: "Residential Block C-End", color: "#ef4444" },
  { pos: [26.2565, 78.1730], label: "Feeder Terminus D", color: "#22d3ee" },
];

// COMPONENT
const MetricCard = ({ title, value, unit, icon: Icon, alert }) => (
  <div className={`p-5 rounded-2xl border ${alert ? 'bg-red-500/10 border-red-500/30' : 'bg-[#0d1624] border-white/5'} flex flex-col justify-between`}>
    <div className={`flex justify-between mb-3 text-sm ${alert ? 'text-red-300' : 'text-gray-400'}`}>
      <span>{title}</span>
      <Icon size={18} />
    </div>
    <div className={`text-2xl font-bold ${alert ? 'text-red-400' : 'text-white'}`}>
      {value} <span className="text-sm font-normal text-gray-500">{unit}</span>
    </div>
  </div>
);

const ControlRoomDashboard = () => {
  const navigate = useNavigate();
  const [zones, setZones] = useState([]);
  const [impact, setImpact] = useState({});
  const [publicReport, setPublicReport] = useState(null);

  // 🔥 FETCH BACKEND DATA
  const fetchData = async () => {
    try {
      const res = await fetch("http://127.0.0.1:5000/api/live-data");
      const data = await res.json();
      setZones(data.data);
      setImpact(data.business_impact);
    } catch (err) {
      console.error("API ERROR:", err);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 3000);

    // Fetch public reports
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

    return () => {
      clearInterval(interval);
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

  return (
    <div className="min-h-screen bg-[#050B14] text-white font-sans relative overflow-x-hidden pb-10">
      
      {/* Background Ornaments */}
      <div className="fixed top-[-20%] right-[-10%] w-[50%] h-[50%] bg-blue-900/10 blur-[120px] rounded-full pointer-events-none"></div>

      {/* HEADER */}
      <header className="sticky top-0 w-full z-50 bg-[#0d1624]/80 backdrop-blur-md border-b border-white/5 flex justify-between items-center px-6 py-4 shadow-lg">
        <div className="flex items-center gap-3">
          <Activity className="w-6 h-6 text-blue-400" />
          <h1 className="text-lg font-bold text-white tracking-wide uppercase">
            Control Room Command
          </h1>
        </div>
        <button 
          onClick={() => navigate('/')} 
          className="flex items-center gap-2 bg-white/5 hover:bg-white/10 text-white px-5 py-2 rounded-lg font-medium transition-colors text-sm border border-white/10"
        >
          <ArrowLeft className="w-4 h-4" /> Exit
        </button>
      </header>

      <div className="p-6 space-y-6 max-w-7xl mx-auto w-full relative z-10 mt-6">

        {/* TOP CARDS ROW */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          
          {/* BUSINESS IMPACT */}
          <div className="md:col-span-2 grid grid-cols-2 gap-4">
            <div className="p-6 bg-gradient-to-br from-blue-900/40 to-[#0d1624]/60 border border-blue-500/20 rounded-3xl shadow-lg backdrop-blur-md">
              <h3 className="text-blue-300 text-sm font-semibold uppercase tracking-widest mb-2">Water Saved</h3>
              <p className="text-4xl font-black text-white">{impact?.water_saved_liters || 0} <span className="text-lg text-blue-400 font-normal">Litres</span></p>
            </div>
            <div className="p-6 bg-gradient-to-br from-emerald-900/40 to-[#0d1624]/60 border border-emerald-500/20 rounded-3xl shadow-lg backdrop-blur-md">
              <h3 className="text-emerald-300 text-sm font-semibold uppercase tracking-widest mb-2">Cost Saved</h3>
              <p className="text-4xl font-black text-white">₹{impact?.taxpayer_money_saved_inr || 0}</p>
            </div>
          </div>

          {/* PUBLIC REPORTS WIDGET */}
          <div className="md:col-span-1 bg-[#0d1624]/60 border border-pink-500/20 rounded-3xl p-6 shadow-lg backdrop-blur-md flex flex-col relative overflow-hidden">
            <div className="absolute top-0 right-0 w-32 h-32 bg-pink-500/10 blur-[50px] rounded-full"></div>
            <h3 className="text-pink-400 text-sm font-semibold uppercase tracking-widest mb-4 flex items-center gap-2">
              <Users className="w-4 h-4" /> Citizen Reports
            </h3>
            
            {publicReport ? (
              <div className="bg-white/5 border border-white/10 rounded-2xl p-4 flex-1 flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <span className="bg-pink-500/20 text-pink-300 text-xs px-2 py-1 rounded font-bold uppercase tracking-wider border border-pink-500/30">
                      {publicReport.issue}
                    </span>
                    <span className="text-gray-500 text-xs">{publicReport.time}</span>
                  </div>
                  <p className="text-gray-300 text-sm leading-relaxed mb-3 line-clamp-2">
                    "{publicReport.description || "No additional description provided."}"
                  </p>
                  <div className={`text-xs font-bold flex items-center gap-1 mb-3 ${
                    publicReport.status === 'In Progress' ? 'text-blue-400' :
                    publicReport.status === 'Team Dispatched' ? 'text-amber-400' : 'text-yellow-500'
                  }`}>
                    <ShieldAlert className="w-3 h-3" /> STATUS: {publicReport.status.toUpperCase()}
                  </div>
                </div>
                {/* Status Action Buttons */}
                <div className="flex flex-col gap-2 mt-auto">
                  <button
                    onClick={() => updateReportStatus('In Progress')}
                    className={`w-full py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-all ${
                      publicReport.status === 'In Progress'
                        ? 'bg-blue-500/30 text-blue-300 border border-blue-500/40 cursor-default'
                        : 'bg-white/5 text-gray-400 hover:bg-blue-500/20 hover:text-blue-300 border border-white/10'
                    }`}
                  >
                    ● In Progress
                  </button>
                  <button
                    onClick={() => updateReportStatus('Team Dispatched')}
                    className={`w-full py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-all ${
                      publicReport.status === 'Team Dispatched'
                        ? 'bg-amber-500/30 text-amber-300 border border-amber-500/40 cursor-default'
                        : 'bg-white/5 text-gray-400 hover:bg-amber-500/20 hover:text-amber-300 border border-white/10'
                    }`}
                  >
                    🚀 Team Dispatched
                  </button>
                  <button
                    onClick={() => updateReportStatus('Resolved')}
                    className="w-full py-2 rounded-lg text-xs font-bold uppercase tracking-wider bg-white/5 text-gray-400 hover:bg-emerald-500/20 hover:text-emerald-300 border border-white/10 transition-all"
                  >
                    ✔ Issue Resolved
                  </button>
                </div>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-gray-500 mt-4">
                <ShieldAlert className="w-8 h-8 mb-2 opacity-20" />
                <p className="text-sm">No active reports.</p>
              </div>
            )}
          </div>

        </div>

        {/* MAP WITH PIPELINE NETWORK */}
        <div className="h-[450px] rounded-3xl overflow-hidden border border-white/10 shadow-xl bg-[#0d1624] relative">
          <MapContainer center={[26.2500, 78.1730]} zoom={14} style={{ height: "100%" }} zoomControl={false}>
            <TileLayer 
              url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" 
              attribution='&copy; CARTO'
            />

            {/* Pipeline Polylines */}
            {pipelines.map((pipe, i) => (
              <Polyline
                key={`pipe-${i}`}
                positions={pipe.coords}
                pathOptions={{
                  color: pipe.color,
                  weight: 4,
                  opacity: 0.7,
                  dashArray: pipe.status === 'leak' ? '10, 8' : null,
                }}
              >
                <Tooltip sticky>{pipe.name} — <strong>{pipe.status.toUpperCase()}</strong></Tooltip>
              </Polyline>
            ))}

            {/* Glow layer (duplicate thicker line behind for glow effect) */}
            {pipelines.map((pipe, i) => (
              <Polyline
                key={`glow-${i}`}
                positions={pipe.coords}
                pathOptions={{
                  color: pipe.color,
                  weight: 10,
                  opacity: 0.15,
                  lineCap: 'round',
                }}
              />
            ))}

            {/* Junction Nodes */}
            {junctionNodes.map((node, i) => (
              <CircleMarker
                key={`node-${i}`}
                center={node.pos}
                radius={6}
                pathOptions={{
                  color: node.color,
                  fillColor: node.color,
                  fillOpacity: 0.9,
                  weight: 2,
                  opacity: 0.8,
                }}
              >
                <Tooltip>{node.label}</Tooltip>
              </CircleMarker>
            ))}

            {/* Zone Markers from API */}
            {zones.map((zone, i) => (
              <Marker key={i} position={[zone.latitude, zone.longitude]}>
                <Popup className="custom-popup">
                  <b className="text-gray-800 text-sm">{zone.location_name}</b><br />
                  <span className={`text-xs font-bold ${zone.alert_status.includes("CRITICAL") ? 'text-red-600' : 'text-blue-600'}`}>
                    {zone.alert_status}
                  </span>
                </Popup>
              </Marker>
            ))}
          </MapContainer>

          {/* Map Legend */}
          <div className="absolute bottom-4 left-4 z-[1000] bg-black/70 backdrop-blur-md rounded-xl p-3 px-4 border border-white/10 text-xs space-y-1.5">
            <p className="text-gray-400 font-bold uppercase tracking-widest mb-2 text-[10px]">Pipeline Status</p>
            <div className="flex items-center gap-2"><span className="w-5 h-[3px] bg-cyan-400 rounded-full inline-block"></span> <span className="text-gray-300">Healthy</span></div>
            <div className="flex items-center gap-2"><span className="w-5 h-[3px] bg-amber-400 rounded-full inline-block"></span> <span className="text-gray-300">Warning</span></div>
            <div className="flex items-center gap-2"><span className="w-5 h-[3px] bg-red-400 rounded-full inline-block border-dashed"></span> <span className="text-gray-300">Leak Detected</span></div>
          </div>
        </div>

        {/* ZONES FEED */}
        <div className="space-y-4">
          <h2 className="text-sm text-gray-400 uppercase tracking-widest font-bold ml-2">Active Sensor Zones</h2>
          
          <div className="grid md:grid-cols-2 gap-6">
            {zones.map((zone, i) => {
              const isCritical = zone.alert_status.includes("CRITICAL");
              return (
                <div key={i} className={`p-6 rounded-3xl bg-[#0d1624]/80 backdrop-blur-md border ${isCritical ? 'border-red-500/30 shadow-[0_0_20px_rgba(239,68,68,0.1)]' : 'border-white/5 shadow-lg'} flex flex-col justify-between`}>
                  
                  <div className="flex justify-between items-start mb-6">
                    <h2 className="text-xl font-bold text-white tracking-wide">{zone.location_name}</h2>
                    {isCritical && (
                      <span className="bg-red-500/20 text-red-400 text-xs font-bold uppercase tracking-widest px-3 py-1 rounded-full border border-red-500/20 animate-pulse">
                        Critical Alert
                      </span>
                    )}
                  </div>

                  {/* METRICS */}
                  <div className="grid grid-cols-2 gap-3 mb-6">
                    <MetricCard title="Pressure" value={zone.pressure} unit="PSI" icon={Activity} alert={isCritical} />
                    <MetricCard title="Flow Rate" value={zone.flow_rate} unit="L/m" icon={TrendingUp} />
                    <MetricCard title="pH Level" value={zone.ph_level} unit="" icon={Thermometer} />
                    <MetricCard title="Health" value={zone.pipe_health_score} unit="%" icon={Clock} />
                  </div>

                  {/* AI PREDICTION */}
                  <div className="bg-white/5 p-4 rounded-xl border border-white/5 flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-blue-500/20 flex items-center justify-center border border-blue-500/30">
                      <span className="text-sm">🤖</span>
                    </div>
                    <p className="text-sm text-blue-200/80 font-light leading-snug">
                      <strong className="text-blue-300 font-semibold block">AI Diagnostics</strong>
                      {zone.maintenance_prediction}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

      </div>
    </div>
  );
};

export default ControlRoomDashboard;