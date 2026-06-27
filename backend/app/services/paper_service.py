from app.services.ai_service import ai_service


SINGLE_PAPER_PROMPT = """You are an academic paper analysis assistant.
Analyze the following paper text and output structured Markdown in Chinese.

The output MUST use exactly these sections:

# 论文结构化分析

## 研究背景
## 研究问题
## 方法
## 实验设计
## 数据集
## 实验结果
## 结论
## 创新点
## 局限性

Paper text:
{paper_text}
"""


MULTI_PAPER_PROMPT = """You are an academic literature review assistant.
Compare the following papers and output structured Markdown in Chinese.

The output MUST use exactly these sections:

# 多篇论文对比分析

## 论文对比表

| 论文 | 研究问题 | 方法 | 数据集 | 主要结果 | 局限性 |
| --- | --- | --- | --- | --- | --- |

## 方法对比
## 数据集对比
## 研究趋势总结
## 文献综述草稿

Papers:
{papers_text}
"""


def analyze_single_paper(paper_text: str) -> str:
    prompt = SINGLE_PAPER_PROMPT.format(paper_text=paper_text[:24000])
    return ai_service.generate(prompt)


def compare_papers(papers: list[tuple[str, str]]) -> str:
    joined = "\n\n".join(
        f"Paper {index + 1}: {title}\n{text[:10000]}"
        for index, (title, text) in enumerate(papers)
    )
    prompt = MULTI_PAPER_PROMPT.format(papers_text=joined)
    return ai_service.generate(prompt)


def summarize_note(content: str) -> str:
    return ai_service.generate(f"Summarize this note in Chinese Markdown:\n\n{content[:12000]}")


def generate_title(content: str) -> str:
    return ai_service.generate(f"Generate one concise Chinese title for this note:\n\n{content[:6000]}")


def generate_tags(content: str) -> str:
    return ai_service.generate(f"Generate 3 to 6 short tags for this note. Return comma-separated text:\n\n{content[:6000]}")


def polish_content(content: str) -> str:
    return ai_service.generate(f"Polish the following note in Chinese Markdown:\n\n{content[:12000]}")
