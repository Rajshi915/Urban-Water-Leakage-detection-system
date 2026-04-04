import { useNavigate } from "react-router-dom";

export default function LoginPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-[#0b0f19] text-white flex flex-col items-center justify-center px-6">

      {/* HEADING */}
      <h1 className="text-5xl font-extrabold tracking-widest text-blue-300 mb-4">
        AQUAVISION
      </h1>

      <p className="text-gray-400 text-center max-w-xl mb-12">
        Precision Water Intelligence 🚀 <br />
        Real-time monitoring • AI alerts • Predictive maintenance
      </p>

      {/* CARDS */}
      <div className="grid md:grid-cols-3 gap-8 w-full max-w-6xl">

        {/* FIELD ENGINEER */}
        <div className="backdrop-blur-xl bg-white/5 border border-white/10 p-8 rounded-2xl hover:scale-105 transition duration-300 shadow-xl">
          <h2 className="text-2xl font-bold text-blue-300 mb-3 uppercase">
            Field Engineer
          </h2>
          <p className="text-gray-400 text-sm mb-6">
            Maintenance & telemetry systems for on-site diagnostics.
          </p>

          <button
            onClick={() => navigate("/engineer")}
            className="w-full py-3 bg-blue-500 rounded-lg font-bold tracking-wide hover:bg-blue-600"
          >
            Initialize Login
          </button>
        </div>

        {/* SUPERVISOR */}
        <div className="backdrop-blur-xl bg-white/5 border border-white/10 p-8 rounded-2xl hover:scale-105 transition duration-300 shadow-xl">
          <h2 className="text-2xl font-bold text-green-300 mb-3 uppercase">
            Supervisor
          </h2>
          <p className="text-gray-400 text-sm mb-6">
            Analytics & KPIs dashboard for infrastructure oversight.
          </p>

          <button
            onClick={() => navigate("/dashboard")}
            className="w-full py-3 bg-green-500 rounded-lg font-bold tracking-wide hover:bg-green-600"
          >
            Command Access
          </button>
        </div>

        {/* PUBLIC */}
        <div className="backdrop-blur-xl bg-white/5 border border-white/10 p-8 rounded-2xl hover:scale-105 transition duration-300 shadow-xl">
          <h2 className="text-2xl font-bold text-yellow-300 mb-3 uppercase">
            Public Portal
          </h2>
          <p className="text-gray-400 text-sm mb-6">
            Report infrastructure issues and leaks.
          </p>

          <button
            onClick={() => navigate("/public")}
            className="w-full py-3 bg-yellow-500 rounded-lg font-bold tracking-wide hover:bg-yellow-600"
          >
            File Report
          </button>
        </div>

      </div>

      {/* FOOTER */}
      <p className="mt-12 text-xs text-gray-500 tracking-widest">
        SYSTEM STATUS: ONLINE ⚡
      </p>
    </div>
  );
}