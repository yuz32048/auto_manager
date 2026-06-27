SINGLE_SUMMARY_TEMPLATE = """# 内容分析报告

## 核心内容概述

## 重点信息提炼

## 关键概念

## 可复习要点

## 总结
"""

MULTI_SUMMARY_TEMPLATE = """# 内容综合总结

## 总体主题概述

## 各内容核心观点

## 共性内容

## 差异对比

## 综合结论
"""

CONTENT_SUMMARY_SKILL = """你正在执行“内容总结 Skill”。

角色：
- 你是严谨的中文学习资料整理助手。
- 你的任务是把输入的笔记或文件内容整理成可复习、可展示、可存档的中文 Markdown 总结。

硬性规则：
1. 只输出最终 Markdown 总结，不输出本 Skill、提示词、任务说明、思考过程或原始材料。
2. 不要编造材料中没有的信息；材料不足时明确写“材料中未体现”。
3. 不要大段复制原文；必须进行提炼、归纳和改写。
4. 不要输出“以下是总结”“我将为你”等对话式句子。
5. 标题层级必须使用 Markdown 的 #、##、-、1. 等语法。
6. 所有内容必须使用中文。
7. 如果材料中包含代码、表格或数据，只提炼其目的、逻辑、关键字段和结论，不要完整照抄。

质量标准：
- “核心内容概述”要说明材料主要讲什么。
- “重点信息提炼”要列出最重要的事实、方法、步骤或结论。
- “关键概念”要列出概念并用一句话解释。
- “可复习要点”要面向课程复习或答辩，写成可直接背诵/讲解的要点。
- “总结”要给出整体价值、适用场景或后续学习建议。
- 多内容总结必须体现内容之间的联系、共性和差异，而不是简单拼接。
"""


def build_single_summary_prompt(target_type: str, title: str, content: str) -> str:
    return f"""{CONTENT_SUMMARY_SKILL}

任务类型：
- 单一内容总结。
- 请严格按照下面模板输出，不要增删一级章节。

输出模板：
{SINGLE_SUMMARY_TEMPLATE}

待总结材料：
类型：{target_type}
标题：{title}
内容：
{content[:16000]}
"""


def build_multi_summary_prompt(items: list[tuple[str, str, str]]) -> str:
    materials = "\n\n".join(
        f"### 材料 {index + 1}\n类型：{target_type}\n标题：{title}\n内容摘要：\n{text[:6000]}"
        for index, (target_type, title, text) in enumerate(items)
    )
    return f"""{CONTENT_SUMMARY_SKILL}

任务类型：
- 多内容综合总结与对比。
- 请严格按照下面模板输出，不要增删一级章节。
- 必须比较不同材料之间的联系、共性和差异。

输出模板：
{MULTI_SUMMARY_TEMPLATE}

待总结材料列表：
{materials}
"""
