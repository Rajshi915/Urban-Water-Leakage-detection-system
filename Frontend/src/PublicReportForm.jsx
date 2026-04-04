 import React, { useState } from "react";

const PublicReportForm = ({ goBack }) => {
  const [description, setDescription] = useState("");

  const handleSubmit = () => {
    console.log("📩 Public Report:", description);
    alert("Report submitted (demo mode) ✅");
    setDescription("");
  };

  return (
    <div className="min-h-screen bg-[#10131a] text-white">
      
      {/* HEADER */}
      <header className="flex justify-between items-center px-6 py-4 border-b border-white/10">
        <div className="flex items-center gap-4">
          <button
            onClick={goBack}
            className="text-blue-400 px-3 py-1 rounded hover:bg-white/10"
          >
            ←
          </button>
          <h1 className="text-xl font-bold text-blue-400">
            REPORT ISSUE
          </h1>
        </div>
      </header>

      {/* MAIN */}
      <main className="max-w-2xl mx-auto p-6 space-y-6">

        <div>
          <h2 className="text-2xl font-bold mb-2">
            Public Issue Report
          </h2>
          <p className="text-gray-400 text-sm">
            Provide details to help response team
          </p>
        </div>

        {/* LOCATION */}
        <div className="bg-[#191c22] p-5 rounded-xl space-y-3">
          <p className="text-xs text-blue-400 uppercase">
            Location
          </p>
          <div className="bg-black/40 p-3 rounded">
            📍 Sector 4 - Pine Street
          </div>
          <button className="px-4 py-2 bg-gray-700 rounded">
            Refine Location
          </button>
        </div>

        {/* DESCRIPTION */}
        <div>
          <p className="text-xs text-blue-400 mb-2">Description</p>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe issue..."
            className="w-full h-28 bg-[#191c22] p-3 rounded"
          />
        </div>

        {/* IMAGE */}
        <div>
          <p className="text-xs text-blue-400 mb-2">Upload Image</p>
          <div className="border-2 border-dashed border-gray-600 p-8 text-center rounded-xl">
            📷 Add Photo (demo only)
          </div>
        </div>

        {/* SUBMIT */}
        <button
          onClick={handleSubmit}
          className="w-full bg-blue-500 py-3 rounded font-bold hover:bg-blue-600"
        >
          Submit Report
        </button>

        <div className="text-sm text-gray-400">
          AI will analyze this report to prioritize response.
        </div>

      </main>
    </div>
  );
};

export default PublicReportForm;