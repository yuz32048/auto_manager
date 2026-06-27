import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { ACTIVE_EDITING_NOTE_KEY, searchAll, type CombinedSearchResponse } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

export function SearchPage() {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<CombinedSearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    searchAll(query)
      .then(setResults)
      .catch(() => setError("搜索失败，请稍后重试"))
      .finally(() => setLoading(false));
  }

  function openNote(id: number) {
    localStorage.setItem(ACTIVE_EDITING_NOTE_KEY, String(id));
    navigate(`/notes/${id}`);
  }

  const empty = results && results.notes.length === 0 && results.files.length === 0;

  return (
    <div className="page-stack">
      <PageHeader title="综合搜索" description="同时搜索笔记标题、正文、标签，以及已上传文件的名称和解析文本。" />
      <form className="panel inline-form search-toolbar" onSubmit={handleSearch}>
        <input
          className="search-input"
          placeholder="搜索笔记、标签、文件名或文件内容"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <button className="primary-button" type="submit">搜索</button>
      </form>
      {loading ? <div className="panel">正在搜索...</div> : null}
      {error ? <div className="panel error-text">{error}</div> : null}
      {empty ? <EmptyState title="暂无搜索结果" description="请尝试更换关键词。" /> : null}

      {results && results.notes.length > 0 ? (
        <section className="note-list">
          <h2>笔记结果</h2>
          {results.notes.map((item) => (
            <article className="note-card" key={`note-${item.id}`}>
              <div className="note-card-header">
                <span className="type-badge">笔记</span>
                <button className="link-button note-title" onClick={() => openNote(item.id)}>{item.title}</button>
              </div>
              <p>{item.snippet || "暂无摘要"}</p>
              <div className="tag-row">
                {item.tags.map((tag) => (
                  <span className="tag-chip" style={{ borderColor: tag.color }} key={tag.id}>{tag.name}</span>
                ))}
              </div>
            </article>
          ))}
        </section>
      ) : null}

      {results && results.files.length > 0 ? (
        <section className="note-list">
          <h2>文件结果</h2>
          {results.files.map((item) => (
            <article className="note-card" key={`file-${item.id}`}>
              <div className="note-card-header">
                <span className="type-badge file">文件</span>
                <Link className="note-title" to={`/browse/file/${item.id}`}>{item.title}</Link>
              </div>
              <p>{item.snippet || "暂无可搜索文本"}</p>
              <small>{item.file_type} · {Math.round(item.file_size / 1024)} KB</small>
            </article>
          ))}
        </section>
      ) : null}
    </div>
  );
}
