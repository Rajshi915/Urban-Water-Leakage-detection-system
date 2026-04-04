import { useNavigate, useLocation } from "react-router-dom";

const navLinks = [
  { path: "/dashboard", label: "Dashboard", icon: "📊" },
  { path: "/engineer", label: "Field Engineer", icon: "🔧" },
  { path: "/public", label: "Public Portal", icon: "📢" },
];

export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <nav className="w-full bg-[#0d1017]/95 backdrop-blur border-b border-white/10 px-6 py-3 flex items-center justify-between sticky top-0 z-[999]">

      {/* Logo */}
      <div
        onClick={() => navigate("/")}
        className="flex items-center gap-2 cursor-pointer group"
      >
        <span className="text-xl">💧</span>
        <span className="text-lg font-bold tracking-widest text-blue-300 group-hover:text-blue-200 transition">
          AQUAVISION
        </span>
      </div>

      {/* Nav links */}
      <div className="flex items-center gap-1">
        {navLinks.map((link) => {
          const isActive = location.pathname === link.path;
          return (
            <button
              key={link.path}
              onClick={() => navigate(link.path)}
              className={`
                px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200
                flex items-center gap-2
                ${isActive
                  ? "bg-blue-500/20 text-blue-300 border border-blue-500/30"
                  : "text-gray-400 hover:text-white hover:bg-white/5 border border-transparent"
                }
              `}
            >
              <span>{link.icon}</span>
              <span>{link.label}</span>
            </button>
          );
        })}
      </div>

      {/* Logout */}
      <button
        onClick={() => navigate("/")}
        className="text-sm text-gray-500 hover:text-red-400 transition px-3 py-1.5 rounded-lg hover:bg-red-500/10 border border-transparent hover:border-red-500/20"
      >
        ← Logout
      </button>
    </nav>
  );
}
