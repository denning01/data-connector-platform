import { useEffect } from "react";
import { useRouter } from "next/router";
import { useAuthStore } from "@/hooks/useAuthStore";

export default function IndexPage() {
  const router = useRouter();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);

  useEffect(() => {
    router.replace(isAuthenticated ? "/dashboard" : "/login");
  }, [isAuthenticated, router]);

  return null;
}
