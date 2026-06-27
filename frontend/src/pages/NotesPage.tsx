import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import {
  ACTIVE_EDITING_NOTE_KEY,
  deleteNote,
  listNotes,
  listTags,
  searchNotes,
  toggleFavorite,
  type Note,
  type Tag
} from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

export function NotesPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [notes, setNotes] = useState<Note[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [selectedTag, setSelectedTag] = useState<number | undefined>();
  const [favoriteOnly, setFavoriteOnly] = useState(searchParams.get("favorite") === "true");
  const [keyword, setKeyword] = useState(searchParams.get("q") ?? "");
  const [expandedAnalysis, setExpandedAnalysis] = useState<Record<number, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  function loadData() {
    setLoading(true);
    setError("");
    const noteRequest = keyword.trim()
      ? searchNotes(keyword.trim())
      : listNotes({ tagId: selectedTag, favorite: favoriteOnly ? true : undefined });
    Promise.all([noteRequest, listTags()])
      .then(([noteData, tagData]) => {
        let filtered = noteData;
        if (keyword.trim() && selectedTag) {
          filtered = filtered.filter((note) => note.tags.some((tag) => tag.id === selectedTag));
        }
        if (keyword.trim() && favoriteOnly) {
          filtered = filtered.filter((note) => note.is_favorite);
        }
        setNotes(filtered);
        setTags(tagData);
      })
      .catch((err: Error) => setError(err.message || "加载笔记失败"))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadData();
  }, [selectedTag, favoriteOnly]);

  useEffect(() => {
    setFavoriteOnly(searchParams.get("favorite") === "true");
    setKeyword(searchParams.get("q") ?? "");
  }, [searchParams]);

  function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    const next = new URLSearchParams();
    if (keyword.trim()) next.set("q", keyword.trim());
    if (favoriteOnly) next.set("favorite", "true");
    setSearchParams(next);
    loadData();
  }

  function openEditor(id: number) {
    localStorage.setItem(ACTIVE_EDITING_NOTE_KEY, String(id));
    navigate(`/notes/${id}`);
  }

  function handleDelete(id: number) {
    if (!window.confirm("确定要删除这篇笔记吗？")) return;
    deleteNote(id).then(loadData);
  }

  function handleFavorite(id: number) {
    toggleFavorite(id).then(loadData);
  }

  return (
    <div className="page-stack">
      <PageHeader
        title="笔记管理"
        description="创建、编辑、删除和搜索 Markdown 笔记，并支持标签筛选。"
        actions={<Link className="primary-button" to="/notes/new">新建笔记</Link>}
      />

      <form className="toolbar panel search-toolbar" onSubmit={handleSearch}>
        <input
          className="search-input"
          placeholder="搜索标题、正文或标签"
          value={keyword}
          onChange={(event) => setKeyword(event.target.value)}
        />
        <button className="primary-button" type="submit">搜索</button>
        <button className="secondary-button" type="button" onClick={() => { setKeyword(""); setSelectedTag(undefined); setFavoriteOnly(false); setSearchParams({}); }}>
          重置
        </button>
      </form>

      <section className="toolbar panel">
        <select
          className="text-input"
          value={selectedTag ?? ""}
          onChange={(event) => setSelectedTag(event.target.value ? Number(event.target.value) : undefined)}
        >
          <option value="">全部标签</option>
          {tags.map((tag) => (
            <option key={tag.id} value={tag.id}>{tag.name}</option>
          ))}
        </select>
        <label className="check-line">
          <input
            type="checkbox"
            checked={favoriteOnly}
            onChange={(event) => {
              const checked = event.target.checked;
              setFavoriteOnly(checked);
              const next = new URLSearchParams(searchParams);
              if (checked) next.set("favorite", "true");
              else next.delete("favorite");
              setSearchParams(next);
            }}
          />
          仅看收藏
        </label>
      </section>

      {error ? <div className="panel error-text">{error}</div> : null}
      {loading ? <div className="panel">正在加载笔记...</div> : null}
      {!loading && notes.length === 0 ? (
        <EmptyState title="暂无笔记" description="没有找到符合条件的笔记。" />
      ) : null}
      {!loading && notes.length > 0 ? (
        <section className="note-list">
          {notes.map((note) => (
            <article className="note-card" key={note.id}>
              <div className="note-card-header">
                <button className="link-button note-title" onClick={() => openEditor(note.id)}>{note.title}</button>
                <button className="ghost-button" onClick={() => handleFavorite(note.id)}>
                  {note.is_favorite ? "已收藏" : "收藏"}
                </button>
              </div>
              <p>{note.summary || note.content.slice(0, 180) || "暂无内容"}</p>
              <div className="tag-row">
                {note.tags.map((tag) => (
                  <span className="tag-chip" style={{ borderColor: tag.color }} key={tag.id}>{tag.name}</span>
                ))}
              </div>

              {expandedAnalysis[note.id] && note.analysis_result ? (
                <pre className="markdown-output">{note.analysis_result}</pre>
              ) : null}
              <div className="card-actions">
                <button className="secondary-button" onClick={() => openEditor(note.id)}>编辑</button>
                <Link className="secondary-button" to={`/browse/note/${note.id}`}>浏览</Link>
                <button className="danger-button" onClick={() => handleDelete(note.id)}>删除</button>
              </div>
            </article>
          ))}
        </section>
      ) : null}
    </div>
  );
}
