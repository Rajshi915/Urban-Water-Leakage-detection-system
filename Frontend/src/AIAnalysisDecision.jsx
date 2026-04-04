import React from "react";

const AIAnalysisDecision = ({ goBack }) => {
  return (
    <div className="min-h-screen bg-[#10131a] text-white p-6">

      {/* Back Button */}
      <button
        onClick={goBack}
        className="mb-6 px-4 py-2 bg-blue-500 rounded"
      >
        ← Back
      </button>

      {/* ALERT HEADER */}
      <div className="bg-red-900/30 border-l-4 border-red-500 p-4 rounded mb-6">
        <h2 className="text-xl font-bold text-red-400">
          🚨 CRITICAL ALERT: SECTOR 3
        </h2>
        <p className="text-sm text-gray-300">
          Pressure deviation exceeded safety threshold
        </p>
      </div>

      {/* AI ANALYSIS */}
      <div className="bg-[#191c22] p-6 rounded-xl">
        <h3 className="text-lg font-bold mb-4">AI ANALYSIS</h3>

        <ul className="space-y-3 text-sm">
          <li>🔻 Pressure dropped 38%</li>
          <li>🔺 Flow increased 52%</li>
          <li>💧 Soil moisture high</li>
          <li>☀️ No rainfall detected</li>
        </ul>

        <div className="mt-6 p-4 bg-black/40 rounded">
          High probability of pipeline leak. Immediate action required.
        </div>
      </div>

      {/* ACTION BUTTONS */}
      <div className="mt-6 flex gap-4">
        <button className="bg-green-500 px-4 py-2 rounded">
          Dispatch Team
        </button>

        <button className="bg-red-500 px-4 py-2 rounded">
          Isolate Supply
        </button>

        <button className="bg-gray-600 px-4 py-2 rounded">
          Ignore
        </button>
      </div>
    </div>
  );
};

export default AIAnalysisDecision;