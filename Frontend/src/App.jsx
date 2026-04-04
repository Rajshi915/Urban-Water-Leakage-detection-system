import { Routes, Route } from "react-router-dom";
import LoginPage from "./pages/LoginPage";
import ControlRoomDashboard from "./pages/ControlRoomDashboard";
import FieldEngineer from "./pages/FieldEngineer";
import PublicPortal from "./pages/PublicPortal";

function App() {
  return (
    <Routes>
      <Route path="/" element={<LoginPage />} />
      <Route path="/dashboard" element={<ControlRoomDashboard />} />
      <Route path="/engineer" element={<FieldEngineer />} />
      <Route path="/public" element={<PublicPortal />} />
    </Routes>
  );
}

export default App;