import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  listFavorites,
  toggleFavorite,
  toggleFileFavorite,
  type FavoriteItem,
  type SummaryTargetType
} from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

export function FavoritesPage() {
  const navigate = useNavigate();
  const [items, setItems] = useState<FavoriteItem[]>([]);
  const [keyword, setKeyword] = useState("");
  const [targetType, setTargetType] = useState<SummaryTargetType>("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function loadData() {
    setLoading(true);
    setError("");
    listFavorites({ q: keyword.trim(), type: targetType })
      .then((data) => setItems(data.items))
      .catch(() => setError("加载收藏内容失败"))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadData();
  }, [targetType]);

  function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    loadData();
  }

  function resetSearch() {
    setKeyword("");
    setTargetType("all");
    listFavorites({ type: "all" }).then((data) => setItems(data.items)).catch(() => setError("加载收藏内容失败"));
  }

  function openItem(item: FavoriteItem) {
    navigate(`/browse/${item.type}/${item.id}`);
  }

  function cancelFavorite(event: React.MouseEvent, item: FavoriteItem) {
    event.stopPropagation();
    const request = item.type === "note" ? toggleFavorite(item.id) : toggleFileFavorite(item.id);
    request
      .then(() => setItems((current) => current.filter((currentItem) => !(currentItem.type === item.type && currentItem.id === item.id))))
      .catch(() => setError("取消收藏失败"));
  }

  return (
    <div className="page-stack">
      <PageHeader title="收藏内容" description="集中查看已收藏的笔记和文件，点击条目进入预览页面。" />

      <form className="panel search-toolbar" onSubmit={handleSearch}>
        <input
          className="search-input"
          placeholder="搜索标题、正文、标签、文件名或文件内容"
          value={keyword}
          onChange={(event) => setKeyword(event.target.value)}
        />
        <select className="small-select" value={targetType} onChange={(event) => setTargetType(event.target.value as SummaryTargetType)}>
          <option value="all">全部</option>
          <option value="note">笔记</option>
          <option value="file">文件</option>
        </select>
        <button className="primary-button" type="submit">搜索</button>
        <button className="secondary-button" type="button" onClick={resetSearch}>重置</button>
      </form>

      {error ? <div className="panel error-text">{error}</div> : null}
      {loading ? <div className="panel">正在加载收藏内容...</div> : null}

      {!loading && items.length === 0 ? (
        <EmptyState title="暂无收藏内容" description="在笔记管理或文件管理中收藏内容后，会显示在这里。" />
      ) : (
        <section className="note-list">
          {items.map((item) => (
            <article className="note-card file-list-card" key={`${item.type}-${item.id}`} onClick={() => openItem(item)}>
              <div className="note-card-header">
                <div className="summary-card-top">
                  <span className={`type-badge ${item.type === "file" ? "file" : ""}`}>{item.type === "note" ? "笔记" : "文件"}</span>
                  <strong>{item.title}</strong>
                </div>
                <button className="secondary-button" onClick={(event) => cancelFavorite(event, item)}>取消收藏</button>
              </div>
              <p>{item.description || "暂无摘要"}</p>
              {item.type === "note" && item.tags.length > 0 ? (
                <div className="tag-row">
                  {item.tags.map((tag) => <span className="tag-chip" key={tag.id}>{tag.name}</span>)}
                </div>
              ) : null}
              {item.type === "file" ? (
                <div className="file-meta compact">
                  <span>{item.file_type}</span>
                  <span>{Math.round(item.file_size / 1024)} KB</span>
                </div>
              ) : null}
            </article>
          ))}
        </section>
      )}
    </div>
  );
}
