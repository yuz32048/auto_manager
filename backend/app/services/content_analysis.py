from app.models.file import UploadedFile
from app.models.note import Note
from app.services.ai_service import ai_service
from app.services.content_summary_skill import build_multi_summary_prompt, build_single_summary_prompt


def analyze_note_content(note: Note) -> None:
    note.analysis_status = "分析中"
    tag_text = "、".join(tag.name for tag in note.tags)
    source = f"标签：{tag_text}\n正文：\n{note.content}"
    try:
        note.analysis_result = generate_single_analysis("笔记", note.title, source)
        note.analysis_status = "已完成"
    except Exception as exc:
        note.analysis_status = "分析失败"
        note.analysis_result = f"分析失败：{exc}"


def analyze_file_content(file: UploadedFile) -> None:
    file.analysis_status = "分析中"
    text = file.parsed_text or ""
    if not text.strip():
        file.analysis_status = "分析失败"
        file.analysis_result = "该文件暂未解析出可用于分析的文本内容。"
        return
    source = f"文件类型：{file.file_type}\n内容：\n{text}"
    try:
        file.analysis_result = generate_single_analysis("文件", file.original_name, source)
        file.analysis_status = "已完成"
    except Exception as exc:
        file.analysis_status = "分析失败"
        file.analysis_result = f"分析失败：{exc}"


def generate_single_analysis(target_type: str, title: str, source: str) -> str:
    return ai_service.generate(build_single_summary_prompt(target_type, title, source))


def summarize_targets(items: list[tuple[str, str, str]]) -> str:
    if len(items) == 1:
        target_type, title, text = items[0]
        return generate_single_analysis(target_type, title, text)
    return ai_service.generate(build_multi_summary_prompt(items))
