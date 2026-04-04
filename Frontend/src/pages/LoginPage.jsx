import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Activity, Wrench, ShieldAlert, Droplets, X } from 'lucide-react';

export default function LoginPage() {
  const navigate = useNavigate();
  const [showAbout, setShowAbout] = useState(false);

  const roles = [
    {
      id: 'supervisor',
      name: 'Control Room Supervisor',
      description: 'Monitor city-wide telemetry and manage leakage alerts.',
      icon: Activity,
      path: '/dashboard',
      color: 'from-blue-500 to-cyan-400',
      shadow: 'hover:shadow-cyan-500/20'
    },
    {
      id: 'engineer',
      name: 'Field Engineer',
      description: 'Access AR views, repair instructions, and location metrics.',
      icon: Wrench,
      path: '/engineer',
      color: 'from-emerald-500 to-teal-400',
      shadow: 'hover:shadow-emerald-500/20'
    },
    {
      id: 'public',
      name: 'Public Reporter',
      description: 'Report visible anomalies and submit local water leakages.',
      icon: ShieldAlert,
      path: '/public',
      color: 'from-purple-500 to-pink-400',
      shadow: 'hover:shadow-purple-500/20'
    }
  ];

  return (
    <div className="min-h-screen bg-[#050B14] flex flex-col items-center justify-center p-6 relative overflow-hidden font-sans">
      {/* Background Decorative Elements */}
      <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-blue-900/20 blur-[120px] rounded-full pointer-events-none"></div>
      <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-cyan-900/20 blur-[120px] rounded-full pointer-events-none"></div>

      {/* Navigation Bar */}
      <nav className="absolute top-0 w-full p-6 flex justify-center z-20">
        <div className="flex gap-6 md:gap-10 bg-white/5 border border-white/10 px-8 py-3 rounded-full backdrop-blur-md shadow-lg">
          <button onClick={() => navigate('/')} className="text-white/80 hover:text-cyan-400 font-medium transition-colors text-sm md:text-base">
            Home
          </button>
          <button onClick={() => setShowAbout(true)} className="text-white/80 hover:text-cyan-400 font-medium transition-colors text-sm md:text-base">
            About Project
          </button>
        </div>
      </nav>

      {/* Main Container */}
      <div className="z-10 text-center mb-16 mt-20">
        <div className="flex items-center justify-center mb-6">
          <div className="relative">
            <Droplets className="w-16 h-16 text-cyan-400 relative z-10 drop-shadow-[0_0_15px_rgba(34,211,238,0.5)]" />
            <div className="absolute inset-0 bg-cyan-400 blur-2xl opacity-40"></div>
          </div>
        </div>
        <h1 className="text-5xl md:text-7xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-cyan-400 via-blue-500 to-indigo-500 tracking-tight mb-6 pb-2 drop-shadow-sm">
          AquaVision AI
        </h1>
        <p className="text-blue-200/70 text-lg md:text-xl max-w-2xl mx-auto font-light leading-relaxed">
          Intelligent Urban Water Leakage Detection System. <br className="hidden md:block" /> Select your authorization protocol to continue.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-6xl w-full z-10 px-4">
        {roles.map((role) => (
          <button
            key={role.id}
            onClick={() => navigate(role.path)}
            className={`group relative flex flex-col items-center text-left p-10 rounded-3xl bg-[#0d1624]/80 border border-white/5 backdrop-blur-xl transition-all duration-300 hover:-translate-y-2 hover:bg-[#121d2d] shadow-xl ${role.shadow}`}
          >
            {/* Hover Gradient Overlay */}
            <div className={`absolute inset-0 bg-gradient-to-br opacity-0 group-hover:opacity-5 transition-opacity rounded-3xl duration-500 ${role.color}`}></div>
            
            {/* Icon Wrapper */}
            <div className={`w-20 h-20 rounded-2xl mb-8 flex items-center justify-center bg-gradient-to-br ${role.color} shadow-lg relative overflow-hidden backdrop-blur-xl group-hover:scale-110 transition-transform duration-300`}>
              <div className="absolute inset-0 bg-black/20"></div>
              <role.icon className="w-10 h-10 text-white relative z-10 drop-shadow-md" />
            </div>
            
            <h2 className="text-2xl font-bold text-white mb-4 w-full text-center tracking-wide group-hover:text-cyan-300 transition-colors duration-300">
              {role.name}
            </h2>
            <p className="text-blue-100/60 text-center leading-relaxed font-light text-sm md:text-base">
              {role.description}
            </p>

            {/* Bottom animated border line */}
            <div className="absolute bottom-0 left-0 right-0 h-1 bg-white/5 overflow-hidden rounded-b-3xl">
              <div className={`h-full bg-gradient-to-r ${role.color} w-0 group-hover:w-full transition-all duration-500 ease-out`}></div>
            </div>
          </button>
        ))}
      </div>
      
      <div className="absolute bottom-6 text-blue-200/30 text-xs tracking-widest font-light z-10 uppercase text-center w-full">
        Secure Protocol • AquaVision v2.1.0 • Operations Online
      </div>

      {/* About Modal */}
      {showAbout && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="bg-[#0d1624] border border-cyan-500/30 rounded-3xl p-8 max-w-lg w-full relative shadow-2xl shadow-cyan-900/20 animate-in fade-in zoom-in-95 duration-200">
            <button 
              onClick={() => setShowAbout(false)}
              className="absolute top-6 right-6 text-white/50 hover:text-white transition-colors"
            >
              <X className="w-6 h-6" />
            </button>
            <div className="flex items-center gap-3 mb-6">
              <Droplets className="w-8 h-8 text-cyan-400" />
              <h3 className="text-2xl font-bold text-white">About AquaVision</h3>
            </div>
            <div className="space-y-4 text-blue-100/80 leading-relaxed font-light">
              <p>AquaVision is a cutting-edge urban water telemetry system designed to detect, locate, and manage anomalies in city-wide water distribution networks.</p>
              <p>By leveraging advanced AI analytics and real-time sensory data, it empowers stakeholders to rapidly respond to pressure drops and pipeline failures.</p>
              <p>Our mission is to conserve vital water resources, minimize infrastructure damage, and ensure sustainable urban environments for tomorrow.</p>
            </div>
            <button 
              onClick={() => setShowAbout(false)}
              className="mt-8 w-full py-3 bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white rounded-xl font-medium transition-all shadow-lg"
            >
              Acknowledge
            </button>
          </div>
        </div>
      )}
    </div>
  );
}