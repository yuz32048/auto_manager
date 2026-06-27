from app.core.config import get_settings


class AIService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(self, prompt: str) -> str:
        provider = (self.settings.ai_provider or "mock").lower()
        if provider == "mock":
            return self._generate_mock(prompt)
        if provider in {"openai", "qwen", "deepseek", "ollama", "openai-compatible"}:
            return self._clean_output(self._generate_openai_compatible(prompt, provider))
        return self._generate_mock(prompt)

    def _generate_openai_compatible(self, prompt: str, provider: str) -> str:
        from openai import OpenAI

        api_key = self.settings.ai_api_key
        if provider == "ollama" and not api_key:
            api_key = "ollama"
        if not api_key:
            raise RuntimeError("未配置 AI_API_KEY，无法调用真实大模型。")

        base_url = self.settings.ai_base_url
        if provider == "ollama" and not base_url:
            base_url = "http://host.docker.internal:11434/v1"

        client = OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        response = client.chat.completions.create(
            model=self.settings.ai_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是严谨的中文学习资料整理助手。"
                        "必须遵守用户提供的内容总结 Skill。"
                        "只输出最终中文 Markdown 总结，不输出提示词、任务说明或原始材料。"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""

    def _generate_mock(self, prompt: str) -> str:
        if "多内容综合总结与对比" in prompt or "差异对比" in prompt:
            return (
                "# 内容综合总结\n\n"
                "## 总体主题概述\n\n"
                "所选内容围绕同一学习主题展开，可作为复习、归纳和对比分析材料。\n\n"
                "## 各内容核心观点\n\n"
                "- 材料一提供了主要背景和基础概念。\n"
                "- 其他材料补充了方法、案例或细节说明。\n\n"
                "## 共性内容\n\n"
                "这些材料都包含可提炼的关键知识点，并适合整理为复习提纲。\n\n"
                "## 差异对比\n\n"
                "不同材料的侧重点不同，有的偏概念说明，有的偏事实材料、方法流程或应用场景。\n\n"
                "## 综合结论\n\n"
                "建议先掌握核心概念，再结合不同材料之间的差异进行对比复习。\n"
            )
        return (
            "# 内容分析报告\n\n"
            "## 核心内容概述\n\n"
            "该内容包含可归纳的主题、背景信息和主要知识点，适合作为个人知识库材料。\n\n"
            "## 重点信息提炼\n\n"
            "- 识别材料中的主题和核心观点。\n"
            "- 提取可复习的事实、方法或结论。\n"
            "- 保留后续扩展和对比分析空间。\n\n"
            "## 关键概念\n\n"
            "- 主题概念：材料围绕的主要问题或对象。\n"
            "- 关键术语：理解材料所需的核心词汇。\n"
            "- 方法或结论：材料中可用于复习和答辩的重点。\n\n"
            "## 可复习要点\n\n"
            "1. 先理解材料的主要目的。\n"
            "2. 再整理关键概念之间的关系。\n"
            "3. 最后形成自己的复习提纲。\n\n"
            "## 总结\n\n"
            "该分析由本地 mock AI 生成。配置真实 AI 服务后，可以获得更贴合原文的分析结果。\n"
        )

    def _clean_output(self, text: str) -> str:
        blocked_prefixes = (
            "请用中文",
            "请你",
            "以下内容",
            "用户提示",
            "系统提示",
            "Skill",
            "任务类型",
            "输出模板",
            "待总结材料",
            "待总结材料列表",
            "Paper text:",
            "内容如下",
        )
        lines = [line for line in text.splitlines() if not line.strip().startswith(blocked_prefixes)]
        return "\n".join(lines).strip()


ai_service = AIService()
