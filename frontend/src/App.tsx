import { Navigate, Route, Routes } from "react-router-dom";
import { readToken } from "./auth";
import { LibraryPage } from "./pages/LibraryPage";
import { LoginPage } from "./pages/LoginPage";
import { ReaderManagementPage } from "./pages/ReaderManagementPage";
import { ReaderWorkspace } from "./pages/ReaderWorkspace";
import { Shell } from "./Shell";

function Home(): JSX.Element {
  return <Navigate to={readToken() ? "/library" : "/login"} replace />;
}

export function App(): JSX.Element {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Shell />}>
        <Route path="/library" element={<LibraryPage />} />
        <Route path="/reader" element={<ReaderWorkspace />}>
          <Route path="manage" element={<ReaderManagementPage />} />
        </Route>
      </Route>
    </Routes>
  );
}
