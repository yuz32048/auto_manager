import { useEffect, useMemo, useState } from "react";

import {
  exportSelected,
  getExportOptions,
  listExportTargets,
  type ExportFormat,
  type ExportTargetItem,
  type SummaryTargetType
} from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { PageHeader } from "../components/PageHeader";

type ExportMode = "format" | "zip";

const FORMAT_LABELS: Record<ExportFormat, string> = {
  md: "Markdown 源码",
  pdf: "PDF 视图",
  txt: "TXT 纯文本",
  docx: "DOCX 视图",
  xlsx: "XLSX",
  csv: "CSV",
  pptx: "PPTX",
  png: "PNG",
  jpg: "JPG"
};

function targetKey(item: Pick<ExportTargetItem, "type" | "id">) {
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

function formatOptionsFromSelection(items: ExportTargetItem[]) {
  if (items.length === 0) return [] as ExportFormat[];
  const sets = items.map((item) => new Set(item.export_formats ?? []));
  const first = Array.from(sets[0]) as ExportFormat[];
  return first.filter((fmt) => sets.every((set) => set.has(fmt)));
}

function unsupportedNames(items: ExportTargetItem[], format: ExportFormat | "") {
  if (!format) return [];
  return items.filter((item) => !(item.export_formats ?? []).includes(format)).map((item) => item.title);
}

function extensionFor(format: ExportFormat) {
  return format;
}

export function ExportPage() {
  const [keyword, setKeyword] = useState("");
  const [targetType, setTargetType] = useState<SummaryTargetType>("all");
  const [items, setItems] = useState<ExportTargetItem[]>([]);
  const [selected, setSelected] = useState<Record<string, ExportTargetItem>>({});
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(0);
  const [total, setTotal] = useState(0);
  const [mode, setMode] = useState<ExportMode>("format");
  const [format, setFormat] = useState<ExportFormat | "">("");
  const [serverFormats, setServerFormats] = useState<ExportFormat[]>([]);
  const [outputName, setOutputName] = useState("导出文件");
  const [loading, setLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");

  const selectedItems = useMemo(() => Object.values(selected), [selected]);
  const localFormats = useMemo(() => formatOptionsFromSelection(selectedItems), [selectedItems]);
  const availableFormats = useMemo(() => localFormats.filter((fmt) => serverFormats.includes(fmt)), [localFormats, serverFormats]);
  const unsupported = useMemo(() => unsupportedNames(selectedItems, format), [selectedItems, format]);

  function loadTargets(nextPage = page, nextPageSize = pageSize) {
    setLoading(true);
    setError("");
    listExportTargets({ q: keyword.trim(), type: targetType, page: nextPage, pageSize: nextPageSize })
      .then((data) => {
        setItems(data.items);
        setPage(data.page);
        setPageSize(data.pageSize);
        setTotalPages(data.totalPages);
        setTotal(data.total);
      })
      .catch(() => setError("加载可导出对象失败"))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadTargets(1, pageSize);
  }, [targetType]);

  useEffect(() => {
    if (selectedItems.length === 0) {
      setServerFormats([]);
      setFormat("");
      return;
    }
    getExportOptions(selectedItems.map((item) => ({ type: item.type, id: item.id })))
      .then((data) => {
        setServerFormats(data.formats);
        if (selectedItems.length > 1) setMode("zip");
      })
      .catch(() => setServerFormats(localFormats));
  }, [selectedItems, localFormats]);

  useEffect(() => {
    if (!format || !availableFormats.includes(format)) {
      setFormat(availableFormats[0] ?? "");
    }
  }, [availableFormats, format]);

  function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    loadTargets(1, pageSize);
  }

  function toggleItem(item: ExportTargetItem) {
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

  function handleExport() {
    if (!format) {
      setError("当前选择的对象没有共同支持的导出格式");
      return;
    }
    const finalUnsupported = unsupportedNames(selectedItems, format);
    if (finalUnsupported.length > 0) {
      setError(`以下对象不支持导出为 ${FORMAT_LABELS[format]}：${finalUnsupported.join("、")}`);
      return;
    }
    const finalMode: ExportMode = selectedItems.length > 1 ? "zip" : mode;
    const safeName = outputName.trim() || "导出文件";
    setExporting(true);
    setError("");
    exportSelected({
      targets: selectedItems.map((item) => ({ type: item.type, id: item.id })),
      mode: finalMode,
      format,
      output_name: safeName
    })
      .then((blob) => downloadBlob(blob, finalMode === "zip" ? `${safeName}.zip` : `${safeName}.${extensionFor(format)}`))
      .catch((err: Error) => setError(err.message || "导出失败"))
      .finally(() => setExporting(false));
  }

  const finalModeLabel = mode === "format" ? "按指定格式导出" : "压缩导出";
  const zipRequired = mode === "zip" || selectedItems.length > 1;

  return (
    <div className="page-stack">
      <PageHeader title="导出中心" description="选择笔记或文件，按指定格式导出，或转换后打包为 zip 下载。" />

      <form className="panel search-toolbar" onSubmit={handleSearch}>
        <input
          className="search-input"
          placeholder="搜索笔记标题、文件名或内容摘要"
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

      <section className="panel">
        <div className="note-card-header">
          <h2>选择导出对象</h2>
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
          <EmptyState title="暂无可导出对象" description="请先创建笔记或上传文件。" />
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

      <section className="panel page-stack">
        <h2>导出配置</h2>
        <div className="toolbar">
          <label className="check-line">
            导出方式
            <select className="small-select" value={mode} onChange={(event) => setMode(event.target.value as ExportMode)}>
              <option value="format">按指定格式导出</option>
              <option value="zip">压缩导出</option>
            </select>
          </label>
          <label className="check-line">
            导出格式
            <select className="small-select" value={format} disabled={availableFormats.length === 0} onChange={(event) => setFormat(event.target.value as ExportFormat)}>
              {availableFormats.map((item) => (
                <option value={item} key={item}>{FORMAT_LABELS[item]}</option>
              ))}
            </select>
          </label>
        </div>
        <label className="field-label" htmlFor="export-name">导出文件名</label>
        <input id="export-name" className="text-input" value={outputName} onChange={(event) => setOutputName(event.target.value)} placeholder="请输入导出文件名" />
        {format === "md" ? <p className="placeholder-line">Markdown 格式会导出源码；DOCX、PDF、TXT 会按 Markdown 视图内容生成对应文件。</p> : null}
        {selectedItems.length > 1 ? <p className="placeholder-line">已选择多个对象，将以 zip 包下载。</p> : null}
        {selectedItems.length > 0 && availableFormats.length === 0 ? <p className="error-text">当前选择的对象没有共同支持的导出格式。</p> : null}
        {unsupported.length > 0 ? <p className="error-text">以下对象不支持导出为该格式：{unsupported.join("、")}</p> : null}
        <div className="status-strip">
          <span>导出对象数量：{selectedItems.length}</span>
          <span>导出方式：{finalModeLabel}</span>
          <span>导出格式：{format ? FORMAT_LABELS[format] : "无可用格式"}</span>
          <span>是否压缩：{zipRequired ? "是" : "否"}</span>
        </div>
        <button className="primary-button" disabled={selectedItems.length === 0 || exporting || !format || unsupported.length > 0} onClick={handleExport}>
          {exporting ? "导出中..." : "开始导出"}
        </button>
      </section>
    </div>
  );
}
