import type { AppProps } from "next/app";
import { useEffect } from "react";
import { Toaster } from "react-hot-toast";
import { useAuthStore } from "@/hooks/useAuthStore";
import "@/styles/globals.css";

export default function App({ Component, pageProps }: AppProps) {
  const hydrate = useAuthStore((s) => s.hydrate);

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  return (
    <>
      <Component {...pageProps} />
      <Toaster
        position="bottom-right"
        toastOptions={{
          style: {
            background: "#1e1e23",
            color: "#f0f0f4",
            border: "1px solid #2a2a32",
            fontSize: "0.85rem",
            fontFamily: "var(--font-body)",
          },
          success: { iconTheme: { primary: "#6ee7b7", secondary: "#0f0f11" } },
          error:   { iconTheme: { primary: "#f87171", secondary: "#0f0f11" } },
        }}
      />
    </>
  );
}
