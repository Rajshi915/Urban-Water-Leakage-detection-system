import React from "react";

export default function PublicPortal() {
  return (
    <div className="min-h-screen bg-[#0a0c10] text-white flex flex-col items-center justify-center p-6">

      <h1 className="text-3xl font-bold text-blue-400 mb-6">
        AquaVision Public Portal
      </h1>

      <div className="bg-[#111827] p-6 rounded-xl border border-white/10 max-w-md w-full text-center">
        <p className="text-gray-300 mb-4">
          Report water issues in your area
        </p>

        <textarea
          placeholder="Describe the issue..."
          className="w-full p-3 rounded bg-black/40 border border-gray-700 mb-4"
        />

        <button className="w-full bg-yellow-400 text-black py-2 rounded font-bold">
          Submit Report
        </button>
      </div>

    </div>
  );
}