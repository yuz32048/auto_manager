import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  exportSummaryResult,
  generateContentSummary,
  listSummaryTargets,
  type SummaryTargetItem,
  type SummaryTargetType
} from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { MarkdownView } from "../components/MarkdownView";
import { PageHeader } from "../components/PageHeader";

function targetKey(item: Pick<SummaryTargetItem, "type" | "id">) {
  return `${item.type}-${item.id}`;
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function PapersPage() {
  const navigate = useNavigate();
  const [keyword, setKeyword] = useState("");
  const [targetType, setTargetType] = useState<SummaryTargetType>("all");
  const [items, setItems] = useState<SummaryTargetItem[]>([]);
  const [selected, setSelected] = useState<Record<string, SummaryTargetItem>>({});
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(0);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [summary, setSummary] = useState("");
  const [summaryTitle, setSummaryTitle] = useState("内容分析结果");

  const selectedItems = useMemo(() => Object.values(selected), [selected]);

  function loadTargets(nextPage = page, nextPageSize = pageSize) {
    setLoading(true);
    setError("");
    listSummaryTargets({ q: keyword.trim(), type: targetType, page: nextPage, pageSize: nextPageSize })
      .then((data) => {
        setItems(data.items);
        setPage(data.page);
        setPageSize(data.pageSize);
        setTotalPages(data.totalPages);
        setTotal(data.total);
      })
      .catch(() => setError("加载可总结对象失败"))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadTargets(1, pageSize);
  }, [targetType]);

  function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    loadTargets(1, pageSize);
  }

  function toggleItem(item: SummaryTargetItem) {
    setSelected((current) => {
      const key = targetKey(item);
      if (current[key]) {
        const next = { ...current };
        delete next[key];
        return next;
      }
      return { ...current, [key]: item };
    });
  }

  function handleGenerate() {
    setGenerating(true);
    setError("");
    setMessage("");
    generateContentSummary(selectedItems.map((item) => ({ type: item.type, id: item.id })))
      .then((response) => {
        setSummary(response.result);
        const title = selectedItems.length > 1 ? "多内容对比分析结果" : `${selectedItems[0]?.title ?? "内容"}-分析结果`;
        setSummaryTitle(title);
      })
      .catch(() => setError("生成内容总结失败"))
      .finally(() => setGenerating(false));
  }

  function handleExport(saveToLibrary: boolean) {
    setExporting(true);
    setError("");
    setMessage("");
    exportSummaryResult({
      result: summary,
      title: summaryTitle.trim() || "内容分析结果",
      save_to_library: saveToLibrary
    })
      .then((response) => {
        if (response instanceof Blob) {
          downloadBlob(response, `${summaryTitle.trim() || "内容分析结果"}.docx`);
          setMessage("分析结果已导出为 DOCX。");
        } else {
          setMessage("分析结果已保存到文件库。");
          navigate(`/browse/file/${response.file_id}`);
        }
      })
      .catch(() => setError("处理分析结果失败"))
      .finally(() => setExporting(false));
  }

  return (
    <div className="page-stack">
      <PageHeader title="内容总结" description="搜索并选择一个或多个笔记、文件，生成中文结构化总结。" />

      <form className="panel search-toolbar" onSubmit={handleSearch}>
        <input
          className="search-input"
          placeholder="搜索标题、文件名、正文或解析文本"
          value={keyword}
          onChange={(event) => setKeyword(event.target.value)}
        />
        <select className="small-select" value={targetType} onChange={(event) => setTargetType(event.target.value as SummaryTargetType)}>
          <option value="all">全部</option>
          <option value="note">笔记</option>
          <option value="file">文件</option>
        </select>
        <button className="primary-button" type="submit">搜索</button>
      </form>

      {error ? <div className="panel error-text">{error}</div> : null}
      {message ? <div className="panel success-text">{message}</div> : null}

      <section className="panel">
        <div className="note-card-header">
          <h2>选择总结对象</h2>
          <label className="check-line">
            每页
            <select className="small-select" value={pageSize} onChange={(event) => loadTargets(1, Number(event.target.value))}>
              <option value={5}>5</option>
              <option value={10}>10</option>
              <option value={20}>20</option>
            </select>
            条
          </label>
        </div>
        {loading ? <div>正在加载...</div> : null}
        {!loading && items.length === 0 ? (
          <EmptyState title="暂无可选对象" description="请创建笔记或上传文件后再生成内容总结。" />
        ) : (
          <div className="summary-card-list">
            {items.map((item) => {
              const key = targetKey(item);
              return (
                <label className={`summary-card ${selected[key] ? "selected" : ""}`} key={key}>
                  <span className="summary-card-top">
                    <input type="checkbox" checked={Boolean(selected[key])} onChange={() => toggleItem(item)} />
                    <span className={`type-badge ${item.type === "file" ? "file" : ""}`}>{item.type === "note" ? "笔记" : "文件"}</span>
                  </span>
                  <strong>{item.title}</strong>
                  <span className="summary-card-desc">{item.description || "暂无摘要"}</span>
                </label>
              );
            })}
          </div>
        )}
        <div className="pagination">
          <button className="secondary-button" disabled={page <= 1} onClick={() => loadTargets(page - 1, pageSize)}>上一页</button>
          <span>第 {page} / {Math.max(totalPages, 1)} 页，共 {total} 条</span>
          <button className="secondary-button" disabled={page >= totalPages} onClick={() => loadTargets(page + 1, pageSize)}>下一页</button>
        </div>
      </section>

      <section className="panel">
        <div className="note-card-header">
          <h2>已选择 {selectedItems.length} 个对象</h2>
          <button className="primary-button" disabled={selectedItems.length === 0 || generating} onClick={handleGenerate}>
            {generating ? "生成中..." : "生成内容总结"}
          </button>
        </div>
        {selectedItems.length > 0 ? (
          <div className="tag-row">
            {selectedItems.map((item) => (
              <span className="tag-chip" key={targetKey(item)}>{item.type === "note" ? "笔记" : "文件"}：{item.title}</span>
            ))}
          </div>
        ) : null}
        {summary ? (
          <div className="page-stack">
            <MarkdownView className="analysis-document" content={summary} />
            <div className="analysis-export-box">
              <label className="field-label" htmlFor="summary-title">保存/导出文件名</label>
              <input
                id="summary-title"
                className="text-input"
                value={summaryTitle}
                onChange={(event) => setSummaryTitle(event.target.value)}
                placeholder="请输入文件名"
              />
              <div className="card-actions export-actions">
                <button className="secondary-button" disabled={exporting} onClick={() => handleExport(false)}>
                  {exporting ? "处理中..." : "导出为 DOCX"}
                </button>
                <button className="secondary-button" disabled={exporting} onClick={() => handleExport(true)}>
                  保存到文件库
                </button>
              </div>
            </div>
          </div>
        ) : null}
      </section>
    </div>
  );
}
