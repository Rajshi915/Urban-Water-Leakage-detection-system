import React from "react";

const SupervisorAnalytics = ({ goBack }) => {
  return (
    <div className="min-h-screen bg-[#10131a] text-white p-6">

      <button
        onClick={goBack}
        className="mb-6 px-4 py-2 bg-blue-500 rounded"
      >
        ← Back
      </button>

      <h1 className="text-3xl font-bold mb-6">Supervisor Analytics</h1>

      <div className="grid md:grid-cols-4 gap-4">

        <div className="bg-[#191c22] p-6 rounded-xl">
          <p>Total Leaks</p>
          <h2 className="text-3xl font-bold">42</h2>
        </div>

        <div className="bg-[#191c22] p-6 rounded-xl">
          <p>Water Saved</p>
          <h2 className="text-3xl font-bold">1.2M L</h2>
        </div>

        <div className="bg-[#191c22] p-6 rounded-xl">
          <p>Cost Savings</p>
          <h2 className="text-3xl font-bold">₹84,500</h2>
        </div>

        <div className="bg-[#191c22] p-6 rounded-xl">
          <p>Avg Response</p>
          <h2 className="text-3xl font-bold">18 min</h2>
        </div>

      </div>
    </div>
  );
};

export default SupervisorAnalytics;