import React, { useEffect, useState } from "react";
import {
  Activity,
  Thermometer,
  TrendingUp,
  Clock,
} from "lucide-react";

import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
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

// COMPONENT
const MetricCard = ({ title, value, unit, icon: Icon }) => (
  <div className="p-6 rounded-xl bg-[#191c22] border border-white/10">
    <div className="flex justify-between mb-2 text-gray-400 text-sm">
      <span>{title}</span>
      <Icon size={18} />
    </div>
    <div className="text-2xl font-bold">
      {value} <span className="text-sm">{unit}</span>
    </div>
  </div>
);

const ControlRoomDashboard = () => {
  const [zones, setZones] = useState([]);
  const [impact, setImpact] = useState({});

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
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="min-h-screen bg-[#0a0c10] text-white p-6 space-y-6">

      {/* HEADER */}
      <h1 className="text-3xl font-bold">AquaVision Dashboard</h1>

      {/* BUSINESS IMPACT */}
      <div className="grid grid-cols-2 gap-4">
        <div className="p-4 bg-[#191c22] rounded-xl">
          💧 Water Saved: {impact?.water_saved_liters || 0} L
        </div>
        <div className="p-4 bg-[#191c22] rounded-xl">
          💰 Money Saved: ₹{impact?.taxpayer_money_saved_inr || 0}
        </div>
      </div>

      {/* MAP */}
      <div className="h-72 rounded-xl overflow-hidden">
        <MapContainer center={[26.2494, 78.1738]} zoom={13} style={{ height: "100%" }}>
          <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />

          {zones.map((zone, i) => (
            <Marker key={i} position={[zone.latitude, zone.longitude]}>
              <Popup>
                <b>{zone.location_name}</b><br />
                {zone.alert_status}
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>

      {/* ZONES */}
      {zones.map((zone, i) => (
        <div key={i} className="p-6 bg-[#191c22] rounded-xl space-y-4">

          <h2 className="text-xl font-bold">{zone.location_name}</h2>

          {/* 🚨 ALERT (FIXED CONDITION) */}
          {zone.alert_status.includes("CRITICAL") && (
            <div className="bg-red-900 p-4 rounded-xl">
              🚨 {zone.alert_status}
            </div>
          )}

          {/* METRICS */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <MetricCard title="Pressure" value={zone.pressure} unit="PSI" icon={Activity} />
            <MetricCard title="Flow Rate" value={zone.flow_rate} unit="L/min" icon={TrendingUp} />
            <MetricCard title="pH Level" value={zone.ph_level} unit="" icon={Thermometer} />
            <MetricCard title="Health" value={zone.pipe_health_score} unit="" icon={Clock} />
          </div>

          {/* AI PREDICTION */}
          <div className="text-sm text-gray-300">
            🤖 {zone.maintenance_prediction}
          </div>

        </div>
      ))}

    </div>
  );
};

export default ControlRoomDashboard;