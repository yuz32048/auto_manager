import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  ACTIVE_EDITING_NOTE_KEY,
  createNote,
  getNote,
  listFiles,
  listTags,
  updateNote,
  uploadFile,
  type Note,
  type NotePayload,
  type Tag,
  type UploadedFile
} from "../api/client";
import { MarkdownView } from "../components/MarkdownView";
import { PageHeader } from "../components/PageHeader";

type NoteEditorPageProps = {
  mode: "create" | "edit";
};

type Snapshot = {
  title: string;
  content: string;
  tagIds: number[];
};

type LeaveAction = "back" | "preview" | "navigate";

const defaultMarkdown = `# 阅读笔记

在这里编写 Markdown 内容。
- 关键点 1
- 关键点 2
`;

function normalizeIds(ids: number[]) {
  return [...ids].sort((a, b) => a - b).join(",");
}

function isImageFile(file: UploadedFile) {
  const name = file.original_name.toLowerCase();
  return file.file_type.startsWith("image/") || /\.(png|jpe?g|gif|webp|bmp)$/i.test(name);
}

export function NoteEditorPage({ mode }: NoteEditorPageProps) {
  const navigate = useNavigate();
  const params = useParams();
  const noteId = params.id ? Number(params.id) : undefined;
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const imageInputRef = useRef<HTMLInputElement | null>(null);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState(defaultMarkdown);
  const [tags, setTags] = useState<Tag[]>([]);
  const [tagIds, setTagIds] = useState<number[]>([]);
  const [original, setOriginal] = useState<Snapshot>({ title: "", content: defaultMarkdown, tagIds: [] });
  const [saving, setSaving] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dialogOpen, setDialogOpen] = useState(false);
  const [pendingPath, setPendingPath] = useState<string | null>(null);
  const [leaveAction, setLeaveAction] = useState<LeaveAction>("back");
  const [libraryOpen, setLibraryOpen] = useState(false);
  const [libraryLoading, setLibraryLoading] = useState(false);
  const [libraryKeyword, setLibraryKeyword] = useState("");
  const [libraryImages, setLibraryImages] = useState<UploadedFile[]>([]);

  const isDirty =
    title !== original.title ||
    content !== original.content ||
    normalizeIds(tagIds) !== normalizeIds(original.tagIds);

  const filteredLibraryImages = useMemo(() => {
    const keyword = libraryKeyword.trim().toLowerCase();
    if (!keyword) return libraryImages;
    return libraryImages.filter((file) => file.original_name.toLowerCase().includes(keyword));
  }, [libraryImages, libraryKeyword]);

  useEffect(() => {
    listTags().then(setTags).catch(() => setError("加载标签失败"));
  }, []);

  useEffect(() => {
    if (mode === "edit" && noteId) {
      setLoading(true);
      localStorage.setItem(ACTIVE_EDITING_NOTE_KEY, String(noteId));
      getNote(noteId)
        .then((note) => {
          const loadedTagIds = note.tags.map((tag) => tag.id);
          setTitle(note.title);
          setContent(note.content);
          setTagIds(loadedTagIds);
          setOriginal({ title: note.title, content: note.content, tagIds: loadedTagIds });
        })
        .catch(() => setError("加载笔记失败"))
        .finally(() => setLoading(false));
    }
    if (mode === "create") {
      setTitle("");
      setContent(defaultMarkdown);
      setTagIds([]);
      setOriginal({ title: "", content: defaultMarkdown, tagIds: [] });
    }
  }, [mode, noteId]);

  useEffect(() => {
    function handleBeforeUnload(event: BeforeUnloadEvent) {
      if (!isDirty) return;
      event.preventDefault();
      event.returnValue = "";
    }
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [isDirty]);

  useEffect(() => {
    function handleDocumentClick(event: MouseEvent) {
      if (!isDirty || dialogOpen) return;
      const target = event.target as HTMLElement | null;
      const anchor = target?.closest("a[href]") as HTMLAnchorElement | null;
      if (!anchor) return;
      const url = new URL(anchor.href);
      if (url.origin !== window.location.origin || url.pathname === window.location.pathname) return;
      event.preventDefault();
      setPendingPath(`${url.pathname}${url.search}${url.hash}`);
      setLeaveAction("navigate");
      setDialogOpen(true);
    }
    document.addEventListener("click", handleDocumentClick, true);
    return () => document.removeEventListener("click", handleDocumentClick, true);
  }, [isDirty, dialogOpen]);

  function toggleTag(id: number) {
    setTagIds((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
  }

  function buildPayload(): NotePayload {
    return { title, content, tag_ids: tagIds };
  }

  function saveNote() {
    setSaving(true);
    setError("");
    const request = mode === "edit" && noteId ? updateNote(noteId, buildPayload()) : createNote(buildPayload());
    return request
      .then((note) => {
        const savedTagIds = note.tags.map((tag) => tag.id);
        setOriginal({ title: note.title, content: note.content, tagIds: savedTagIds });
        localStorage.setItem(ACTIVE_EDITING_NOTE_KEY, String(note.id));
        if (mode === "create") navigate(`/notes/${note.id}`, { replace: true });
        return note;
      })
      .catch((err: Error) => {
        setError(err.message || "保存笔记失败");
        throw err;
      })
      .finally(() => setSaving(false));
  }

  function insertMarkdown(snippet: string) {
    const textarea = textareaRef.current;
    if (!textarea) {
      setContent((value) => `${value}\n${snippet}`);
      return;
    }
    const start = textarea.selectionStart;
    const end = textarea.selectionEnd;
    setContent((value) => `${value.slice(0, start)}${snippet}${value.slice(end)}`);
    requestAnimationFrame(() => {
      textarea.focus();
      textarea.selectionStart = start + snippet.length;
      textarea.selectionEnd = start + snippet.length;
    });
  }

  function insertImageMarkdown(file: UploadedFile) {
    insertMarkdown(`\n![${file.original_name}](/api/files/${file.id}/preview)\n`);
  }

  function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    saveNote();
  }

  function requestLeave(path: string, action: LeaveAction) {
    if (isDirty) {
      setPendingPath(path);
      setLeaveAction(action);
      setDialogOpen(true);
      return;
    }
    if (action === "back") localStorage.removeItem(ACTIVE_EDITING_NOTE_KEY);
    navigate(path);
  }

  function handlePreviewClick() {
    if (noteId) {
      requestLeave(`/browse/note/${noteId}`, "preview");
      return;
    }
    saveNote().then((note) => navigate(`/browse/note/${note.id}`));
  }

  function leaveWithoutSaving() {
    if (leaveAction === "back") localStorage.removeItem(ACTIVE_EDITING_NOTE_KEY);
    setDialogOpen(false);
    navigate(pendingPath || "/notes");
  }

  function saveAndLeave() {
    saveNote().then((note) => {
      if (leaveAction === "back") localStorage.removeItem(ACTIVE_EDITING_NOTE_KEY);
      setDialogOpen(false);
      navigate(pendingPath || (leaveAction === "preview" ? `/browse/note/${note.id}` : "/notes"));
    });
  }

  async function ensureSavedNote(): Promise<Note> {
    if (mode === "edit" && noteId) {
      if (isDirty) return saveNote();
      return getNote(noteId);
    }
    return saveNote();
  }

  function handleImageUpload(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("请选择图片文件");
      return;
    }
    setUploadingImage(true);
    setError("");
    ensureSavedNote()
      .then((note) => uploadFile(file, note.id))
      .then((uploaded) => insertImageMarkdown(uploaded))
      .catch(() => setError("上传图片失败"))
      .finally(() => setUploadingImage(false));
  }

  function openLibraryPicker() {
    setLibraryOpen(true);
    setLibraryLoading(true);
    setError("");
    listFiles()
      .then((files) => setLibraryImages(files.filter(isImageFile)))
      .catch(() => setError("加载文件库图片失败"))
      .finally(() => setLibraryLoading(false));
  }

  function chooseLibraryImage(file: UploadedFile) {
    insertImageMarkdown(file);
    setLibraryOpen(false);
  }

  const saveLabel = leaveAction === "preview" ? "保存并预览" : "保存并离开";
  const discardLabel = leaveAction === "preview" ? "不保存预览" : "不保存离开";

  return (
    <div className="page-stack">
      <PageHeader
        title={mode === "create" ? "新建笔记" : "编辑笔记"}
        description="编辑 Markdown 内容，可插入图片、表格、代码块等丰富内容。"
        actions={
          <div className="card-actions">
            <button className="secondary-button" onClick={handlePreviewClick}>预览笔记</button>
            <button className="secondary-button" onClick={() => requestLeave("/notes", "back")}>返回笔记管理</button>
          </div>
        }
      />
      {loading ? <div className="panel">正在加载笔记...</div> : null}
      {error ? <div className="panel error-text">{error}</div> : null}
      <form className="editor-grid" onSubmit={handleSubmit}>
        <div className="panel">
          <label className="field-label" htmlFor="note-title">标题</label>
          <input id="note-title" className="text-input" placeholder="请输入笔记标题" value={title} onChange={(event) => setTitle(event.target.value)} required />

          <div className="editor-toolbar">
            <button className="secondary-button" type="button" onClick={() => insertMarkdown("**加粗文字**")}>加粗</button>
            <button className="secondary-button" type="button" onClick={() => insertMarkdown("`代码`")}>行内代码</button>
            <button className="secondary-button" type="button" onClick={() => insertMarkdown("\n> 引用内容\n")}>引用</button>
            <button className="secondary-button" type="button" onClick={() => insertMarkdown("\n```\n代码内容\n```\n")}>代码块</button>
            <button className="secondary-button" type="button" onClick={() => insertMarkdown("\n| 项目 | 内容 |\n| --- | --- |\n| 示例 | 说明 |\n")}>表格</button>
            <button className="secondary-button" type="button" onClick={() => insertMarkdown("\n---\n")}>分隔线</button>
            <button className="secondary-button" type="button" disabled={uploadingImage} onClick={() => imageInputRef.current?.click()}>
              {uploadingImage ? "上传中..." : "上传并插入图片"}
            </button>
            <button className="secondary-button" type="button" onClick={openLibraryPicker}>从文件库插入图片</button>
            <input ref={imageInputRef} type="file" accept="image/*" hidden onChange={handleImageUpload} />
          </div>

          <label className="field-label" htmlFor="note-content">内容</label>
          <textarea ref={textareaRef} id="note-content" className="markdown-input" value={content} onChange={(event) => setContent(event.target.value)} />
          <div className="tag-row">
            {tags.map((tag) => (
              <label className="tag-check" key={tag.id}>
                <input type="checkbox" checked={tagIds.includes(tag.id)} onChange={() => toggleTag(tag.id)} />
                {tag.name}
              </label>
            ))}
          </div>
          <button className="primary-button" type="submit" disabled={saving}>{saving ? "保存中..." : "保存笔记"}</button>
          {isDirty ? <span className="dirty-hint">有未保存修改</span> : null}
        </div>
        <MarkdownView className="panel markdown-preview" content={content} />
      </form>

      {libraryOpen ? (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-panel image-library-modal">
            <h2>从文件库插入图片</h2>
            <p>选择已有图片后，会在当前光标位置插入 Markdown 图片引用。</p>
            <input
              className="search-input"
              placeholder="搜索图片文件名"
              value={libraryKeyword}
              onChange={(event) => setLibraryKeyword(event.target.value)}
            />
            {libraryLoading ? <div className="placeholder-line">正在加载图片...</div> : null}
            {!libraryLoading && filteredLibraryImages.length === 0 ? <div className="placeholder-line">文件库中暂无可插入的图片。</div> : null}
            <div className="image-library-grid">
              {filteredLibraryImages.map((file) => (
                <button className="image-library-item" type="button" key={file.id} onClick={() => chooseLibraryImage(file)}>
                  <img src={`/api/files/${file.id}/preview`} alt={file.original_name} />
                  <span>{file.original_name}</span>
                </button>
              ))}
            </div>
            <div className="card-actions">
              <button className="secondary-button" type="button" onClick={() => setLibraryOpen(false)}>取消</button>
            </div>
          </div>
        </div>
      ) : null}

      {dialogOpen ? (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <div className="modal-panel">
            <h2>检测到未保存修改</h2>
            <p>离开当前页面前，请选择如何处理当前修改。</p>
            <div className="card-actions">
              <button className="primary-button" onClick={saveAndLeave} disabled={saving}>{saveLabel}</button>
              <button className="danger-button" onClick={leaveWithoutSaving}>{discardLabel}</button>
              <button className="secondary-button" onClick={() => { setPendingPath(null); setDialogOpen(false); }}>取消</button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
