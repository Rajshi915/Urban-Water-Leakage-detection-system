export default function FieldEngineer({ goBack }) {
  return (
    <div className="bg-[#10131a] text-white min-h-screen flex flex-col">

      {/* HEADER */}
      <header className="fixed top-0 left-0 w-full z-50 bg-[#10131a] flex justify-between items-center px-6 py-4">
        <h1 className="text-lg font-bold text-blue-300 uppercase">
          Leak Investigation - Sector 3
        </h1>

        <button
          onClick={goBack}
          className="bg-gray-700 px-3 py-1 rounded"
        >
          Back
        </button>
      </header>

      {/* MAIN */}
      <main className="pt-20 pb-28 px-4 flex flex-col gap-4 max-w-4xl mx-auto w-full">

        {/* MAP */}
        <section className="relative w-full h-[300px] rounded-xl overflow-hidden bg-gray-800">
          <img
            src="https://maps.geoapify.com/v1/staticmap?style=osm-bright&width=600&height=300&center=lonlat:78.1738,26.2494&zoom=12"
            alt="map"
            className="w-full h-full object-cover opacity-70"
          />

          <div className="absolute top-4 left-4 bg-black/70 px-3 py-1 rounded">
            Live Telemetry
          </div>

          {/* Engineer */}
          <div className="absolute top-1/2 left-1/3">
            <div className="w-4 h-4 bg-blue-400 rounded-full animate-ping"></div>
          </div>

          {/* Leak point */}
          <div className="absolute top-1/3 left-2/3 text-red-500 text-2xl">
            📍
          </div>
        </section>

        {/* GRID */}
        <div className="grid md:grid-cols-2 gap-4">

          {/* TASK */}
          <div className="bg-gray-800 p-4 rounded-xl">
            <h2 className="text-sm text-gray-400 mb-2">Task</h2>

            <p className="text-lg font-bold text-blue-300">
              Pressure Drop / Leak
            </p>

            <div className="flex justify-between mt-4 text-sm">
              <div>
                <p className="text-gray-400">Time</p>
                <p>14:02</p>
              </div>
              <div>
                <p className="text-gray-400">Distance</p>
                <p>0.4 MI</p>
              </div>
            </div>
          </div>

          {/* STATUS */}
          <div className="bg-gray-800 p-4 rounded-xl">
            <h2 className="text-sm text-gray-400 mb-2">Progress</h2>

            <p className="text-green-400">✔ Detected</p>
            <p className="text-green-400">✔ Dispatched</p>
            <p className="text-blue-400 animate-pulse">● In Progress</p>
          </div>

        </div>

        {/* ENGINEER INFO */}
        <div className="bg-gray-700 p-4 rounded-xl flex justify-between">
          <div>
            <p className="text-sm">Assigned: Sector 7G</p>
            <p className="text-xs text-gray-400">ID: WTR-9921</p>
          </div>
        </div>

      </main>

      {/* BUTTONS */}
      <div className="fixed bottom-0 w-full px-4 pb-4 grid grid-cols-2 gap-4">
        <button className="bg-blue-500 py-4 rounded-xl font-bold">
          Open Maps
        </button>

        <button className="bg-green-500 py-4 rounded-xl font-bold">
          Mark Resolved
        </button>
      </div>

    </div>
  );
}