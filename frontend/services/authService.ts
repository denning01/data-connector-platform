import Cookies from "js-cookie";
import apiClient from "./apiClient";
import type { User, AuthTokens } from "@/types";

const COOKIE_OPTS = { sameSite: "strict" as const, expires: 7 };

export interface LoginPayload {
  username: string;
  password: string;
}

export interface RegisterPayload extends LoginPayload {
  email?: string;
  role?: "admin" | "user";
}

export interface AuthResponse {
  success: boolean;
  user: User;
  tokens: AuthTokens;
}

export const authService = {
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const { data } = await apiClient.post<AuthResponse>("/api/auth/login/", payload);
    authService.saveTokens(data.tokens);
    return data;
  },

  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const { data } = await apiClient.post<AuthResponse>("/api/auth/register/", payload);
    authService.saveTokens(data.tokens);
    return data;
  },

  async me(): Promise<User> {
    const { data } = await apiClient.get<{ success: boolean; user: User }>("/api/auth/me/");
    return data.user;
  },

  saveTokens(tokens: AuthTokens): void {
    Cookies.set("access_token", tokens.access, COOKIE_OPTS);
    Cookies.set("refresh_token", tokens.refresh, COOKIE_OPTS);
  },

  logout(): void {
    Cookies.remove("access_token");
    Cookies.remove("refresh_token");
  },

  isAuthenticated(): boolean {
    return !!Cookies.get("access_token");
  },
};
