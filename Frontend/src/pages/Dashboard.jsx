import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import "leaflet/dist/leaflet.css";

// 📱 WhatsApp Alert
const sendWhatsAppAlert = (message) => {
  const phone = "91XXXXXXXXXX"; // replace
  const url = `https://wa.me/${phone}?text=${encodeURIComponent(message)}`;
  window.open(url, "_blank");
};

const Dashboard = () => {
  const [flow, setFlow] = useState(0);
  const [pressure, setPressure] = useState(0);
  const [data, setData] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [location, setLocation] = useState([22.7196, 75.8577]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await fetch("http://localhost:5000/api/live-data");
        const result = await res.json();

        if (result.status === "success") {
          const zone = result.data[0];

          console.log("ZONE:", zone);

          const newFlow = Number(zone.flow_rate);
          const newPressure = Number(zone.pressure);

          console.log("FLOW:", newFlow, "PRESSURE:", newPressure);

          setFlow(newFlow);
          setPressure(newPressure);
          setLocation([zone.latitude, zone.longitude]);

          // 📊 FIXED CHART LOGIC
          setData((prev) => {
            const updated = [
              ...prev.slice(-9),
              {
                time: new Date().toLocaleTimeString(),
                flow: newFlow,
                pressure: newPressure,
              },
            ];

            console.log("UPDATED DATA:", updated);

            return updated;
          });

          // 🚨 Alerts
          if (zone.alert_status !== "SAFE") {
            setAlerts((prev) => {
              if (prev.length > 0 && prev[0].message === zone.alert_status) {
                return prev;
              }

              return [
                {
                  message: zone.alert_status,
                  time: new Date().toLocaleTimeString(),
                },
                ...prev.slice(0, 4),
              ];
            });
          }
        }
      } catch (err) {
        console.error("Error fetching:", err);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 3000);
    return () => clearInterval(interval);
  }, []);

  const systemStatus =
    alerts.length > 0 ? "CRITICAL CONDITION" : "SYSTEM NORMAL";

  const statusColor =
    alerts.length > 0 ? "bg-red-600 animate-pulse" : "bg-green-600";

  return (
    <div className="bg-gray-900 text-white min-h-screen p-4">

      {/* 🔥 HEADER */}
      <h1 className="text-4xl font-bold text-center mb-6 bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
        AquaVision Smart Water Dashboard 🚀
      </h1>

      <div className="text-center mb-4">
        <span className={`px-4 py-1 rounded-full ${statusColor}`}>
          {systemStatus}
        </span>
      </div>

      {/* 📊 STATS */}
      <div className="grid grid-cols-4 gap-4 mb-6">

        <div className="bg-gray-800 p-4 rounded text-center">
          <p className="text-sm text-gray-400">💧 Flow Rate</p>
          <h2 className="text-2xl font-bold">{flow} L/min</h2>
        </div>

        <div className="bg-gray-800 p-4 rounded text-center">
          <p className="text-sm text-gray-400">⚙️ Pressure</p>
          <h2 className="text-2xl font-bold">{pressure} PSI</h2>
        </div>

        <div className="bg-gray-800 p-4 rounded text-center">
          <p className="text-sm text-gray-400">🚨 Alerts</p>
          <h2 className="text-2xl font-bold text-red-400">{alerts.length}</h2>
        </div>

        <div className="bg-gray-800 p-4 rounded text-center">
          <p className="text-sm text-gray-400">💰 Savings</p>
          <h2 className="text-2xl font-bold text-green-400">₹8,240</h2>
        </div>

      </div>

      {/* MAIN GRID */}
      <div className="grid grid-cols-3 gap-4">

        {/* 🚨 Alerts */}
        <div className="bg-gray-800 p-4 rounded">
          <h2 className="text-xl mb-3">🚨 Alerts</h2>

          {alerts.length === 0 ? (
            <p>No alerts</p>
          ) : (
            alerts.map((a, i) => {
              let color = "bg-yellow-500";

              if (a.message.includes("CRITICAL")) color = "bg-red-600";
              else if (a.message.includes("LEAK")) color = "bg-orange-500";
              else if (a.message.includes("TOXIC")) color = "bg-purple-600";

              return (
                <div
                  key={i}
                  className={`${color} animate-pulse text-black p-2 mb-2 rounded font-semibold flex justify-between`}
                >
                  <span>{a.message}</span>
                  <span className="text-xs">{a.time}</span>
                </div>
              );
            })
          )}

          <button
            onClick={() => sendWhatsAppAlert("🚨 AquaVision Alert")}
            className="bg-green-600 px-3 py-1 rounded mt-3"
          >
            Send WhatsApp Alert
          </button>
        </div>

        {/* 🗺️ Map */}
        <div className="bg-gray-800 p-2 rounded">
          <MapContainer
            center={location}
            zoom={13}
            key={location.toString()}
            style={{ height: "300px", width: "100%" }}
          >
            <TileLayer
              attribution="&copy; OpenStreetMap contributors"
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <Marker position={location}>
              <Popup>
                📍 Status: {alerts[0]?.message || "SAFE"}
              </Popup>
            </Marker>
          </MapContainer>
        </div>

        {/* 📊 Telemetry */}
        <div className="bg-gray-800 p-4 rounded">
          <h2 className="text-xl mb-3">📊 Telemetry</h2>

          {data.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={data}>
                <CartesianGrid stroke="#444" />
                <XAxis dataKey="time" hide />
                <YAxis domain={[0, "auto"]} />
                <Tooltip />
                <Line type="monotone" dataKey="flow" stroke="#00f5ff" strokeWidth={3} dot={false} />
                <Line type="monotone" dataKey="pressure" stroke="#ff4d4f" strokeWidth={3} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <p>Loading chart...</p>
          )}

          <p className="mt-2">Flow: {flow}</p>
          <p>Pressure: {pressure}</p>
        </div>

      </div>

      {/* 🧠 AI Insight */}
      <div className="bg-gray-800 p-4 rounded mt-4">
        <h2 className="text-lg mb-2">🧠 AI Insight</h2>
        <p>
          {pressure < 40
            ? "⚠️ Pressure dropping rapidly. Possible leak forming."
            : "✅ System operating normally"}
        </p>
      </div>

    </div>
  );
};

export default Dashboard;