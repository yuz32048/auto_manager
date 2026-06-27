import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  ACTIVE_EDITING_NOTE_KEY,
  exportSummaryResult,
  fileDownloadUrl,
  getFile,
  getFilePreviewContent,
  getNote,
  getOnlyOfficeConfig,
  type FilePreviewContent,
  type Note,
  type OnlyOfficeConfigResponse,
  type UploadedFile
} from "../api/client";
import { OnlyOfficeViewer } from "../components/OnlyOfficeViewer";
import { PageHeader } from "../components/PageHeader";
import { MarkdownView } from "../components/MarkdownView";

function resolvePreviewUrl(path: string) {
  if (path.startsWith("http")) return path;
  return path;
}

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function BrowsePage() {
  const navigate = useNavigate();
  const params = useParams();
  const kind = params.kind;
  const id = params.id ? Number(params.id) : undefined;
  const [note, setNote] = useState<Note | null>(null);
  const [file, setFile] = useState<UploadedFile | null>(null);
  const [preview, setPreview] = useState<FilePreviewContent | null>(null);
  const [onlyOfficeConfig, setOnlyOfficeConfig] = useState<OnlyOfficeConfigResponse | null>(null);
  const [showFallbackPreview, setShowFallbackPreview] = useState(false);
  const [showAnalysis, setShowAnalysis] = useState(false);
  const [analysisTitle, setAnalysisTitle] = useState("内容分析结果");
  const [exportingAnalysis, setExportingAnalysis] = useState(false);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) {
      setError("缺少浏览对象 ID");
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    setMessage("");
    setNote(null);
    setFile(null);
    setPreview(null);
    setOnlyOfficeConfig(null);
    setShowFallbackPreview(false);
    setShowAnalysis(false);
    if (kind === "note") {
      getNote(id)
        .then((data) => {
          setNote(data);
          setAnalysisTitle(`${data.title}-分析结果`);
        })
        .catch(() => setError("加载笔记失败"))
        .finally(() => setLoading(false));
      return;
    }
    if (kind === "file") {
      getFile(id)
        .then((item) => {
          setFile(item);
          setAnalysisTitle(`${item.original_name}-分析结果`);
          return getFilePreviewContent(item.id);
        })
        .then((data) => {
          setPreview(data);
          if (data.kind === "onlyoffice") {
            return getOnlyOfficeConfig(id).then(setOnlyOfficeConfig);
          }
          return undefined;
        })
        .catch(() => setError("加载文件预览失败，请下载后查看。"))
        .finally(() => setLoading(false));
      return;
    }
    setError("不支持的浏览类型");
    setLoading(false);
  }, [kind, id]);

  function goBack() {
    if (window.history.length > 1) {
      navigate(-1);
      return;
    }
    navigate(kind === "file" ? "/files" : "/notes");
  }

  function editNote(noteId: number) {
    localStorage.setItem(ACTIVE_EDITING_NOTE_KEY, String(noteId));
    navigate(`/notes/${noteId}`);
  }

  function analysisResult() {
    return note?.analysis_result || file?.analysis_result || "";
  }

  function exportAnalysis(saveToLibrary: boolean) {
    const result = analysisResult();
    if (!result) {
      setError("当前没有可导出的分析结果");
      return;
    }
    setExportingAnalysis(true);
    setError("");
    setMessage("");
    exportSummaryResult({
      result,
      title: analysisTitle.trim() || "内容分析结果",
      save_to_library: saveToLibrary
    })
      .then((response) => {
        if (response instanceof Blob) {
          downloadBlob(response, `${analysisTitle.trim() || "内容分析结果"}.docx`);
          setMessage("分析结果已导出为 DOCX。");
        } else {
          setMessage("分析结果已保存到文件库。");
          navigate(`/browse/file/${response.file_id}`);
        }
      })
      .catch(() => setError("处理分析结果失败"))
      .finally(() => setExportingAnalysis(false));
  }

  function renderAnalysisPanel() {
    const result = analysisResult();
    return (
      <section className="panel page-stack">
        <div className="note-card-header">
          <button className="secondary-button" onClick={() => setShowAnalysis((value) => !value)}>
            {showAnalysis ? "收起分析结果" : "查看分析结果"}
          </button>
        </div>
        {showAnalysis ? (
          result ? (
            <>
              <MarkdownView className="analysis-document" content={result} />
              <div className="analysis-export-box">
                <label className="field-label" htmlFor="analysis-title">保存/导出文件名</label>
                <input
                  id="analysis-title"
                  className="text-input"
                  value={analysisTitle}
                  onChange={(event) => setAnalysisTitle(event.target.value)}
                  placeholder="请输入文件名"
                />
                <div className="card-actions export-actions">
                  <button className="secondary-button" disabled={exportingAnalysis} onClick={() => exportAnalysis(false)}>
                    {exportingAnalysis ? "处理中..." : "导出为 DOCX"}
                  </button>
                  <button className="secondary-button" disabled={exportingAnalysis} onClick={() => exportAnalysis(true)}>
                    保存到文件库
                  </button>
                </div>
              </div>
            </>
          ) : (
            <p>未分析</p>
          )
        ) : null}
      </section>
    );
  }

  if (loading) return <div className="panel">正在加载内容...</div>;
  if (error && !note && !file) return <div className="panel error-text">{error}</div>;

  if (kind === "note" && note) {
    return (
      <div className="page-stack">
        <PageHeader
          title={note.title}
          description={`更新时间：${new Date(note.updated_at).toLocaleString()}`}
          actions={
            <div className="card-actions">
              <button className="secondary-button" onClick={goBack}>返回上一个页面</button>
              <button className="primary-button" onClick={() => editNote(note.id)}>编辑此笔记</button>
            </div>
          }
        />
        {message ? <div className="panel success-text">{message}</div> : null}
        {error ? <div className="panel error-text">{error}</div> : null}
        <div className="tag-row">
          {note.tags.map((tag) => (
            <span className="tag-chip" style={{ borderColor: tag.color }} key={tag.id}>{tag.name}</span>
          ))}
        </div>
        {renderAnalysisPanel()}
        <MarkdownView className="panel markdown-preview" content={note.content} />
      </div>
    );
  }

  if (kind === "file" && file) {
    return (
      <div className="page-stack">
        <PageHeader
          title={file.original_name}
          description={`上传时间：${new Date(file.created_at).toLocaleString()}`}
          actions={
            <div className="card-actions">
              <button className="secondary-button" onClick={goBack}>返回上一个页面</button>
              <a className="primary-button" href={fileDownloadUrl(file.id)}>下载文件</a>
            </div>
          }
        />
        {message ? <div className="panel success-text">{message}</div> : null}
        {error ? <div className="panel error-text">{error}</div> : null}
        <section className="panel file-meta">
          <span>文件类型：{file.file_type}</span>
          <span>文件大小：{Math.round(file.file_size / 1024)} KB</span>
        </section>

        {renderAnalysisPanel()}

        {preview?.kind === "onlyoffice" && onlyOfficeConfig ? (
          <>
            <OnlyOfficeViewer config={onlyOfficeConfig} />
            <section className="panel">
              <p className="placeholder-line">{preview.message || "如果 ONLYOFFICE 预览失败，可以使用 PDF 兜底预览。"}</p>
              {preview.fallback_preview_url ? (
                <button className="secondary-button" onClick={() => setShowFallbackPreview((value) => !value)}>
                  {showFallbackPreview ? "收起 PDF 兜底预览" : "使用 PDF 兜底预览"}
                </button>
              ) : null}
            </section>
            {showFallbackPreview && preview.fallback_preview_url ? (
              <iframe className="file-frame" src={resolvePreviewUrl(preview.fallback_preview_url)} title={`${file.original_name} PDF 兜底预览`} />
            ) : null}
          </>
        ) : null}
        {preview?.kind === "pdf" ? <iframe className="file-frame" src={resolvePreviewUrl(preview.preview_url)} title={file.original_name} /> : null}
        {preview?.kind === "image" ? <img className="image-preview" src={resolvePreviewUrl(preview.preview_url)} alt={file.original_name} /> : null}
        {preview?.kind === "text" ? (
          <section className="panel">
            <h2>文本预览</h2>
            <pre className="markdown-output">{preview.text_content}</pre>
          </section>
        ) : null}
        {preview?.kind === "markdown" ? <MarkdownView className="panel markdown-preview" content={preview.text_content} /> : null}
        {preview?.kind === "html" ? <section className="panel document-preview" dangerouslySetInnerHTML={{ __html: preview.html_content }} /> : null}
        {preview?.kind === "table" ? (
          <section className="panel">
            {preview.truncated ? <p className="placeholder-line">仅展示前 100 行。</p> : null}
            {preview.sheets.map((sheet) => (
              <div className="table-preview" key={sheet.name}>
                <h2>{sheet.name}</h2>
                <div className="table-scroll">
                  <table>
                    <tbody>
                      {sheet.rows.map((row, rowIndex) => (
                        <tr key={rowIndex}>
                          {row.map((cell, cellIndex) => <td key={cellIndex}>{cell}</td>)}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ))}
          </section>
        ) : null}
        {preview?.kind === "unsupported" ? (
          <section className="panel">
            <p>{preview.message || "当前格式暂不支持在线预览。"}</p>
            <a className="secondary-button" href={fileDownloadUrl(file.id)}>下载文件</a>
          </section>
        ) : null}
      </div>
    );
  }

  return <div className="panel error-text">没有找到可浏览的内容。</div>;
}
