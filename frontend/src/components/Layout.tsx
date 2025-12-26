import { ReactNode, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchCurrentUser, logout, User } from "../api/client";
import { Button } from "./ui";

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  const location = useLocation();
  const navigate = useNavigate();

  const { data: user, isLoading } = useQuery<User>({
    queryKey: ["currentUser"],
    queryFn: fetchCurrentUser,
    retry: false,
  });

  console.log(user)

  const handleLogout = async () => {
    try {
      await logout();
      navigate("/login");
    } catch (error) {
      console.error("Logout error:", error);
      navigate("/login");
    }
  };

  const isAdmin = user?.is_admin || user?.is_superuser || user?.role === "admin" || user?.role === "Администратор";
  
  const navItems = [
    { to: "/", label: "Главная" },
    ...(isAdmin ? [{ to: "/admin", label: "Админка" }] : []),
  ];

  return (
    <div className="app-root">
      <aside className="sidebar">
        <div className="logo">Subscription&nbsp;Service</div>
        <nav className="nav">
          {navItems.map((item) => (
            <Link
              key={item.to}
              to={item.to}
              className={
                location.pathname === item.to ? "nav-link active" : "nav-link"
              }
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </aside>
      <main className="content">
        <header className="topbar">
          <span className="app-title">Панель управления подписками</span>
          {!isLoading && (
            <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
              {user ? (
                <>
                  <span className="muted" style={{ fontSize: "14px" }}>
                    {user.username} ({user.balance} ₽)
                  </span>
                  <Button onClick={handleLogout} style={{ padding: "6px 12px", fontSize: "14px" }}>
                    Выход
                  </Button>
                </>
              ) : (
                <Link to="/login">
                  <Button style={{ padding: "6px 12px", fontSize: "14px" }}>
                    Вход
                  </Button>
                </Link>
              )}
            </div>
          )}
        </header>
        <section className="page">{children}</section>
      </main>
    </div>
  );
}


