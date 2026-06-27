import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  createTag,
  deleteTag,
  listTagNotes,
  listTags,
  type Note,
  type Tag
} from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

export function TagsPage() {
  const navigate = useNavigate();
  const [tags, setTags] = useState<Tag[]>([]);
  const [name, setName] = useState("");
  const [color, setColor] = useState("#64748b");
  const [selectedTag, setSelectedTag] = useState<Tag | null>(null);
  const [tagNotes, setTagNotes] = useState<Note[]>([]);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(0);
  const [total, setTotal] = useState(0);
  const [loadingNotes, setLoadingNotes] = useState(false);
  const [error, setError] = useState("");

  function loadTags() {
    listTags().then(setTags).catch(() => setError("加载标签失败"));
  }

  function loadTagNotes(tag: Tag, nextPage = page, nextPageSize = pageSize) {
    setLoadingNotes(true);
    setError("");
    listTagNotes(tag.id, nextPage, nextPageSize)
      .then((data) => {
        setSelectedTag(tag);
        setTagNotes(data.items);
        setPage(data.page);
        setPageSize(data.pageSize);
        setTotalPages(data.totalPages);
        setTotal(data.total);
      })
      .catch(() => setError("加载标签关联笔记失败"))
      .finally(() => setLoadingNotes(false));
  }

  useEffect(() => {
    loadTags();
  }, []);

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    createTag({ name, color }).then(() => {
      setName("");
      setColor("#64748b");
      loadTags();
    });
  }

  function handleDelete(id: number) {
    if (!window.confirm("确定要删除这个标签吗？")) return;
    deleteTag(id).then(() => {
      if (selectedTag?.id === id) {
        setSelectedTag(null);
        setTagNotes([]);
      }
      loadTags();
    });
  }

  function openEditor(noteId: number) {
    navigate(`/browse/note/${noteId}`);
  }

  return (
    <div className="page-stack">
      <PageHeader title="标签管理" description="创建标签、查看统计，并分页浏览某个标签关联的笔记。" />
      <form className="panel inline-form" onSubmit={handleSubmit}>
        <input
          className="text-input"
          placeholder="标签名称"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <input
          className="color-input"
          type="color"
          value={color}
          onChange={(event) => setColor(event.target.value)}
        />
        <button className="primary-button" type="submit">创建标签</button>
      </form>

      {error ? <div className="panel error-text">{error}</div> : null}
      {tags.length === 0 ? (
        <EmptyState title="暂无标签" description="创建标签后，可以用它们分类笔记和论文。" />
      ) : (
        <section className="tag-grid">
          {tags.map((tag) => (
            <article className={`tag-card ${selectedTag?.id === tag.id ? "selected" : ""}`} key={tag.id}>
              <button className="tag-main-button" onClick={() => loadTagNotes(tag, 1, pageSize)}>
                <span className="tag-color" style={{ background: tag.color }} />
                <span>
                  <strong>{tag.name}</strong>
                  <small>{tag.note_count} 篇笔记</small>
                </span>
              </button>
              <button className="danger-button" onClick={() => handleDelete(tag.id)}>删除</button>
            </article>
          ))}
        </section>
      )}

      {selectedTag ? (
        <section className="panel page-stack">
          <div className="note-card-header">
            <h2>标签“{selectedTag.name}”关联的笔记</h2>
            <label className="check-line">
              每页
              <select
                className="small-select"
                value={pageSize}
                onChange={(event) => loadTagNotes(selectedTag, 1, Number(event.target.value))}
              >
                <option value={5}>5</option>
                <option value={10}>10</option>
                <option value={20}>20</option>
              </select>
              条
            </label>
          </div>
          {loadingNotes ? <div>正在加载关联笔记...</div> : null}
          {!loadingNotes && tagNotes.length === 0 ? (
            <EmptyState title="暂无关联笔记" description="该标签当前还没有绑定任何笔记。" />
          ) : null}
          {!loadingNotes && tagNotes.length > 0 ? (
            <div className="note-list">
              {tagNotes.map((note) => (
                <article className="note-card" key={note.id}>
                  <button className="link-button note-title" onClick={() => openEditor(note.id)}>{note.title}</button>
                  <p>{note.summary || note.content.slice(0, 160) || "暂无内容"}</p>
                  <small>更新时间：{new Date(note.updated_at).toLocaleString()}</small>
                </article>
              ))}
            </div>
          ) : null}
          <div className="pagination">
            <button
              className="secondary-button"
              disabled={page <= 1}
              onClick={() => loadTagNotes(selectedTag, page - 1, pageSize)}
            >
              上一页
            </button>
            <span>第 {page} / {Math.max(totalPages, 1)} 页，共 {total} 条</span>
            <button
              className="secondary-button"
              disabled={page >= totalPages}
              onClick={() => loadTagNotes(selectedTag, page + 1, pageSize)}
            >
              下一页
            </button>
          </div>
        </section>
      ) : null}
    </div>
  );
}
