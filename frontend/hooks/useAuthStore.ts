import { create } from "zustand";
import type { User, AuthTokens } from "@/types";
import { authService } from "@/services/authService";

interface AuthStore {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  setUser: (user: User | null) => void;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string, email?: string, role?: "admin" | "user") => Promise<void>;
  logout: () => void;
  hydrate: () => Promise<void>;
}

export const useAuthStore = create<AuthStore>((set) => ({
  user: null,
  isAuthenticated: authService.isAuthenticated(),
  isLoading: false,

  setUser: (user) => set({ user, isAuthenticated: !!user }),

  login: async (username, password) => {
    set({ isLoading: true });
    try {
      const resp = await authService.login({ username, password });
      set({ user: resp.user, isAuthenticated: true });
    } finally {
      set({ isLoading: false });
    }
  },

  register: async (username, password, email, role = "user") => {
    set({ isLoading: true });
    try {
      const resp = await authService.register({ username, password, email, role });
      set({ user: resp.user, isAuthenticated: true });
    } finally {
      set({ isLoading: false });
    }
  },

  logout: () => {
    authService.logout();
    set({ user: null, isAuthenticated: false });
  },

  hydrate: async () => {
    if (!authService.isAuthenticated()) return;
    try {
      const user = await authService.me();
      set({ user, isAuthenticated: true });
    } catch {
      authService.logout();
      set({ user: null, isAuthenticated: false });
    }
  },
}));
