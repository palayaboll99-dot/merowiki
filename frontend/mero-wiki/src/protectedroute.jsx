import { useEffect } from "react";
import { Navigate, useNavigate } from "react-router-dom";

function hasValidAccessToken() {
  const token = localStorage.getItem("access_token");
  return Boolean(token && token !== "null" && token !== "undefined");
}

function ProtectedRoute({ children }) {
  const navigate = useNavigate();

  useEffect(() => {
    const redirectIfLoggedOut = () => {
      if (!hasValidAccessToken()) {
        navigate("/login", { replace: true });
      }
    };

    window.addEventListener("pageshow", redirectIfLoggedOut);
    window.addEventListener("storage", redirectIfLoggedOut);
    return () => {
      window.removeEventListener("pageshow", redirectIfLoggedOut);
      window.removeEventListener("storage", redirectIfLoggedOut);
    };
  }, [navigate]);

  return hasValidAccessToken()
    ? children
    : <Navigate to="/login" replace />;
}

export default ProtectedRoute;
