import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Camera, CheckCircle2, ShieldAlert, Droplets, Waves, Thermometer, Wind, ArrowLeft, UploadCloud } from "lucide-react";

export default function PublicPortal() {
  const navigate = useNavigate();
  const [submitted, setSubmitted] = useState(false);
  const [image, setImage] = useState(null);
  const [description, setDescription] = useState("");
  const [selectedIssue, setSelectedIssue] = useState(null);

  const issueTypes = [
    { id: "burst", label: "Burst Pipe", icon: Waves, color: "text-blue-400", bg: "bg-blue-500/10", border: "border-blue-500/30", activeBorder: "border-blue-400" },
    { id: "leak", label: "Continuous Leak/Drip", icon: Droplets, color: "text-cyan-400", bg: "bg-cyan-500/10", border: "border-cyan-500/30", activeBorder: "border-cyan-400" },
    { id: "contamination", label: "Contaminated Water", icon: Thermometer, color: "text-amber-400", bg: "bg-amber-500/10", border: "border-amber-500/30", activeBorder: "border-amber-400" },
    { id: "pressure", label: "Low/No Water Pressure", icon: Wind, color: "text-purple-400", bg: "bg-purple-500/10", border: "border-purple-500/30", activeBorder: "border-purple-400" },
  ];

  const handleSubmit = () => {
    if (!selectedIssue) {
      alert("Please select the type of problem you observed.");
      return;
    }
    if (!description && !image) {
      alert("Please provide a brief description or an image of the issue.");
      return;
    }

    const report = {
      issue: selectedIssue.label,
      description,
      time: new Date().toLocaleTimeString(),
      status: "Pending",
    };

    localStorage.setItem("report", JSON.stringify(report));
    setSubmitted(true);
  };

  const resetForm = () => {
    setSubmitted(false);
    setSelectedIssue(null);
    setDescription("");
    setImage(null);
  };

  return (
    <div className="min-h-screen bg-[#050B14] text-white flex flex-col font-sans relative overflow-x-hidden">
      {/* Background Ornaments */}
      <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-blue-900/10 blur-[120px] rounded-full pointer-events-none"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-purple-900/10 blur-[120px] rounded-full pointer-events-none"></div>

      {/* Header */}
      <header className="fixed top-0 left-0 w-full z-50 bg-[#0d1624]/80 backdrop-blur-md border-b border-white/5 flex flex-col sm:flex-row justify-between items-center px-4 sm:px-8 py-4 shadow-lg">
        <div className="flex items-center gap-3 w-full sm:w-auto justify-between sm:justify-start">
          <div className="flex items-center gap-2">
            <ShieldAlert className="w-6 h-6 text-pink-400" />
            <h1 className="text-lg sm:text-xl font-bold text-white tracking-wide">
              Public Safety Portal
            </h1>
          </div>
          <button 
            onClick={() => navigate('/')} 
            className="sm:hidden text-gray-400 hover:text-white"
          >
            <ArrowLeft className="w-6 h-6" />
          </button>
        </div>
        <button 
          onClick={() => navigate('/')} 
          className="hidden sm:flex items-center gap-2 bg-white/5 hover:bg-white/10 text-white px-5 py-2 rounded-lg font-medium transition-colors text-sm border border-white/10"
        >
          <ArrowLeft className="w-4 h-4" /> Go Back
        </button>
      </header>

      {/* Main Content */}
      <main className="flex-1 flex flex-col items-center justify-center pt-28 pb-20 px-4 sm:px-6 relative z-10 w-full max-w-4xl mx-auto">
        
        {/* Title Section */}
        <div className="text-center mb-10 w-full">
          <h2 className="text-3xl sm:text-5xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-pink-400 to-purple-500 mb-4 drop-shadow-sm">
            Report a Water Issue
          </h2>
          <p className="text-blue-100/60 text-sm sm:text-base max-w-xl mx-auto font-light leading-relaxed">
            Your reports help us maintain city infrastructure. Select the problem category below, add details, and our AI will route it to dispatch.
          </p>
        </div>

        {/* Portal Form Card */}
        <div className="bg-[#0d1624]/60 backdrop-blur-xl p-6 sm:p-10 rounded-3xl border border-white/10 w-full shadow-2xl flex flex-col">
          
          {submitted ? (
            <div className="flex flex-col items-center justify-center py-10 animate-in fade-in zoom-in duration-500">
              <div className="w-24 h-24 bg-green-500/20 rounded-full flex items-center justify-center mb-6 border border-green-500/40 shadow-[0_0_30px_rgba(34,197,94,0.3)]">
                <CheckCircle2 className="w-12 h-12 text-green-400" />
              </div>
              <h3 className="text-2xl font-bold text-white mb-2">Report Successfully Lodged</h3>
              <p className="text-gray-400 text-center max-w-md mb-8">
                Your issue has been recorded and an engineering team will investigate shortly. Thank you for keeping our community safe.
              </p>
              <button
                onClick={resetForm}
                className="bg-white/10 hover:bg-white/20 text-white px-8 py-3 rounded-xl font-medium transition-colors border border-white/10"
              >
                Submit Another Report
              </button>
            </div>
          ) : (
            <div className="flex flex-col gap-8 w-full">
              
              {/* Step 1: Issue Selection */}
              <div>
                <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-widest mb-4 flex items-center gap-2">
                  <span className="bg-pink-500 w-6 h-6 rounded-full flex items-center justify-center text-white text-xs font-bold shadow-md">1</span>
                  What kind of problem are you facing?
                </h3>
                
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {issueTypes.map((issue) => (
                    <button
                      key={issue.id}
                      onClick={() => setSelectedIssue(issue)}
                      className={`relative flex items-center gap-4 p-4 rounded-2xl transition-all duration-300 text-left border ${
                        selectedIssue?.id === issue.id 
                          ? `bg-[#121d2d] ${issue.activeBorder} shadow-[0_0_15px_rgba(255,255,255,0.05)] scale-[1.02]` 
                          : `bg-[#0d1624] border-white/5 hover:bg-white/5 hover:border-white/20`
                      }`}
                    >
                      <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${issue.bg} ${issue.border} border`}>
                        <issue.icon className={`w-6 h-6 ${issue.color}`} />
                      </div>
                      <div>
                        <p className={`font-bold ${selectedIssue?.id === issue.id ? "text-white" : "text-gray-300"}`}>
                          {issue.label}
                        </p>
                      </div>
                      {selectedIssue?.id === issue.id && (
                        <div className="absolute right-4">
                          <CheckCircle2 className={`w-5 h-5 ${issue.color}`} />
                        </div>
                      )}
                    </button>
                  ))}
                </div>
              </div>

              {/* Step 2: Description & Photo */}
              <div>
                <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-widest mb-4 flex items-center gap-2">
                  <span className="bg-pink-500 w-6 h-6 rounded-full flex items-center justify-center text-white text-xs font-bold shadow-md">2</span>
                  Provide details & photo (optional)
                </h3>
                
                <div className="grid grid-cols-1 md:grid-cols-5 gap-6">
                  {/* Textarea */}
                  <div className="md:col-span-3">
                    <textarea
                      placeholder="Add any helpful details about the exact location, intensity, or duration of the problem..."
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      className="w-full h-full min-h-[140px] p-4 rounded-2xl bg-[#050b14] border border-white/10 text-gray-200 focus:outline-none focus:border-pink-500/50 focus:ring-1 focus:ring-pink-500/50 transition resize-none shadow-inner"
                    />
                  </div>

                  {/* Image Upload */}
                  <div className="md:col-span-2">
                    <label className={`block h-[140px] rounded-2xl border-2 border-dashed transition-colors duration-300 cursor-pointer overflow-hidden group
                      ${image ? 'border-pink-500/50 bg-[#050b14]' : 'border-white/10 hover:border-pink-500/30 hover:bg-white/5 bg-[#050b14]/50'}`
                    }>
                      {image ? (
                        <div className="relative w-full h-full">
                          <img
                            src={URL.createObjectURL(image)}
                            alt="Issue Preview"
                            className="w-full h-full object-cover"
                          />
                          <div className="absolute inset-0 bg-black/50 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                            <span className="text-white text-xs font-bold tracking-wider">CHANGE PHOTO</span>
                          </div>
                        </div>
                      ) : (
                        <div className="w-full h-full flex flex-col items-center justify-center text-gray-400 gap-2">
                          <div className="w-10 h-10 rounded-full bg-white/5 flex items-center justify-center group-hover:scale-110 transition-transform">
                            <Camera className="w-5 h-5 text-gray-300" />
                          </div>
                          <span className="text-xs uppercase tracking-widest font-semibold mt-1">Tap to Upload</span>
                        </div>
                      )}
                      <input
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => setImage(e.target.files[0])}
                      />
                    </label>
                  </div>
                </div>
              </div>

              {/* Submit Button */}
              <div className="mt-4">
                <button
                  onClick={handleSubmit}
                  className="w-full py-4 bg-gradient-to-r from-pink-600 to-purple-600 hover:from-pink-500 hover:to-purple-500 text-white rounded-2xl font-bold tracking-widest uppercase transition-all shadow-[0_0_20px_rgba(236,72,153,0.3)] hover:shadow-[0_0_30px_rgba(236,72,153,0.5)] hover:-translate-y-1 flex items-center justify-center gap-3"
                >
                  <UploadCloud className="w-5 h-5" /> Submit Issue to Dispatch
                </button>
              </div>

            </div>
          )}
        </div>
      </main>
    </div>
  );
}