import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "./layouts/AppLayout";
import { DashboardPage } from "./pages/DashboardPage";
import { NotesPage } from "./pages/NotesPage";
import { NoteEditorPage } from "./pages/NoteEditorPage";
import { TagsPage } from "./pages/TagsPage";
import { FilesPage } from "./pages/FilesPage";
import { FavoritesPage } from "./pages/FavoritesPage";
import { SearchPage } from "./pages/SearchPage";
import { PapersPage } from "./pages/PapersPage";
import { ExportPage } from "./pages/ExportPage";
import { BrowsePage } from "./pages/BrowsePage";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/notes" element={<NotesPage />} />
          <Route path="/notes/new" element={<NoteEditorPage mode="create" />} />
          <Route path="/notes/:id" element={<NoteEditorPage mode="edit" />} />
          <Route path="/tags" element={<TagsPage />} />
          <Route path="/files" element={<FilesPage />} />
          <Route path="/favorites" element={<FavoritesPage />} />
          <Route path="/search" element={<SearchPage />} />
          <Route path="/papers" element={<PapersPage />} />
          <Route path="/export" element={<ExportPage />} />
          <Route path="/browse/:kind/:id" element={<BrowsePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
);
