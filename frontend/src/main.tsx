import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import { initAuth } from "./auth";
import "./styles.css";

initAuth().then((user) =>
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <App user={user} />
    </StrictMode>,
  ),
);
