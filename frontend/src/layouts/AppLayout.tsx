import { NavLink, Outlet, useNavigate } from "react-router-dom";
import type { MouseEvent } from "react";

import { ACTIVE_EDITING_NOTE_KEY } from "../api/client";

const navItems = [
  { to: "/", label: "仪表盘", icon: "D" },
  { to: "/notes", label: "笔记", icon: "N" },
  { to: "/tags", label: "标签", icon: "#" },
  { to: "/files", label: "文件", icon: "F" },
  { to: "/search", label: "搜索", icon: "S" },
  { to: "/papers", label: "内容总结", icon: "C" },
  { to: "/export", label: "导出", icon: "E" }
];

export function AppLayout() {
  const navigate = useNavigate();

  function handleNavClick(event: MouseEvent<HTMLAnchorElement>, target: string) {
    if (target !== "/notes") return;
    const activeNoteId = localStorage.getItem(ACTIVE_EDITING_NOTE_KEY);
    if (activeNoteId) {
      event.preventDefault();
      navigate(`/notes/${activeNoteId}`);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">K</div>
          <div>
            <div className="brand-title">知识管理系统</div>
            <div className="brand-subtitle">笔记与内容总结</div>
          </div>
        </div>

        <nav className="nav-list" aria-label="主导航">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              onClick={(event) => handleNavClick(event, item.to)}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <span className="nav-icon" aria-hidden="true">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>

      <main className="main-panel">
        <Outlet />
      </main>
    </div>
  );
}
