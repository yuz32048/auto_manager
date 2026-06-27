import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { deleteFile, listFiles, toggleFileFavorite, uploadFile, type UploadedFile } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

export function FilesPage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [allFiles, setAllFiles] = useState<UploadedFile[]>([]);
  const [keyword, setKeyword] = useState("");
  const [selected, setSelected] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  function filterFiles(source: UploadedFile[], value: string) {
    const text = value.trim().toLowerCase();
    if (!text) return source;
    return source.filter((file) => {
      const content = [file.original_name, file.file_type, file.parsed_text ?? "", file.analysis_result ?? ""].join("\n").toLowerCase();
      return content.includes(text);
    });
  }

  function loadFiles() {
    listFiles()
      .then((data) => {
        setAllFiles(data);
        setFiles(filterFiles(data, keyword));
      })
      .catch(() => setError("加载文件失败"));
  }

  useEffect(() => {
    loadFiles();
  }, []);

  function handleUpload(event: React.FormEvent) {
    event.preventDefault();
    if (!selected) return;
    setUploading(true);
    setError("");
    uploadFile(selected)
      .then(() => {
        setSelected(null);
        loadFiles();
      })
      .catch(() => setError("上传文件失败"))
      .finally(() => setUploading(false));
  }

  function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    setFiles(filterFiles(allFiles, keyword));
  }

  function resetSearch() {
    setKeyword("");
    setFiles(allFiles);
  }

  function handleFavorite(event: React.MouseEvent, fileId: number) {
    event.stopPropagation();
    toggleFileFavorite(fileId)
      .then((updated) => {
        setAllFiles((current) => current.map((file) => (file.id === updated.id ? updated : file)));
        setFiles((current) => current.map((file) => (file.id === updated.id ? updated : file)));
      })
      .catch(() => setError("更新收藏状态失败"));
  }

  function handleDelete(event: React.MouseEvent, fileId: number) {
    event.stopPropagation();
    if (!window.confirm("确定要删除该文件吗？删除后不可恢复。")) return;
    deleteFile(fileId)
      .then(() => {
        setAllFiles((current) => {
          const next = current.filter((file) => file.id !== fileId);
          setFiles(filterFiles(next, keyword));
          return next;
        });
      })
      .catch(() => setError("删除文件失败"));
  }

  return (
    <div className="page-stack">
      <PageHeader title="文件管理" description="上传并管理 PDF、Word、Excel、文本、图片等文件，点击文件条目进入预览页面。" />
      <form className="panel search-toolbar" onSubmit={handleSearch}>
        <input
          className="search-input"
          placeholder="搜索文件名、类型或解析内容"
          value={keyword}
          onChange={(event) => setKeyword(event.target.value)}
        />
        <button className="primary-button" type="submit">搜索</button>
        <button className="secondary-button" type="button" onClick={resetSearch}>重置</button>
      </form>
      <form className="panel inline-form" onSubmit={handleUpload}>
        <input className="file-input" type="file" onChange={(event) => setSelected(event.target.files?.[0] ?? null)} />
        <button className="primary-button" type="submit" disabled={!selected || uploading}>
          {uploading ? "上传中..." : "上传文件"}
        </button>
      </form>

      {error ? <div className="panel error-text">{error}</div> : null}
      {files.length === 0 ? (
        <EmptyState title="暂无文件" description={allFiles.length === 0 ? "上传文件后，可以在这里点击文件进行在线浏览。" : "没有找到符合条件的文件。"} />
      ) : (
        <section className="note-list">
          {files.map((file) => (
            <article className="note-card file-list-card" key={file.id} onClick={() => navigate(`/browse/file/${file.id}`)}>
              <div className="note-card-header">
                <strong>{file.original_name}</strong>
                <div className="card-actions">
                  <button className="secondary-button" onClick={(event) => handleFavorite(event, file.id)}>
                    {file.is_favorite ? "已收藏" : "收藏"}
                  </button>
                  <button className="danger-button" onClick={(event) => handleDelete(event, file.id)}>删除</button>
                </div>
              </div>
              <p>类型：{file.file_type}</p>
              <div className="file-meta compact">
                <span>{Math.round(file.file_size / 1024)} KB</span>
                <span>上传时间：{new Date(file.created_at).toLocaleString()}</span>
              </div>
            </article>
          ))}
        </section>
      )}
    </div>
  );
}
