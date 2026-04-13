import { useEffect, ComponentType } from "react";
import { useRouter } from "next/router";
import { useAuthStore } from "@/hooks/useAuthStore";

export function withAuth<P extends object>(WrappedComponent: ComponentType<P>) {
  return function ProtectedPage(props: P) {
    const { isAuthenticated } = useAuthStore();
    const router = useRouter();

    useEffect(() => {
      if (!isAuthenticated) {
        router.replace("/login");
      }
    }, [isAuthenticated, router]);

    if (!isAuthenticated) {
      return (
        <div className="flex items-center justify-center min-h-screen">
          <div className="spinner" />
        </div>
      );
    }

    return <WrappedComponent {...props} />;
  };
}
